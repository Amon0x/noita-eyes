"""Verify the building blocks of the initial shuffle in the retail game.
Use Python 3.9+, pefile and unicorn. No game files are modified or launched.
The seed is a parameter. Nothing here assumes how it was found.
"""

import argparse
import hashlib
import math
import re
import struct
from pathlib import Path

import pefile
from unicorn import UC_ARCH_X86, UC_MODE_32, Uc
from unicorn.x86_const import UC_X86_REG_EAX as EAX
from unicorn.x86_const import UC_X86_REG_EBX as EBX
from unicorn.x86_const import UC_X86_REG_ECX as ECX
from unicorn.x86_const import UC_X86_REG_EDI as EDI
from unicorn.x86_const import UC_X86_REG_EDX as EDX
from unicorn.x86_const import UC_X86_REG_ESI as ESI
from unicorn.x86_const import UC_X86_REG_ESP as ESP
from unicorn.x86_const import UC_X86_REG_XMM2 as X2
from unicorn.x86_const import UC_X86_REG_XMM3 as X3

SHA = "808d2a0ab51ea0b46e9ad2aeb3327a4b0ce3feae04f32ba26326bf585b5779bd"
STACK, STATE = 0x3002000, 0x1221D18


def inspect_archive(game):
    with (game / "data/data.wak").open("rb") as f:
        _, count, end, _ = struct.unpack("<4I", f.read(16))
        offsets = {}
        for _ in range(count):
            start, length, n = struct.unpack("<3I", f.read(12))
            offsets[f.read(n).decode("utf8")] = start, length
        assert f.tell() == end
        for filename in [
            "data/scripts/perks/perk.lua",
            "data/biome_impl/biome_map_newgame_plus.lua",
        ]:
            start, length = offsets[filename]
            f.seek(start)
            source = f.read(length).decode("utf8")
            match = re.search(
                r"for i = iterations, 2, -1 do\s+j = Random\(1,i\)\s+t\[i\], t\[j\] = t\[j\], t\[i\]",
                source,
            )
            assert match and "local iterations = #t" in source[: match.start()]
            print(
                filename,
                "line",
                source.count("\n", 0, match.start()) + 1,
                "descending Fisher-Yates with Random(1,i)",
            )

        start, length = offsets["data/biome_impl/biome_map.png"]
        f.seek(start + 16)
        return struct.unpack(">II", f.read(8))


def packed(fmt, value):
    return int.from_bytes(struct.pack("<" + fmt, value), "little")


