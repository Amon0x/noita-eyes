"""An alternative solve from eye rows, with optional retail-game checks.

No seed, plaintext, recovered alphabet or search logs are inputs.
"""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from string import ascii_lowercase, ascii_uppercase, digits

import inscriptions
from seed import infer, shuffle


def motif(messages):
    """Most repeat links in two disjoint copies in each of two messages.

    For each substring with both endpoints repeated, list the predecessor
    links between equal symbols. This representation ignores card names.
    """
    occurrences = defaultdict(list)
    for m, row in enumerate(messages):
        for start in range(len(row)):
            prev = {}
            covered = False
            links = []
            for j, c in enumerate(row[start:]):
                if c in prev:
                    links.append((prev[c], j))
                    covered |= prev[c] == 0
                    if covered:
                        occurrences[tuple(links)].append((m, start))
                prev[c] = j
    keep = {}
    for links, locs in occurrences.items():
        width = links[-1][1] + 1
        by_row = defaultdict(list)
        for m, start in locs:
            by_row[m].append(start)
        repeated = [m for m, x in by_row.items() if x[-1] - x[0] >= width]
        if len(repeated) >= 2:
            keep[links] = locs
    high = max(map(len, keep))
    (winner,) = [links for links in keep if len(links) == high]
    print("Repeat links", winner)
    print("Occurrences (zero-based message, start)", keep[winner])
    return keep[winner], winner[-1][1] + 1


def edit(d, p, op):
    if op == "none":
        return
    end, action = op.split()
    q = 0 if end == "first" else len(d) - 1
    if action == "in":
        d.insert(p, d.pop(q))
    elif action == "out":
        d.insert(q, d.pop(p))
    elif action == "swap":
        d[p], d[q] = d[q], d[p]
    elif action == "reverse":
        a, b = sorted((q, p))
        d[a : b + 1] = d[a : b + 1][::-1]
    else:
        raise ValueError(op)


