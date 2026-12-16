"""Short route. Infer the state from just the last six message openers.

All deck slots in the derivation are ONE-based. The 83 card labels are 0..82.
The program doesn't search deck permutations. It makes a stated formatting
hypothesis and checks one ambiguity in that construction on a repeated motif.
"""

import argparse
from fractions import Fraction as Q
from math import ceil, floor
from pathlib import Path
from string import ascii_lowercase

import inscriptions
from seed import MODES, A, M, dot, linear_solve, short_rows, shuffle, swaps
from solve import alphabet, motif


def recover_six(late, size, verbose=True):
    pairs = swaps(late, size)
    assert len(pairs) == 6
    h = short_rows(len(pairs))
    # x[k] is the generator state divided by M. Each row h has h.x integral.
    rhs = []
    if verbose:
        print("Observed final six cards", *late)
        print("Forced swaps", *[j for i, j in pairs])
        print(
            "Relation                  floor interval        nearest interval      integer"
        )
    for row in h:
        assert sum(t * pow(A, k, M) for k, t in enumerate(row)) % M == 0
        bounds = []
        for mode in ("floor", "nearest"):
            lo = hi = 0
            for t, (i, j) in zip(row, pairs):
                a, b = (
                    (Q(j, i + 1), Q(j + 1, i + 1))
                    if mode == "floor"
                    else (Q(2 * j - 1, 2 * i), Q(2 * j + 1, 2 * i))
                )
                lo += min(t * a, t * b)
                hi += max(t * a, t * b)
            bounds.append((lo, hi))
        # For this data the hull of the two intervals contains one integer.
        z = ceil(min(lo for lo, hi in bounds))
        if z != floor(max(hi for lo, hi in bounds)):
            raise ValueError("These six observations don't force a unique integer")
        rhs.append(z)
        if verbose:
            print(
                " ".join(f"{n:3}" for n in row),
                *[f" [{float(l):8.3f},{float(r):8.3f}]" for l, r in bounds],
                f" {z:4}",
            )
    # h.T @ w = (M,0,..,0), so w dot rhs gives state 1 directly.
    weights = linear_solve(list(zip(*h)), [M] + [0] * (len(h) - 1))
    assert all(v.denominator == 1 for v in weights)
    first = int(dot(weights, rhs))
    seed = first * pow(A, -1, M) % M
    if verbose:
        print("Weights", *weights)
        print("First state", first, "seed", seed)
    assert all(shuffle(size, seed, mode)[-len(late) :] == late for mode in MODES)
    return seed


def deal(slot, mul, n):
    return slot * mul % n or n


def identify(deck, msgs):
    # Every message starts with a different number then the same two cards.
    # Hypothesis: number, period, space. Slot 27 begins punctuation after a-z.
    n = len(deck)
    (period,) = {row[1] for row in msgs}
    (space,) = {row[2] for row in msgs}
    u, v = deck.index(period) + 1, deck.index(space) + 1
    assert max(u, v) < min(deck.index(row[0]) + 1 for row in msgs)
    dot_slot = len(ascii_lowercase) + 1
    mul = dot_slot * pow(u, -1, n) % n
    print("Period candidate", period, "starts at", u, "and should go to", dot_slot)
    print("Multiplier", mul)
    t = deal(v, mul, n)
    print("Space candidate", space, "starts at", v, "and goes to", t)
    assert t == u and 2 * t == dot_slot + n
    # Moving one card between the selected slot and the end changes
    # the rank of the intermediate card by at most one.
    possibilities = [deal(t + k, mul, n) for k in [-1, 0, 1]]
    print("Slide by -1, 0, +1 before the second deal", possibilities)
    # Choose the only displacement yielding a distinct separator in the gap.
    (step,) = [k for k, q in zip([-1, 0, 1], possibilities) if dot_slot < q <= n - 36]
    assert step == 1
    print("Required shift of the intermediate card", step)
    return mul


def positions(row, deck, mul, after):
    n = len(deck)
    loc = [deck.index(c) + 1 for c in range(n)]
    for card in row:
        p = loc[card]
        yield p
        target = min(n, p + int(after))
        loc = [deal(target if k == n else k + (k >= target), mul, n) for k in loc]


def solve(rows):
    msgs, n, order = inscriptions.read(rows)
    late = [r[0] for r in msgs[-6:]]
    seed = recover_six(late, n)
    observed = [r[0] for r in msgs[:3]]
    candidate = []
    for mode in MODES:
        d = shuffle(n, seed, mode)
        prediction = d[-len(msgs) : -6]
        print(mode, "predicts", prediction, "observed", observed)
        if prediction == observed:
            candidate.append(d)
    (deck,) = candidate
    mul = identify(deck, msgs)
    # Compare insertion immediately before or after the selected position.
    occ, width = motif(msgs)
    matches = []
    for after in [False, True]:
        slots = [list(positions(r, deck, mul, after)) for r in msgs]
        sections = {tuple(slots[m][i : i + width]) for m, i in occ}
        print(
            "After" if after else "Before",
            "first 8 slots",
            slots[0][:8],
            "distinct readings of motif",
            len(sections),
        )
        if len(sections) == 1:
            matches.append((after, slots))
    ((after, slots),) = matches
    assert not after and mul == 2
    chars = alphabet([[k - 1 for k in row] for row in slots], base=1)
    texts = ["".join(chars[k - 1] for k in row) for row in slots]
    # Forward side uses actual packets, independently of positions().
    lookup = {c: p for p, c in chars.items()}
    rebuilt = []
    line_width = max(len(r) for msg in rows for r in msg) * 2 // 3
    for text in texts:
        print(repr(text))
        d = deck.copy()
        codes = []
        for ch in text:
            p = lookup[ch]
            codes.append(d[p])
            d.insert(p, d.pop())
            d[::2], d[1::2] = d[n // 2 :], d[: n // 2]
        rebuilt.append(inscriptions.typeset(codes, order, line_width))
    assert rebuilt == rows
    return rebuilt


def main():
    if not __debug__:
        raise SystemExit("Run without -O so checks are enabled")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game", type=Path, help="Folder containing noita.exe")
    args = p.parse_args()
    if args.game:
        groups = inscriptions.literal_groups((args.game / "noita.exe").read_bytes())
        rows = list(map(inscriptions.unpack, groups))
    else:
        rows = inscriptions.source()
    rebuilt = solve(rows)
    print(
        "Matched",
        sum(len(s) for r in rebuilt for s in r),
        "eyes,",
        sum(map(len, rebuilt)),
        "rows",
    )
    if args.game:
        assert list(map(inscriptions.pack, rebuilt)) == groups
        print("Matched", sum(map(len, groups)), "original 64-bit words")
    print("PASS")


if __name__ == "__main__":
    main()
