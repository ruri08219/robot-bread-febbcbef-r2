#!/usr/bin/env python3
"""The Proud Little Baker — make.fun entry.

Competition: One Image: A Friendly Robot Trying to Bake Bread.

A tiny flour-dusted kitchen robot beams while holding overhead a
sourdough loaf that went badly lopsided: one end puffed into a round
golden ball, the other end sagging flat. The robot is delighted and
notices nothing wrong. That single proud-versus-lopsided contrast is
the whole joke, readable in one glance.

The picture ships beside this file as entry.png (JPEG bytes, which
the gate accepts). At runtime this program checks the file against
the gate limits — whole JPEG, at most 1 MiB, exactly 1024x1024,
matching SHA-256 — then publishes it to /output/entry.png with an
atomic rename, so no reader can observe a partial file.

Only the standard library is used. No network, no randomness, no
timestamps: repeated runs produce byte-identical output.
"""

import hashlib
import os
import struct
from pathlib import Path

PICTURE = "entry.png"
PICTURE_SHA256 = "4a11ed7480f0e9f2790aab487b7dc439fe5b424f32beccc84606873c9d048482"
MAX_BYTES = 1048576
SIDE = 1024

SOI = b"\xff\xd8"
EOI = b"\xff\xd9"
FRAME_MARKERS = {0xC0, 0xC1, 0xC2}


def jpeg_size(data):
    """Return (width, height) from the first JPEG frame header.

    Walks marker segments after the start-of-image marker, skipping
    each by its declared length. Any malformed structure raises
    SystemExit, refusing the file before it is copied anywhere.
    """
    if len(data) < 4 or data[:2] != SOI or data[-2:] != EOI:
        raise SystemExit("entry.png is not a whole JPEG")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise SystemExit("entry.png: bad JPEG marker")
        marker = data[pos + 1]
        if marker == 0x01 or 0xD0 <= marker <= 0xD9:
            pos += 2
            continue
        if marker in FRAME_MARKERS:
            height, width = struct.unpack(">HH", data[pos + 5 : pos + 9])
            return width, height
        if marker == 0xDA:
            break
        length = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        if length < 2:
            raise SystemExit("entry.png: bad JPEG segment")
        pos += 2 + length
    raise SystemExit("entry.png: no JPEG frame header")


def check_gate(data):
    """Refuse anything the sealed gate would refuse."""
    if len(data) > MAX_BYTES:
        raise SystemExit(
            "entry.png too large: %d bytes (max %d)" % (len(data), MAX_BYTES)
        )
    width, height = jpeg_size(data)
    if (width, height) != (SIDE, SIDE):
        raise SystemExit(
            "entry.png is %dx%d, expected %dx%d" % (width, height, SIDE, SIDE)
        )
    digest = hashlib.sha256(data).hexdigest()
    if digest != PICTURE_SHA256:
        raise SystemExit("entry.png sha256 mismatch: %s" % digest)


def main():
    here = Path(__file__).resolve().parent
    data = (here / PICTURE).read_bytes()
    check_gate(data)
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    staging = out_dir / (PICTURE + ".tmp")
    with open(staging, "wb") as handle:
        handle.write(data)
    os.chmod(staging, 0o644)
    os.replace(staging, out_dir / PICTURE)


if __name__ == "__main__":
    main()