def deals(n):
    yield "none", list(range(n))
    # Each list gives the old index to read for each new slot.
    for cut in (n // 2, n // 2 + 1):
        a, b = list(range(cut)), list(range(cut, n))
        longer, shorter = sorted([a, b], key=len, reverse=True)
        order = [None] * n
        order[::2], order[1::2] = longer, shorter
        yield f"interleave at {cut}", order
        yield f"undo interleave at {cut}", [order.index(i) for i in range(n)]


def read_slots(row, deck, op, deal):
    d = deck.copy()
    for c in row:
        p = d.index(c)
        yield p
        edit(d, p, op)
        d = [d[i] for i in deal]


def prefix_test(slots):
    # A separate, optional cross-check. Digit, two DIFFERENT separators,
    # then a capital. Reserve one block of 26 letters at each end of the
    # non-digit alphabet. No fixed punctuation locations are required.
    _, p, q, r = slots
    return 26 <= p < 47 and 26 <= q < 47 and p != q and 47 <= r < 73


def find_rule(rows, deck, verbose=False):
    occurrences, width = motif(rows)
    ends = {}
    for m, j in occurrences:
        ends[m] = max(ends.get(m, 0), j + width)
    winners = []
    plausible = []
    ops = ["none"] + [
        f"{q} {a}" for q in ("first", "last") for a in ("in", "out", "swap", "reverse")
    ]
    for name, deal in deals(len(deck)):
        for op in ops:
            pieces = {
                m: list(read_slots(rows[m][:end], deck, op, deal))
                for m, end in ends.items()
            }
            slices = [pieces[m][j : j + width] for m, j in occurrences]
            hits = sum(len(set(col)) == 1 for col in zip(*slices))
            if hits == width:
                winners.append((name, deal, op))
            # The repeat test above uses no alphabet assumption.
            prefix = list(read_slots(rows[0][:4], deck, op, deal))
            if prefix_test(prefix):
                plausible.append((name, op))
            if verbose:
                print(f"{name:24s} {op:15s} {hits:2d}/{width}", prefix)
    print("Separate four-symbol format check", plausible)
    print(
        len(ops) * len(list(deals(len(deck)))),
        "physical rules,",
        len(winners),
        "pass the repeat test",
    )
    ((name, deal, op),) = winners
    print("Inferred rule", op, "then", name)
    return op, deal


def alphabet(slots, base=0):
    counts = Counter(p for row in slots for p in row)
    space = counts.most_common(1)[0][0]
    (period,) = {row[1] for row in slots}
    assert all([p for p in row if p != space][-1] == period for row in slots)
    digit0 = slots[0][0] - 1
    assert [row[0] for row in slots] == list(range(digit0 + 1, digit0 + 1 + len(slots)))
    print(
        "Distinct slots",
        len(counts),
        "most frequent",
        space + base,
        "second and final",
        period + base,
    )
    letters = {space: " ", period: "."}
    letters.update(enumerate(digits, digit0))
    letters.update(enumerate(ascii_uppercase, digit0 - len(ascii_uppercase)))
    lower_candidates = []
    for lower in (ascii_lowercase, ascii_lowercase[::-1]):
        letters.update(enumerate(lower))
        print(
            "Read with",
            lower[:3],
            repr("".join(letters.get(p, "_") for p in slots[0][:40])),
        )
        # The elementary frequency check selects a direction independently
        # of any known word. E is much more frequent than V in English.
        if counts[lower.index("e")] > counts[lower.index("v")]:
            lower_candidates.append(lower)
    (chosen,) = lower_candidates
    letters.update(enumerate(chosen))
    # Two remaining marks. One separates question and answer in every line.
    (question,) = [
        p
        for p in counts
        if p not in letters and all(row.count(p) == 1 for row in slots)
    ]
    letters[question] = "?"
    (comma,) = set(counts) - set(letters)
    letters[comma] = ","
    print("Question and comma inferred from context", question + base, comma + base)
    return letters


def encode(text, alphabet, deck, op, deal):
    # Forward direction uses old-index -> destination, inverse of the
    # decryption gather. It doesn't consult the original rows or slots.
    dest = [deal.index(i) for i in range(len(deck))]
    indexes = {c: i for i, c in alphabet.items()}
    d = deck.copy()
    result = []
    for c in text:
        p = indexes[c]
        result.append(d[p])
        edit(d, p, op)
        old = d.copy()
        for i, k in enumerate(dest):
            d[k] = old[i]
    return result


def solve(rows, verbose=False):
    msgs, n, order = inscriptions.read(rows)
    print("Symbols", n, "vertex orders", order)
    starts = [r[0] for r in msgs]
    print("Opening cards", *starts)
    seed, mode = infer(starts, n, True)
    deck = shuffle(n, seed, mode)
    assert deck[-len(starts) :] == starts
    op, deal = find_rule(msgs, deck, verbose)
    slots = [list(read_slots(row, deck, op, deal)) for row in msgs]
    lookup = alphabet(slots)
    texts = ["".join(lookup[p] for p in row) for row in slots]
    width = max(len(row) for msg in rows for row in msg) * 2 // 3
    rebuilt = []
    for text in texts:
        print(repr(text))
        codes = encode(text, lookup, deck, op, deal)
        rebuilt.append(inscriptions.typeset(codes, order, width))
    assert rebuilt == rows
    print(
        "Round trip",
        sum(len(s) for r in rebuilt for s in r),
        "eyes,",
        sum(map(len, rebuilt)),
        "rows",
    )
    return seed, deck, rebuilt


def main():
    if not __debug__:
        raise SystemExit("Run without -O so checks are enabled")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game", type=Path, help="Folder containing noita.exe")
    p.add_argument(
        "--emulate",
        action="store_true",
        help="Check RNG pieces with Unicorn and pefile",
    )
    p.add_argument(
        "--verbose", action="store_true", help="Print every physical model score"
    )
    args = p.parse_args()
    if args.emulate and not args.game:
        p.error("--emulate requires --game")
    if args.game:
        groups = inscriptions.literal_groups((args.game / "noita.exe").read_bytes())
        rows = list(map(inscriptions.unpack, groups))
    else:
        rows = inscriptions.source()
    seed, deck, rebuilt = solve(rows, args.verbose)
    if args.game:
        assert list(map(inscriptions.pack, rebuilt)) == groups
        print("Matched", sum(map(len, groups)), "original 64-bit words")
        if args.emulate:
            import game_clues
            from layout import inspect

            inspect((args.game / "noita.exe").read_bytes())
            assert game_clues.verify(args.game, seed)[1] == deck
    print("PASS")


if __name__ == "__main__":
    main()
