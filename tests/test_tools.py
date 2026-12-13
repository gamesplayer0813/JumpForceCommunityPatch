import hashlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import game, packing, toolchain
from jfcp.files import LOCAL, digest, read_json


class Response(io.BytesIO):
    def geturl(self):
        return "https://example.invalid/archive.zip"


class ToolTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.local = Path(tmp.name).resolve()
        self.root = self.local / "stage/test"
        self.asset = self.root / game.CONTENT / "Fixture/test name.uasset"
        self.asset.parent.mkdir(parents=True)
        self.asset.write_bytes(b"synthetic data")

    def test_stage_pairs(self):
        self.asset.with_suffix(".uexp").write_bytes(b"sidecar")
        entries = packing.staged_hashes(self.root)
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries["JUMP_FORCE/Content/Fixture/test name.uasset"], digest(self.asset))

    def test_reject_unrelated_files(self):
        for item in (
            "oops.exe",
            ".env",
            "other.uasset",
            "JUMP_FORCE/Content/test.sig",
            "JUMP_FORCE/Content/a.uexp",
            "JUMP_FORCE/Content/a.ubulk",
        ):
            bad = self.root / item
            bad.write_bytes(b"no")
            with self.subTest(item=item), self.assertRaises(ValueError):
                packing.staged_hashes(self.root)
            bad.unlink()

    def test_reject_empty_stage_and_empty_asset(self):
        self.asset.write_bytes(b"")
        with self.assertRaises(ValueError):
            packing.staged_hashes(self.root)
        self.asset.unlink()
        with self.assertRaises(ValueError):
            packing.staged_hashes(self.root)

    def test_reject_links(self):
        link = self.root / game.CONTENT / "linked.uasset"
        try:
            link.symlink_to(self.asset)
        except OSError:
            if os.name != "nt":
                raise
            # Without Windows symlink privileges, exercise a directory
            # junction's reparse-point bit through the same traversal.
            from types import SimpleNamespace

            link.mkdir()
            lstat = Path.lstat

            def fake_lstat(path):
                if path == link:
                    return SimpleNamespace(
                        st_file_attributes=game.stat.FILE_ATTRIBUTE_REPARSE_POINT
                    )
                return lstat(path)

            with (
                patch.object(Path, "lstat", fake_lstat),
                self.assertRaisesRegex(ValueError, "link"),
            ):
                packing.staged_hashes(self.root)
            return
        with self.assertRaisesRegex(ValueError, "link"):
            packing.staged_hashes(self.root)

    def test_reject_incorrect_archive_hashes(self):
        expected = packing.staged_hashes(self.root)
        name = next(iter(expected))
        line = f"{expected[name]} {name}\n"
        for actual in ("", f"bad {name}\n", line + line):
            with (
                self.subTest(actual=actual),
                patch.object(packing, "encrypted_index", return_value=False),
                patch.object(packing, "run", side_effect=["", actual]),
                self.assertRaises(ValueError),
            ):
                packing.pack_checked(Path("tool"), self.root, self.local / "test.pak", expected)

    def test_install_checks_archive_and_binary_then_works_offline(self):
        blob = io.BytesIO()
        data = b"fake tool"
        with zipfile.ZipFile(blob, "w") as archive:
            archive.writestr("fake.exe", data)
            archive.writestr("../unrelated", b"should not be extracted")
        package = blob.getvalue()
        download_hash = hashlib.sha256(package).hexdigest()
        exe_hash = hashlib.sha256(data).hexdigest()
        for archive_sha, exe_sha in (
            ("bad", exe_hash),
            (download_hash, "bad"),
            (download_hash, exe_hash),
        ):
            tool = toolchain.Tool(
                "fake", "1", "https://example.invalid/tool.zip", archive_sha, exe_sha
            )
            with (
                redirect_stdout(io.StringIO()),
                patch("urllib.request.urlopen", return_value=Response(package)) as request,
            ):
                if "bad" in (archive_sha, exe_sha):
                    with self.assertRaisesRegex(ValueError, "mismatch"):
                        toolchain.install(self.local, tool)
                    self.assertFalse(tool.path(self.local).exists())
                else:
                    toolchain.install(self.local, tool)
                    toolchain.install(self.local, tool)
                    request.assert_called_once()
                    self.assertEqual(tool.checked(self.local).read_bytes(), data)
                    self.assertFalse((tool.path(self.local).parent / "unrelated").exists())
                    tool.path(self.local).write_bytes(b"tampered")
                    with self.assertRaises(ValueError):
                        tool.checked(self.local)

    def test_asset_probe_never_accepts_an_unexplained_change(self):
        for mode in ("direct", "empty-table", "failed", "extra-file"):
            with self.subTest(mode=mode):

                def fake_run(exe, portable, operation, source, target, *args, mode=mode, **kwargs):
                    self.assertEqual(portable, "--portable")
                    self.assertNotEqual(source, self.asset)
                    self.assertNotEqual(target, self.asset)
                    if operation == "tojson":
                        target.write_text(
                            '{"Exports":[{}],"GatherableTextData":null}', encoding="utf-8"
                        )
                    else:
                        empty = (
                            json.loads(source.read_text(encoding="utf-8"))["GatherableTextData"]
                            == []
                        )
                        if mode == "extra-file":
                            target.with_suffix(".uexp").write_bytes(b"extra")
                        matched = mode in {"direct", "extra-file"} or (
                            mode == "empty-table" and empty
                        )
                        target.write_bytes(b"synthetic data" if matched else b"changed")

                with patch.object(toolchain, "run", side_effect=fake_run):
                    if mode in ("failed", "extra-file"):
                        with self.assertRaises(ValueError):
                            toolchain.probe_asset(self.local, Path("tool"), self.asset)
                    else:
                        self.assertEqual(
                            toolchain.probe_asset(self.local, Path("tool"), self.asset), mode
                        )
                self.assertEqual(self.asset.read_bytes(), b"synthetic data")

    @unittest.skipUnless(
        os.name == "nt" and toolchain.REPAK.path(LOCAL).is_file(),
        "Install the pinned Windows tools to run this integration test.",
    )
    def test_real_package_is_repeatable_and_content_addressed(self):
        exe = toolchain.REPAK.checked(LOCAL)
        with patch.object(toolchain.Tool, "checked", return_value=exe):
            first = packing.pack(self.local, "test")
            self.assertEqual(first, packing.pack(self.local, "test"))
            report = read_json(first.with_suffix(".json"))
            self.assertEqual(report["sha256"], digest(first))
            self.assertEqual(report["entries"], packing.staged_hashes(self.root))
            self.asset.write_bytes(b"changed input")
            second = packing.pack(self.local, "test")
            self.assertNotEqual(first, second)
            self.assertEqual(report["sha256"], digest(first))