def check_positions(c, data, uint, target, wh):
    """Run both sides of the eye loop on the same controlled biome grid."""
    from unicorn import UC_HOOK_CODE
    from unicorn.x86_const import UC_X86_REG_EBP as BP

    width, height = wh
    assert target(0xB0A72A) == target(0xB0A7D3) == 0x61FE80
    assert data(uint(0xB0A6F3), 5) == b"west " and data(uint(0xB0A7A4), 5) == b"east "
    assert (
        data(0xB0A727, 3) == b"\x83\xc9\xff"
        and data(0xB0A7CE, 5) == b"\xb9\x01\x00\x00\x00"
    )
    assert data(0x61FEA8, 2) == b"\x8b\xd9"  # ebx = ecx
    assert target(0x620129) == 0x61ED60
    assert target(0x61FF4A) == target(0x6200AA) == 0x439BB0
    assert target(0x620057) == 0x442220
    assert data(uint(0x620053), 39) == b"data/weather_gfx/background_cave_02.png"
    # The RNG constructor and the dispatch loop run unchanged. Supply a
    # mock map with either all cells allowed or only a subset. Non-null
    # cells pass the background-name check. Stop at the draw call.
    obj = 0x3100000
    world = obj + 0x200
    grid = obj + 0x400
    cells = obj + 0x1000
    frame = STACK + 0x200
    for page in [0x61E000, 0x439000, 0x442000, 0x620000, 0x1205000]:
        c.mem_map(page, 4096)
    c.mem_write(0x620000, data(0x620000, 4096))
    c.mem_map(obj, 0x1000 + ((width * height * 4 + 4095) // 4096) * 4096)

    def put(addr, value):
        c.mem_write(addr, struct.pack("<I", value & 0xFFFFFFFF))

    def read(addr):
        return struct.unpack("<I", c.mem_read(addr, 4))[0]

    c.mem_write(0x439BB0, b"\xb8" + struct.pack("<I", obj) + b"\xc3")
    c.mem_write(0x442220, b"\xb0\x01\xc3")
    c.mem_write(0x61ED60, b"\xc3")
    put(obj + 0xC, world)
    put(world + 0x48, grid - 0x50)
    origin_x, origin_y = width // 2 * 512, 14 * 512
    c.mem_write(grid - 0x18, struct.pack("<dd", origin_x, origin_y))
    put(grid, width)
    put(grid + 4, height)
    put(grid + 0x18, cells)

    def hook(cpu, addr, size, ignored):
        idx = read(frame - 0x14)
        if addr == 0x61FF80:
            attempts.append((idx, cpu.reg_read(X2)))
        else:
            assert read(cpu.reg_read(ESP)) == idx
            x, y = [
                struct.unpack("<i", struct.pack("<I", cpu.reg_read(reg)))[0]
                for reg in (ECX, EDX)
            ]
            places.append((idx, x, y))

    hooks = [
        c.hook_add(UC_HOOK_CODE, hook, begin=a, end=a) for a in [0x61FF80, 0x620129]
    ]
    # Flush the translated draw block from the earlier isolated run, so
    # every retry executes the newly installed hooks.
    c.ctl_flush_tb()
    for stride in [1, 7]:
        c.mem_write(
            cells,
            b"".join(
                struct.pack("<I", obj if i % stride == 0 else 0)
                for i in range(width * height)
            ),
        )
        sides = []
        for side in [-1, 1]:
            attempts = []
            places = []
            # Shared nominal world seed, supplied separately to each run.
            put(0x1205004, 1)
            c.reg_write(BP, frame)
            c.reg_write(ESP, STACK)
            c.reg_write(EBX, side & 0xFFFFFFFF)
            put(frame - 0x1C, side)
            c.reg_write(EDI, grid)
            put(frame - 0x10, grid)
            c.emu_start(0x61FF24, 0x620098, count=2000000)
            parity = 1 if side == -1 else 0
            assert [i for i, x, y in places] == list(range(parity, 9, 2))
            assert all(i % 2 == parity for i, state in attempts)
            a, m = uint(0x61FF91), uint(0x61FFA1)
            rng = (1 ^ uint(0x61FF2D)) * a % m
            for idx, raw in attempts:
                assert raw == packed("d", rng)
                rng = rng * a * a % m  # two draws per attempted position
            assert len(attempts) >= len(places)
            sides.append((attempts, places))
        (w, west), (e, east) = sides
        assert len(w) == (4 if stride == 1 else 13)
        assert [(i - 1, s) for i, s in w] == e[: len(w)]  # same RNG before each draw
        assert all(
            (i + 1, x - 2 * width * 512, y) == west[j]
            for j, (i, x, y) in enumerate(east[:4])
        )
        print(
            "Controlled grid stride",
            stride,
            "west IDs",
            [i for i, x, y in west],
            "east IDs",
            [i for i, x, y in east],
        )
        print(
            len(w),
            "matching coordinate attempts before fifth east message. East minus west delta",
            2 * width * 512,
            0,
        )
    for h in hooks:
        c.hook_del(h)
    # "West then east" is a choice of ordering for the two packets.
    ids = [i for i, x, y in west + east]
    assert ids == [(2 * i + 1) % len(ids) for i in range(len(ids))]
    return ids


def verify(game, seed):
    if not __debug__:
        raise SystemExit("Run without -O")
    wh = inspect_archive(game)
    exe = (game / "noita.exe").read_bytes()
    if hashlib.sha256(exe).hexdigest() != SHA:
        raise ValueError("Different build, so the x86 addresses are not applicable.")
    pe = pefile.PE(data=exe, fast_load=True)
    pe.parse_data_directories(
        directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]]
    )

    def data(addr, n):
        return pe.get_data(addr - pe.OPTIONAL_HEADER.ImageBase, n)

    def uint(addr):
        return struct.unpack("<I", data(addr, 4))[0]

    def target(addr):
        assert data(addr, 1) == b"\xe8"
        return (addr + 5 + uint(addr + 1)) & 0xFFFFFFFF

    # Trace the public Lua registration bindings and their numeric helpers.
    for push, func, name in [
        (0x7EBA72, 0x7C9610, "Random"),
        (0x7EBA89, 0x7C9B40, "Randomf"),
        (0x7EBAEB, 0x7CA080, "RandomDistribution"),
    ]:
        assert data(push, 1) == data(push + 8, 1) == b"\x68" and uint(push + 1) == func
        assert data(uint(push + 9), len(name) + 1) == name.encode() + b"\0"
    assert target(0x7C9AEE) == 0x485B10  # integer Random
    assert target(0x7CA3C6) == 0x44D140  # integer distribution, sharpness 0
    assert target(0x7CA3F4) == 0x844100  # nonzero sharpness, rejection sampler
    assert data(0x7CA40A, 2) == b"\xff\x15"
    [(dll, name)] = [
        (lib.dll, imp.name)
        for lib in pe.DIRECTORY_ENTRY_IMPORT
        for imp in lib.imports
        if imp.address == uint(0x7CA40C)
    ]
    assert name == b"roundf"
    print("RandomDistribution final conversion calls", dll.decode(), name.decode())

    # Constants from the eye-placement routine. This routine positions messages.
    # It does not construct an encryption deck.
    a, m = uint(0x61FF91), uint(0x61FFA1)
    scale = struct.unpack("<d", data(0x1053510, 8))[0]
    assert 0 < seed < m
    assert a == uint(0x7C9E07) == uint(0x485B24) == uint(0x84414F)
    assert m == uint(0x7C9E17) == uint(0x485B36) == uint(0x84415F)
    print(
        "Eye placement and RNG helpers use multiplier",
        a,
        "modulus",
        m,
        "normalization",
        scale,
    )
    print("Placement XOR constant", uint(0x61FF2D))

    c = Uc(UC_ARCH_X86, UC_MODE_32)
    for base in (
        0x44D000,
        0x485000,
        0x61F000,
        0x7C9000,
        0x7CA000,
        0x1053000,
        0x1054000,
    ):
        c.mem_map(base, 4096)
        c.mem_write(base, data(base, 4096))
    c.mem_map(STATE & ~4095, 4096)
    c.mem_map(STACK - 4096, 8192)

    def state():
        return struct.unpack("<d", c.mem_read(STATE, 8))[0]

    def run(start, stop):
        c.emu_start(start, stop, count=200)

    def init():
        c.mem_write(STATE, struct.pack("<d", seed))
        c.reg_write(ESP, STACK)

    # The placement constructor takes one preliminary step, unlike setting
    # an RNG's internal state directly.
    init()
    c.reg_write(ECX, STATE)
    from unicorn.x86_const import UC_X86_REG_XMM1 as X1

    c.reg_write(X1, packed("d", seed * 1.0))
    run(0x44D070, 0x44D0D5)
    assert state() == (seed * a) % m
    print(
        "Placement constructor given this input advances immediately to", int(state())
    )

    decks = []
    choices = []
    for kind in ("integer", "nearest"):
        deck = list(range(83))
        init()
        x = seed
        draws = []
        for i in range(82, 0, -1):
            # Run the actual eye-placement x-coordinate draw in isolation.
            c.mem_write(STACK + 0x100, struct.pack("<I", i + 1))
            c.reg_write(EDI, STACK + 0x100)
            c.reg_write(X2, packed("d", x))
            c.reg_write(X3, packed("d", scale))
            run(0x61FF80, 0x61FFD6)
            x = a * x % m
            assert c.reg_read(X2) == packed("d", x)
            placement = c.reg_read(ECX)
            assert placement == int(x * scale * (i + 1))
            c.reg_write(ESP, STACK)
            if kind == "integer":
                c.reg_write(ECX, STATE)
                c.mem_write(STACK + 4, struct.pack("<II", 0, i))
                run(0x485B10, 0x485B78)
                j = c.reg_read(EAX)
                assert j == placement
            else:
                # Supply the game Randomf() result to the game's final
                # distribution conversion. This is a hypothetical composition.
                # Calling RandomDistribution itself would consume extra draws.
                run(0x7C9DF4, 0x7C9E4B)
                c.reg_write(EBX, 0)
                c.reg_write(ESI, i)
                run(0x7CA3F9, 0x7CA40A)
                # The external, positive roundf and its x87 result spill.
                sp = c.reg_read(ESP)
                product = struct.unpack("<f", c.mem_read(sp, 4))[0]
                c.mem_write(sp + 0x20, struct.pack("<f", math.floor(product + 0.5)))
                run(0x7CA414, 0x7CA41F)
                j = c.reg_read(ESI)
                assert j == (2 * i * x + m) // (2 * m)
            assert state() == x
            deck[i], deck[j] = deck[j], deck[i]
            draws.append(j)
        print(kind, "last nine cards", deck[-9:])
        decks.append(deck)
        choices.append(draws)
    print(
        "Different draws", sum(x != y for x, y in zip(*choices)), "out of", len(draws)
    )
    check_positions(c, data, uint, target, wh)
    return decks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("seed", type=int)
    args = parser.parse_args()
    verify(args.game, args.seed)
