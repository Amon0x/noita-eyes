"""Read the staggered rows from eyes.txt or from the game's own switch cases."""

import re
import struct
from itertools import permutations
from pathlib import Path


def source():
    blocks = (
        Path(__file__)
        .with_name("eyes.txt")
        .read_text("utf-8-sig")
        .strip()
        .split("\n\n")
    )
    return [block.splitlines()[1:] for block in blocks]


def literal_groups(binary):
    # Find test eax,eax / jne, then follow all eight successive
    # cmp eax,n / jne branches. No known message offsets or counts of words.
    word = re.compile(
        rb"\xc7\x45\xb4(.{4})(?:(?:\x50\x8d\x4d\xa8|\x8d\x45\xb4)?\xc7\x45\xb8(.{4}))?",
        re.DOTALL,
    )
    matches = []
    for branch in re.finditer(
        rb"\x85\xc0\x0f\x85....\x8d\x45\xb4\xc7\x45\xb4", binary, re.DOTALL
    ):
        cursor = branch.start()
        groups = []
        for tag in range(9):
            test = (b"\x83\xf8" + bytes([tag]) if tag else b"\x85\xc0") + b"\x0f\x85"
            if not binary.startswith(test, cursor):
                break
            begin = cursor + len(test) + 4
            cursor = begin + struct.unpack_from("<i", binary, begin - 4)[0]
            vals = [
                int.from_bytes(lo + hi, "little")
                for lo, hi in word.findall(binary, begin, cursor)
            ]
            if not vals or any(x == 0 or x % 7 for x in vals):
                break
            groups.append(vals)
        if len(groups) == 9:
            matches.append((branch.start(), groups))
    ((offset, groups),) = matches
    print("Found ordered cases 0 to 8 at file offset", hex(offset))
    return groups


def unpack(words):
    rows = [""]
    for word in words:
        digits = []
        assert word and not word % 7
        word //= 7
        while word:
            word, d = divmod(word, 7)
            assert d != 0
            digits.append(d)
        for d in reversed(digits):
            if d == 6:
                rows.append("")
            else:
                rows[-1] += str(d - 1)
    assert rows[-1] == ""
    return rows[:-1]


def pack(rows):
    out = []
    word = 0
    for row in rows:
        for digit in row + "5":
            new = 7 * word + int(digit) + 1
            if new * 7 >= 1 << 64:
                out.append(word * 7)
                new = int(digit) + 1
            word = new
    return out + [word * 7]


def triangles(rows):
    assert not len(rows) % 2
    for upper, lower in zip(rows[::2], rows[1::2]):
        assert len(upper) - len(lower) in (0, 1)
        for k in range(0, len(upper), 3):
            yield upper[k : k + 2] + lower[k]
            if k + 2 < len(upper):
                yield upper[k + 2] + lower[k + 1 : k + 3]


def orders(messages):
    result = []
    sizes = []
    for parity in [0, 1]:
        triples = {triple for message in messages for triple in message[parity::2]}
        sizes.append(len(triples))
        orders = []
        for order in permutations(range(3)):
            seen = {int("".join(t[i] for i in order), 5) for t in triples}
            if seen == set(range(len(triples))):
                orders.append(order)
        (unique,) = orders
        result.append(unique)
    assert sizes[0] == sizes[1]
    return sizes[0], result


def read(rows):
    triples = [list(triangles(msg)) for msg in rows]
    size, order = orders(triples)

    def code(k, t):
        return int("".join(t[i] for i in order[k % 2]), 5)

    return [[code(k, t) for k, t in enumerate(m)] for m in triples], size, order


def typeset(codes, order, width):
    result = []
    for start in range(0, len(codes), width):
        upper = lower = ""
        for k, c in enumerate(codes[start : start + width]):
            digits = [""] * 3
            digits[order[k % 2][0]] = str(c // 25)
            digits[order[k % 2][1]] = str(c // 5 % 5)
            digits[order[k % 2][2]] = str(c % 5)
            cut = 2 - k % 2
            upper += "".join(digits[:cut])
            lower += "".join(digits[cut:])
        result.extend([upper, lower])
    return result
