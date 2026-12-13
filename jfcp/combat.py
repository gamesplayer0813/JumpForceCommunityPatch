"""Read the known plain combat exports of one supported Windows Steam build.

No encrypted entries, keys, arbitrary extraction, or game-directory writes.
The offsets are valid only for the specified patch archive and payload digests.
"""

import hashlib
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

from .files import digest
from .game import PAKS, REFERENCE_BUILD, SHIPPING, build_id, encrypted_index, is_link

SOURCE = "pakchunk0-WindowsNoEditor_1_P.pak"
SOURCE_BYTES = 2_532_409_095
SOURCE_SHA256 = "7176fd1aece82ed1d03ca90489243b9a99d5c4089755089a12746c2dccd9de11"
EXE_SHA256 = "fca3af4bab4ded6cdcd21705f4f492c40a0f41d8ba88b5452e7c67d71a939bde"


@dataclass(frozen=True)
class Export:
    offset: int
    compressed: int
    size: int
    sha256: str


# Positions of the V4 data records, not offsets in the encrypted directory.
EXPORTS = {
    "common_action": Export(
        1_798_623_593,
        195214,
        1270618,
        "88563b07ef1b99aebf32a10b03c19c84400b73f4c2a1327438767f4809459113",
    ),
    "common_action_flow": Export(
        1_798_922_617,
        389791,
        2313381,
        "01ba9be3838eb43a5e4a855121e63001e9e0b1a2cc4cff5ec34bcb6b6c5c07d2",
    ),
    "common_action_flow_debug": Export(
        1_799_313_785,
        249354,
        941964,
        "fd1f17e1a029f506148be2041cf1abd9453348cefa368dd40d1300df1b0b48d5",
    ),
    "common_battle": Export(
        1_799_569_769,
        27569,
        105383,
        "3f3678ca85dc894642fd2de1adb0049088827c4d0cbbe99891686fcb15a8f1f2",
    ),
    "common_prmdef": Export(
        1_799_840_105,
        176475,
        938810,
        "f5de05a682230d352420366e599b5b434f28f549a5fadfcba67df5ef0b831152",
    ),
}


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def steam_source(game: Path, *, full_hash: bool) -> Path:
    require(
        build_id(game) == REFERENCE_BUILD, f"Requires Steam app 816020 build {REFERENCE_BUILD}."
    )
    require(digest(game / SHIPPING) == EXE_SHA256, "Unrecognized Steam shipping binary.")
    pak = game / PAKS / SOURCE
    require(not is_link(pak) and pak.stat().st_size == SOURCE_BYTES, "Unexpected Steam package.")
    require(encrypted_index(pak), "Unexpected package footer for this build.")
    if full_hash:
        print("Checking the Steam combat archive SHA-256 ...", flush=True)
        require(digest(pak) == SOURCE_SHA256, "Modified or unsupported source package.")
    return pak


def read_export(pak: Path, spec: Export) -> bytes:
    """Only handle plain, independently compressed 64 KiB zlib blocks in UE4 V4."""
    blocks = (spec.size + 65535) // 65536
    header_size = 57 + 16 * blocks
    with pak.open("rb") as stream:
        stream.seek(spec.offset)
        header = stream.read(header_size)
        require(len(header) == header_size, "Truncated export header.")
        fields = struct.unpack_from("<QQQI20sI", header)
        require(
            fields[:4] == (0, spec.compressed, spec.size, 1) and fields[5] == blocks,
            "Unexpected export layout.",
        )
        require(
            struct.unpack_from("<BI", header, header_size - 5) == (0, 65536),
            "Expected a plain export with 64 KiB blocks.",
        )
        payload = stream.read(spec.compressed)
    require(len(payload) == spec.compressed, "Truncated export.")
    require(
        hashlib.sha1(payload, usedforsecurity=False).digest() == fields[4],
        "UE4 record checksum mismatch.",
    )
    origin = spec.offset + header_size
    cursor = origin
    result = bytearray()
    for start, end in struct.iter_unpack("<QQ", header[52:-5]):
        require(start == cursor and start < end <= origin + len(payload), "Invalid block bounds.")
        expected = min(65536, spec.size - len(result))
        decoder = zlib.decompressobj()
        try:
            chunk = decoder.decompress(payload[start - origin : end - origin], expected + 1)
        except zlib.error as exc:
            raise ValueError("Invalid compressed block.") from exc
        require(
            decoder.eof and not decoder.unused_data and len(chunk) == expected,
            "Invalid decompressed length or trailing data.",
        )
        result.extend(chunk)
        cursor = end
    require(
        cursor == origin + len(payload) and sha(result) == spec.sha256,
        "Export SHA-256 or payload length mismatch.",
    )
    return bytes(result)


@dataclass(frozen=True)
class Member:
    identifier: int
    start: int
    size: int

    def read(self, data: bytes) -> bytes:
        return data[self.start : self.start + self.size]


def members(data: bytes) -> dict[str, Member]:
    """Validate a contiguous BNDFLL v1 binder inside the split UE4 export."""
    require(
        len(data) >= 72 and data[20:28] == b"BNDFLL\0\0" and data[-4:] == b"\xc1\x83\x2a\x9e",
        "Expected a J5 binder export.",
    )
    require(struct.unpack_from("<I", data, 12)[0] == len(data) - 24, "Wrong binder length.")
    version, count, first, stride = struct.unpack_from("<4I", data, 28)
    require(
        (version, first, stride) == (1, 48, 56) and 0 < count <= 4096, "Unsupported binder layout."
    )
    origin = 20 + struct.unpack_from("<Q", data, 52)[0]
    name_pos = 20 + first + stride * count
    require(name_pos <= origin <= len(data) - 4, "Invalid binder directory.")
    result = {}
    cursor = origin
    for i in range(count):
        fields = struct.unpack_from("<II6Q", data, 20 + first + stride * i)
        identifier, _, length, copy, _, name, _, relative = fields
        require(
            length == copy and 20 + name == name_pos and origin + relative == cursor,
            "Non-contiguous or inconsistent binder entry.",
        )
        end = data.find(b"\0", name_pos, origin)
        require(
            name_pos < end and cursor + length <= len(data) - 4, "Invalid binder member bounds."
        )
        label = data[name_pos:end].decode("utf-8")
        require(label not in result, "Duplicate binder member.")
        result[label] = Member(identifier, cursor, length)
        name_pos = end + 1
        cursor += length
    require(name_pos == origin and cursor == len(data) - 4, "Unexpected binder padding.")
    return result
