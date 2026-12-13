"""In-memory fixture builders for the small subset of formats JFCP needs."""

import hashlib
import struct
import tempfile
import unittest
import zlib
from dataclasses import replace
from pathlib import Path

from jfcp.combat import Export, members, read_export, sha, steam_source


def plain_entry(content):
    offset = 16
    blocks = [zlib.compress(content[i : i + 65536]) for i in range(0, len(content), 65536)]
    payload = b"".join(blocks)
    header = struct.pack(
        "<QQQI20sI",
        0,
        len(payload),
        len(content),
        1,
        hashlib.sha1(payload, usedforsecurity=False).digest(),
        len(blocks),
    )
    pos = offset + 57 + len(blocks) * 16
    for block in blocks:
        header += struct.pack("<QQ", pos, pos + len(block))
        pos += len(block)
    data = bytes(offset) + header + struct.pack("<BI", 0, 65536) + payload
    return data, Export(offset, len(payload), len(content), sha(content))


def tiny_binder():
    name = b"fixture.flw\0"
    payload = b"test"
    start = 48 + 56 + len(name)
    binder = bytearray(20 + start + len(payload) + 4)
    struct.pack_into("<I", binder, 12, len(binder) - 24)
    struct.pack_into("<8s4I", binder, 20, b"BNDFLL\0\0", 1, 1, 48, 56)
    struct.pack_into("<Q", binder, 52, start)
    struct.pack_into("<II6Q", binder, 68, 2, 16, 4, 4, 0, 104, 0, 0)
    binder[124:] = name + payload + b"\xc1\x83\x2a\x9e"
    return bytes(binder)


class CombatTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.pak = Path(workspace.name) / "fixture.pak"

    def test_only_supported_steam_manifest(self):
        game = self.pak.parent / "common/JUMP FORCE"
        manifest = self.pak.parent / "appmanifest_816020.acf"
        with self.assertRaisesRegex(ValueError, "Steam app"):
            steam_source(game, full_hash=False)
        for app, build in ((42, 8523149), (816020, 1234)):
            manifest.write_text(f'"appid" "{app}" "installdir" "JUMP FORCE" "buildid" "{build}"')
            with self.assertRaises(ValueError):
                steam_source(game, full_hash=False)

    def test_complete_and_partial_zlib_blocks(self):
        for length in (19, 65536, 65537, 131072):
            payload = b"a" * length
            raw, spec = plain_entry(payload)
            self.pak.write_bytes(raw)
            self.assertEqual(read_export(self.pak, spec), payload)

    def test_wrong_hash_bad_block_encrypted_and_truncated_records_refused(self):
        raw, spec = plain_entry(b"x" * 81000)
        self.pak.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            read_export(self.pak, replace(spec, sha256="00" * 32))
        for idx in (spec.offset + 24, spec.offset + 52, spec.offset + 52 + 32, -1):
            changed = bytearray(raw)
            changed[idx] ^= 1
            self.pak.write_bytes(changed)
            with self.assertRaises(ValueError):
                read_export(self.pak, spec)
        for n in (0, len(raw) - 1):
            self.pak.write_bytes(raw[:n])
            with self.assertRaisesRegex(ValueError, "Truncated"):
                read_export(self.pak, spec)

    def test_readonly_member_ranges(self):
        data = tiny_binder()
        info = members(data)["fixture.flw"]
        self.assertEqual(info.identifier, 2)
        self.assertEqual(info.read(data), b"test")
        for idx in (12, 20, 32, 40, 52, 68 + 8, 68 + 32, 68 + 48, -1):
            broken = bytearray(data)
            broken[idx] ^= 1
            with self.subTest(idx=idx), self.assertRaises(ValueError):
                members(bytes(broken))
