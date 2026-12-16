"""Reproduce the intermediate observations in solution.md.

The two search logs are inputs here. Run rediscover.py for a fresh search
without either log. Run with --key FILE to prepare the original C++ input.
"""

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import noita_eyes as eyes


def pattern(seq):
    letters = dict(zip(dict.fromkeys(seq), "ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
    return "".join(letters[c] for c in seq)


def floor_shuffle(seed):
    # gen=3, form=1 in hset.cu. Integer scaling there divides by 2**31.
    deck = list(range(83))
    for i in range(82, 0, -1):
        seed = 16807 * seed % 2147483647
        j = ((i + 1) * seed) >> 31
        deck[i], deck[j] = deck[j], deck[i]
    return deck


def logged_rule(line):
    """Translate only the operation types present in the saved hit list."""
    first, second, base = line.split(" + ")
    assert first.endswith("3(0,81)")
    op, offset, q = map(int, re.findall(r"\d+", second))
    assert offset == 0
    a, b = map(int, re.findall(r"\d+", base))
    table = []
    for p in range(83):
        row = []
        for i in range(83):
            # gram.cpp takes min and max here, even if p == 82.
            v = p + 81 - i if min(p, 81) <= i <= max(p, 81) else i
            if op in (3, 6, 10) and q == 82:
                # With the other endpoint fixed at 82 these are identical.
                v = p + 82 - v if v >= p else v
            elif op == 14:
                v = q if v == p else q + (v + 1 if v < p else 83 + p - v)
            elif op == 15:
                v = q if v == p else q + (82 - v if v < p else v - p)
            else:
                raise ValueError(second)
            row.append((a * v + b) % 83)
        table.append(row)
    return table


def decode(table, row):
    # The input values have already been relabeled by initial deck position.
    positions = list(range(83))
    result = []
    for card in row:
        p = positions[card]
        result.append(p)
        positions = [table[p][v] for v in positions]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", type=Path, help="Create a new input file for gram.cpp")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without -O so that checks are enabled.")
    codes = [
        eyes.to_codes(r) for r in eyes.read_rows(HERE.parent / "original_eyes.txt")
    ]
    headers = [m[0] for m in codes]
    (seed,) = eyes.possible_seeds(headers)
    deck = eyes.shuffled(seed)
    floor = floor_shuffle(seed)
    assert f"seed={seed} " in (HERE / "openings.log").read_text()
    print("Seed from headers", seed)
    print("Floor  ", floor[74:])
    print("Rounded", deck[74:])
    assert deck[74:] == headers
    left, right = codes[1][35:53], codes[1][65:83]
    print(left, pattern(left))
    print(right, pattern(right))
    assert pattern(left) == pattern(right)
    rows = [[deck.index(c) for c in row] for row in codes]
    if args.key:
        with args.key.open("x", encoding="ascii") as f:
            for row in rows:
                print(*row, file=f)

    log = (HERE / "gramb.log").read_text().splitlines()
    hits = [line for line in log if line.startswith("18/18 ")]
    old = logged_rule(hits[0])
    assert all(logged_rule(line) == old for line in hits)
    print(len(hits), "logged hits give the same map for all 83 x 83 inputs")
    # Independent reference, mapping old index i to its new index.
    fixed = []
    for p in range(83):
        d = list(range(83))
        d.insert(p, d.pop())
        fixed.append([(2 * d.index(i) + 1) % 83 for i in range(83)])
    changes = [(p, i) for p in range(83) for i in range(83) if old[p][i] != fixed[p][i]]
    print("Changed (selected slot, old index) pairs", changes)
    assert changes == [(82, 81), (82, 82)]
    for table in (old, fixed):
        slots = [decode(table, row) for row in rows]
        assert slots[1][35:53] == slots[1][65:83]
        print("Distinct slots", len(set().union(*slots)))
    print("First 25 E1 slots", *slots[0][:25])
    print(
        "Reversed lowercase only",
        "".join(chr(122 - p) if p < 26 else f"[{p}]" for p in slots[0][:25]),
    )
    print("W1 repeat", "".join(eyes.ALPHABET[p] for p in slots[1][35:53]))


if __name__ == "__main__":
    main()
