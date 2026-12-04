#!/usr/bin/env python3
"""Entry program for news-image-20261203 — THE WORLD IN ONE DAY, Thursday 3 December 2026.

The repository ships the finished front page as entry.png (one 1024x1024 image
summing up the day's world news). This program validates the shipped image
against the competition's file gate and copies it, byte for byte, to
$MAKEFUN_OUTPUT_DIR/entry.png. Standard library only; no network.
"""
import hashlib
import os
import shutil
import struct
import sys

MAX_BYTES = 1_048_576  # 1 MiB file cap
MAX_SIDE = 1024        # no side may exceed 1024 px
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
IEND_CHUNK = b"\x00\x00\x00\x00IEND\xaeB`\x82"


def png_dimensions(data: bytes) -> tuple[int, int]:
    """Read width and height from the PNG IHDR chunk (bytes 16..24)."""
    if data[12:16] != b"IHDR":
        raise ValueError("entry.png has no IHDR chunk where one belongs")
    return struct.unpack(">II", data[16:24])


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Walk JPEG segments to the first Start-Of-Frame and read its size.

    The gate tells PNG and JPEG apart by their first bytes and accepts
    either, so the validator mirrors that instead of assuming PNG.
    """
    pos = 2  # skip the SOI marker
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("entry.png has a malformed JPEG segment")
        marker = data[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        seg_len = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        pos += 2 + seg_len
    raise ValueError("entry.png has no JPEG Start-Of-Frame segment")


def validate(data: bytes) -> None:
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.png is {len(data)} bytes, over the 1 MiB cap")
    if data.startswith(PNG_SIGNATURE):
        width, height = png_dimensions(data)
        whole = data.endswith(IEND_CHUNK)
        kind = "PNG"
    elif data.startswith(b"\xff\xd8"):
        width, height = jpeg_dimensions(data)
        whole = data.endswith(b"\xff\xd9")
        kind = "JPEG"
    else:
        raise ValueError("entry.png is neither PNG nor JPEG by its first bytes")
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(f"entry.png is {width}x{height}, over the 1024 px cap")
    if not whole:
        raise ValueError(f"entry.png does not end with the whole {kind} terminator")


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    with open(source, "rb") as fh:
        data = fh.read()
    validate(data)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    with open(target, "wb") as fh:
        fh.write(data)

    with open(target, "rb") as fh:
        written = fh.read()
    if hashlib.sha256(written).digest() != hashlib.sha256(data).digest():
        raise ValueError("copied file digest differs from the shipped image")
    print(f"entry.png written: {len(written)} bytes, sha256 verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
