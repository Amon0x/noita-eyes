"""Retail-only artwork and odd-packet cross-check. Does not launch the game."""

import hashlib
import struct
import sys
from pathlib import Path

SHA = "808d2a0ab51ea0b46e9ad2aeb3327a4b0ce3feae04f32ba26326bf585b5779bd"


def inspect(binary):
    assert hashlib.sha256(binary).hexdigest() == SHA

    def read(va, count=4):
        offset = va - 0x400C00
        return binary[offset : offset + count]

    def word(va):
        return struct.unpack("<I", read(va))[0]

    # Pixel masks are initialized out of order. Read the actual destination slots.
    words = {}
    for va in (
        0x61E8CA,
        0x61E8D1,
        0x61E8D8,
        0x61E8DF,
        0x61E8E6,
        0x61E8EC,
        0x61E8F3,
        0x61E8FA,
        0x61E901,
        0x61E908,
    ):
        if read(va, 2) == b"\xc7\x06":
            words[0] = word(va + 2)
        else:
            assert read(va, 2) == b"\xc7\x46"
            words[read(va + 2, 1)[0]] = word(va + 3)
    xor = word(0x61E923) + (word(0x61E92B) << 32)
    add = word(0x61E936) + (word(0x61E940) << 32)
    width, height = word(0x61E9A4), word(0x61E9AB)
    assert (width, height) == (11, 7)
    for slot in range(5):
        val = ((words[8 * slot] + (words[8 * slot + 4] << 32)) ^ xor) + add
        points = {
            (x, y)
            for y in range(1, height - 1)
            for x in range(width)
            if val >> (1 + x + width * (y - 1)) & 1
        }
        points.update((x, y) for x in (4, 5, 6) for y in (0, 6))
        print(slot, ["center", "up", "right", "down", "left"][slot])
        pupil = [(x - 5, y - 3) for x, y in points if abs(x - 5) + abs(y - 3) <= 2]
        assert len(pupil) == 5
        offset = tuple(sum(t) // len(pupil) for t in zip(*pupil))
        assert offset == [(0, 0), (0, -1), (1, 0), (0, 1), (-1, 0)][slot]
        for y in range(height):
            print("".join("#" if (x, y) in points else "." for x in range(width)))
    # These are the eye row strides in the renderer.
    assert read(0x61EB43, 2) == b"\x41\x48"
    assert read(0x61EB5A, 2) == b"\xd1\xf8"
    assert read(0x61EBED, 4) == b"\x0f\x44\x5d\xec"
    print("stride", width + 1, height - 1, "offset", (width + 1) // 2)
    assert (
        read(0x61FF61, 27).hex()
        == "83e001750983fbff0f841101000083f80175083bd80f8404010000"
    )


def deal(n):
    # Geographic order West then East. Even message IDs go East.
    west, east = list(range(1, n, 2)), list(range(0, n, 2))
    original = west + east
    return [original.index(i) for i in range(n)]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python layout.py path/to/Noita")
    game = Path(sys.argv[1])
    inspect((game / "noita.exe").read_bytes())
    for n in (9, 83):
        gather = deal(n)
        assert all(gather[(2 * i + 1) % n] == i for i in range(n))
        print(n, gather)
