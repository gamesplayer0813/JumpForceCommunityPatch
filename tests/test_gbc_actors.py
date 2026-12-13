"""All flow scans here use temporary, original fixtures without a Steam client."""

import hashlib
import io
import json
import struct
import tempfile
import unittest
import zlib
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import gbc, gbc_actors
from jfcp.__main__ import parser
from jfcp.combat import Record, sha
from jfcp.guard_flow import NODE, PORT


def flow(mode=2, target=123):
    data = bytearray(60 + NODE.size + PORT.size)
    struct.pack_into("<8s10I", data, 0, b"FLW\0LL\x01\0", 48, 12, 24, 20, 12, 12, 1, 1, 0, 0)
    struct.pack_into("<HH", data, 48, 0, 1)
    NODE.pack_into(data, 60, mode, 512, target, 0, 0, 0, 0, 0, 0)
    PORT.pack_into(data, 60 + NODE.size, 512, 0, 0, 0, 0, 0, 0, 0)
    return bytes(data)


def binder(label, payload):
    name = label.encode() + b"\0"
    start = 104 + len(name)
    result = bytearray(20 + start)
    struct.pack_into("<I", result, 12, start + len(payload))
    struct.pack_into("<8s4I", result, 20, b"BNDFLL\0\0", 1, 1, 48, 56)
    struct.pack_into("<Q", result, 52, start)
    size = len(payload)
    struct.pack_into("<II6Q", result, 68, 2, 16, size, size, 0, 104, 0, 0)
    result[124:] = name
    return bytes(result) + payload + b"\xc1\x83\x2a\x9e"


def archive():
    data, index = bytearray(), []
    for owner in ("chr1960", "chr1970"):
        content = binder(owner + "_002_guard_hit.flw", flow())
        payload = zlib.compress(content)
        offset = len(data)
        entry = Record(offset, len(payload), len(content))
        index.append((owner, entry))
        checksum = hashlib.sha1(payload, usedforsecurity=False).digest()
        data.extend(struct.pack("<QQQI20sI", 0, len(payload), len(content), 1, checksum, 1))
        data.extend(struct.pack("<QQBI", offset + 73, offset + 73 + len(payload), 0, 65536))
        data.extend(payload)
    return bytes(data), index


class ActorTests(unittest.TestCase):
    def test_profile_counts_and_coverage_gaps(self):
        rows = list(gbc_actors.records())
        owners = {owner for owner, _ in rows}
        self.assertEqual(len(rows), 104)
        self.assertEqual(len(owners), 63)
        self.assertEqual(len(gbc_actors.PROFILES.keys() - owners), 10)
        self.assertEqual(sum(r.size for _, r in rows), 1_520_959)
        self.assertEqual(
            {r.offset for owner, r in rows if owner in ("chr1960", "chr1970")},
            {1_781_076_345, 1_783_167_353},
        )
        with patch.object(gbc_actors, "INDEX", list(reversed(gbc_actors.INDEX))):
            with self.assertRaises(ValueError):
                list(gbc_actors.records())

    def test_unknowns_are_separate_from_negative_findings(self):
        items = [
            ("chr1960", 10, binder("chr1960_002_guard_hit.flw", flow(mode=3))),
            ("chr1970", 20, binder("chr1970_002_guard_hit.flw", b"unknown")),
            ("chr0000", 30, binder("chr0000_example.flw", flow(target=124))),
            ("chr0010", 40, binder("chr0010_other.flw", flow(mode=0))),
        ]
        report = gbc_actors.summarize(items)
        self.assertEqual(report["named_guard_hit_owners"], ["chr1960", "chr1970"])
        self.assertEqual((report["parsed"], report["members"]), (3, 4))
        self.assertEqual(report["unclassified"], [{"owner": "chr1970", "offset": 20, "id": 2}])
        self.assertEqual(len(report["findings"]), 1)
        result = report["findings"][0]
        self.assertEqual(result["target_123_nodes"], 1)
        self.assertEqual(result["target_123_ports"], [{"port": 0, "prior_guard_exclusion": False}])
        self.assertTrue(result["guard_hit_name"])
        self.assertFalse(result["same_as_shared_guard_hit"])
        self.assertNotIn("example.flw", json.dumps(report))
        with self.assertRaises(ValueError):
            gbc_actors.summarize([("chr0000", 55, items[0][2])])

    def test_whole_archive_hash_before_reads_and_no_install_or_build(self):
        raw, index = archive()
        with (
            tempfile.TemporaryDirectory() as workspace,
            patch.object(gbc_actors, "SOURCE_BYTES", len(raw)),
            patch.object(gbc_actors, "SOURCE_SHA256", sha(raw)),
            patch.object(gbc_actors, "records", return_value=index),
            patch.object(gbc, "steam_source") as source,
            patch.object(gbc, "install") as install,
            patch.object(gbc, "build") as build,
            redirect_stdout(io.StringIO()),
        ):
            local = Path(workspace)
            pak = local / "mock.pak"
            source.return_value = pak
            pak.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
            with patch.object(gbc_actors, "_plain_record") as decode:
                with self.assertRaises(ValueError):
                    gbc_actors.inspect(pak)
                decode.assert_not_called()
            pak.write_bytes(raw)
            self.assertEqual(parser().parse_args(["gbc", "actors"]).action, "actors")
            gbc.execute(local, local, "actors")
            with self.assertRaises(ValueError):
                gbc.execute(local, local, "actors", load_check=True)
            install.assert_not_called()
            build.assert_not_called()
            self.assertEqual(pak.read_bytes(), raw)
            report = json.loads((local / "reports" / "gbc-actors.json").read_text("utf-8"))
            self.assertEqual(report["named_guard_hit_owners"], ["chr1960", "chr1970"])
            self.assertEqual(report["parsed"], 2)
            self.assertTrue(report["static_only"])
            self.assertNotIn(str(local), json.dumps(report))
