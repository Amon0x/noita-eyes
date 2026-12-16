"""Cross-checks after the derivation. No changes to the input files."""

import random

import direct
import inscriptions
import seed
import solve


def main():
    if not __debug__:
        raise SystemExit("Run without -O so checks are enabled")
    msgs, n, _ = inscriptions.read(inscriptions.source())
    v = [m[0] for m in msgs]
    a = direct.recover_six(v[-6:], n, False)
    b, mode = seed.infer(v, n)
    assert a == b
    deck = seed.shuffle(n, b, mode)
    assert deck[-len(v) :] == v
    print("Six-header and nine-header derivations agree.")
    # Try a completely unrelated scalar and conversion for each test.
    # An ambiguous conversion is possible if both make the same nine choices.
    rng = random.Random(101)
    ok = both = 0
    for _ in range(100):
        x = rng.randrange(1, seed.M)
        kind = rng.choice(list(seed.MODES))
        suffix = seed.shuffle(n, x, kind)[-len(v) :]
        if all(seed.shuffle(n, x, k)[-len(v) :] == suffix for k in seed.MODES):
            both += 1
            continue
        assert seed.infer(suffix, n) == (x, kind)
        ok += 1
    print(
        ok,
        "synthetic states and conversions recovered exactly,",
        both,
        "indistinguishable conversions skipped.",
    )
    # Single-symbol negative controls. These are perturbed data, never
    # candidates used by the solve. Keep all nine opening labels distinct.
    tries = 0
    passes = []
    for j in range(len(v)):
        for c in sorted(set(range(n)) - set(v)):
            alt = v.copy()
            alt[j] = c
            tries += 1
            try:
                result = seed.infer(alt, n)
            except ValueError:
                continue
            passes.append((j, c, result))
    assert passes == [(0, seed.shuffle(n, b, "floor")[-len(v)], (b, "floor"))]
    print(tries, "single-card replacements. Only surviving change", passes)
    # Independent, one-based location arithmetic vs direct packet moves.
    op, perm = solve.find_rule(msgs, deck)
    for p in range(n):
        d = list(range(n))
        solve.edit(d, p, op)
        gathered = [d[i] for i in perm]
        for k in range(n):
            new = p if k == n - 1 else k + (k >= p)
            dest = direct.deal(new + 1, 2, n) - 1
            assert gathered[dest] == k
    print(
        "The update formulas agree on all", n * n, "(selection, card position) pairs."
    )
    print("PASS")


if __name__ == "__main__":
    main()
