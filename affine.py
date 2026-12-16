"""Cross-check without assuming an interleave. See MATH.md.

Assume two punctuation slots and an edit taking the selected card to the
bottom or the bottom to the selected slot. The deal may be ANY affine map.
"""

import inscriptions
import seed
from solve import motif, read_slots


def candidates(n, u, v, p, q):
    # All slots here are zero based. F(u) = p, hence b = p - a*u.
    # After the first deal the second punctuation card is at F(v).
    # If it moves by delta, the next deal needs F(F(v) + delta) = q.
    assert n % 4 == 3
    for delta in (-1, 0, 1):
        A, B, C = (v - u) % n, (p - u + delta) % n, (p - q) % n
        discr = (B * B - 4 * A * C) % n
        root = pow(discr, (n + 1) // 4, n)
        if root * root % n != discr:
            continue
        for sign in (-1, 1):
            a = (-B + sign * root) * pow(2 * A, -1, n) % n
            if a:
                yield a, (p - a * u) % n
    # If the second punctuation card is itself the bottom card, insertion
    # can move it farther than one, directly from n-1 to p.
    a = (n - 1 - p) * pow(v - u, -1, n) % n
    yield a, (p - a * u) % n


def main():
    if not __debug__:
        raise SystemExit("Run without -O so checks are enabled")
    msgs, n, _ = inscriptions.read(inscriptions.source())
    headers = [row[0] for row in msgs]
    deck = seed.shuffle(n, *seed.infer(headers, n))
    (u,) = {deck.index(row[1]) for row in msgs}
    (v,) = {deck.index(row[2]) for row in msgs}
    assert max(u, v) < n - len(headers)
    p, q = 26, 28
    occ, width = motif(msgs)
    passed = []
    for a, b in sorted(set(candidates(n, u, v, p, q))):
        gather = [(k - b) * pow(a, -1, n) % n for k in range(n)]
        for op in ("last in", "last out"):
            first = list(read_slots(msgs[0][:4], deck, op, gather))
            if first[1:3] != [p, q]:
                continue
            pieces = {
                tuple(list(read_slots(msgs[m][: j + width], deck, op, gather))[j:])
                for m, j in occ
            }
            print(
                "a, b",
                a,
                b,
                op,
                "E1 fourth slot",
                first[3],
                "distinct versions",
                len(pieces),
            )
            if len(pieces) == 1:
                passed.append((a, b, op))
    (answer,) = passed
    print("Selected by repetitions", answer)


if __name__ == "__main__":
    main()
