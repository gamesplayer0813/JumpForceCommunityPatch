import struct
import unittest

from jfcp.load_check import check_binder, pose_check


def idle_fixture():
    count = 8
    start = 60 + 12 * count
    data = bytearray(start + 168 * count)
    struct.pack_into("<8s10I", data, 0, b"FLW\0LL\x01\0", 48, 12, 24, 20, 12, 12, 0, 0, 0, count)
    for i in range(count):
        pos = start + i * 168
        struct.pack_into("<4sII", data, 60 + 12 * i, b"DNDF", pos, 168)
        struct.pack_into("<4s12xI", data, pos + 24, b"MINA", 100100)
    return bytes(data)


class LoadCheckTests(unittest.TestCase):
    def test_only_three_idle_references_change(self):
        original = idle_fixture()
        checked = pose_check(original)
        changed = [i for i, (a, b) in enumerate(zip(original, checked, strict=True)) if a != b]
        self.assertEqual(changed, [156 + 168 * i + 40 for i in (0, 6, 7)])
        self.assertTrue(all(struct.unpack_from("<I", checked, i)[0] == 100300 for i in changed))

    def test_control_rejects_unknown_data_or_second_application(self):
        raw = idle_fixture()
        for bad in (
            raw[:-1],
            pose_check(raw),
            raw.replace(b"MINA", b"NONE"),
            raw.replace(b"DNDF", b"NONE"),
        ):
            with self.assertRaises(ValueError):
                pose_check(bad)
        with self.assertRaises(ValueError):
            check_binder(raw)
