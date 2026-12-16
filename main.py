#!/usr/bin/env python3
"""Snowman on his first beach job: the melting ice cream seller.

Writes the finished 1024x1024 picture to /output/entry.png.
The picture itself ships beside this file as entry.jpg; this program
validates it (dimensions, size cap, complete JPEG stream) and writes
it atomically to the output path the judge reads, so a half-written
file can never be judged.
"""
import hashlib
import os
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.jpg")
OUTPUT = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
EXPECTED = (1024, 1024)
MAX_BYTES = 1024 * 1024


def jpeg_size(data):
    """Return (width, height) parsed from JPEG SOF markers, or None."""
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height = struct.unpack(">H", data[i + 5:i + 7])[0]
            width = struct.unpack(">H", data[i + 7:i + 9])[0]
            return width, height
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        i += 2 + length
    return None


def validate(data):
    """Raise SystemExit unless data is a complete, in-spec picture."""
    if not data.endswith(b"\xff\xd9"):
        raise SystemExit("entry image is truncated: no JPEG end marker")
    size = jpeg_size(data)
    if size != EXPECTED:
        raise SystemExit(f"entry image is {size}, expected {EXPECTED}")
    if len(data) > MAX_BYTES:
        raise SystemExit(f"entry image is {len(data)} bytes, over {MAX_BYTES}")
    return size


def write_atomically(path, data):
    """Write data to path via a temp file in the same directory."""
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        # mkstemp makes the temp file 0600; the judge reads the output
        # as another user, so make it world-readable before renaming.
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main():
    with open(SOURCE, "rb") as fh:
        data = fh.read()
    size = validate(data)
    write_atomically(OUTPUT, data)
    digest = hashlib.sha256(data).hexdigest()[:16]
    print(f"wrote {OUTPUT}: {size[0]}x{size[1]}, {len(data)} bytes, sha256:{digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
