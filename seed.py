"""Recover a Park-Miller state from approximate swap positions by linear algebra."""

from fractions import Fraction as Q
from functools import cache

A = 16807
M = 2**31 - 1


def dot(x, y):
    return sum(a * b for a, b in zip(x, y))


def minus(x, k, y):
    return [a - k * b for a, b in zip(x, y)]


@cache
def short_rows(n, a=A, m=M):
    """LLL on the recurrence, independent of all eye data. Exact arithmetic."""
    rows = [[0] * n for _ in range(n)]
    rows[0][0] = m
    for i in range(1, n):
        rows[i][i - 1 : i + 1] = [-a, 1]

    # The first n-1 vectors are already orthogonalized when we advance.
    orth = []
    sizes = []
    while len(orth) < n:
        k = len(orth)
        for j in reversed(range(k)):
            q = round(Q(dot(rows[k], orth[j]), sizes[j]))
            if q:
                rows[k] = minus(rows[k], q, rows[j])
        v = rows[k]
        for u, size in zip(orth, sizes):
            mu = Q(dot(v, u), size)
            v = minus(v, mu, u)
        length = dot(v, v)
        if k and length < (Q(3, 4) - mu * mu) * sizes[-1]:
            rows[k], rows[k - 1] = rows[k - 1], rows[k]
            orth.pop()
            sizes.pop()
        else:
            orth.append(v)
            sizes.append(length)
    return rows


def linear_solve(h, rhs):
    """Gauss-Jordan elimination over rationals."""
    aug = [list(map(Q, list(row) + [b])) for row, b in zip(h, rhs)]
    for i in range(len(h)):
        j = next(j for j in range(i, len(h)) if aug[j][i])
        aug[i], aug[j] = aug[j], aug[i]
        aug[i] = [v / aug[i][i] for v in aug[i]]
        for k in range(len(h)):
            if k != i:
                aug[k] = minus(aug[k], aug[k][i], aug[i])
    return [row[-1] for row in aug]


def swaps(headers, size):
    """Fix the final positions in descending order, tracking displaced cards."""
    deck = list(range(size))
    result = []
    for k, card in enumerate(reversed(headers)):
        i = size - 1 - k
        j = deck.index(card)
        if j > i:
            raise ValueError("A required card is already locked")
        result.append((i, j))
        deck[i], deck[j] = deck[j], deck[i]
    return result


def infer(headers, size, verbose=False):
    pairs = swaps(headers, size)
    approx = [Q(j, i) for i, j in pairs]
    rows = short_rows(len(pairs))
    bounds = []
    rhs = []
    for row in rows:
        # Exact recurrence implies row dot (states / M) is an integer.
        assert sum(t * pow(A, k, M) for k, t in enumerate(row)) % M == 0
        # Both round(i*x) and floor((i+1)*x) are within 1 of i*x.
        error = sum(Q(abs(t), i) for t, (i, _) in zip(row, pairs))
        bounds.append(error)
        assert error < Q(1, 2)
        value = dot(row, approx)
        if abs(value - round(value)) > error:
            raise ValueError("Incompatible openings")
        rhs.append(round(value))
    states = linear_solve(rows, [v * M for v in rhs])
    if not all(s.denominator == 1 and 0 < s < M for s in states):
        raise ValueError("Incompatible states")
    states = list(map(int, states))
    seed = states[0] * pow(A, -1, M) % M
    if not all(prev * A % M == cur for prev, cur in zip([seed] + states, states)):
        raise ValueError("Incompatible recurrence")
    modes = []
    for name, f in MODES.items():
        hits = sum(f(i, s) == j for (i, j), s in zip(pairs, states))
        if verbose:
            print(name, hits, "of", len(pairs), "swap indices agree")
        if hits == len(pairs):
            modes.append(name)
    if len(modes) != 1:
        raise ValueError("No unique rounding convention")
    if verbose:
        print("Swap indices", *(j for i, j in pairs))
        print("Largest possible error", float(max(bounds)))
        print("Rounded linear combinations", *rhs)
        print("States", *states)
        print("Recovered seed", seed)
        # All constant offsets for the endpoint-preserving conversion
        # j=floor(i*s/M+beta), including round-to-nearest at beta = 1/2.
        errors = [j - Q(i * s, M) for (i, j), s in zip(pairs, states)]
        low, high = max([Q(0)] + errors), min([Q(1)] + [1 + v for v in errors])
        print("Allowed bias interval [low,high)", float(low), float(high))
    return seed, modes[0]


MODES = {
    "floor": lambda i, s: (i + 1) * s // M,
    "nearest": lambda i, s: (i * s + M // 2) // M,
}


def shuffle(size, seed, mode):
    deck = list(range(size))
    for i in range(size - 1, 0, -1):
        seed = A * seed % M
        j = MODES[mode](i, seed)
        deck[i], deck[j] = deck[j], deck[i]
    return deck
