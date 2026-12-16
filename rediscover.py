"""Small independent search for the update rule from repetitions of unknown text.
Only the supplied eye rows are read. No language model or guess of words is used.
"""
from operator import itemgetter
from noita_eyes import HERE, read_rows, to_codes, shuffled, possible_seeds

# All indices are zero-based. The first interval is the only one used to search.
# The other offsets are checks on different messages.
TRAIN = (1, 35, 1, 65, 18)
TEST = [(2, 40, 2, 75, 23), (6, 69, 7, 72, 32), (6, 69, 8, 70, 29)]


def last_in(d, p):
    d.insert(p, d.pop())


def first_in(d, p):
    d.insert(p, d.pop(0))


def to_front(d, p):
    d.insert(0, d.pop(p))


def to_back(d, p):
    d.append(d.pop(p))


def flip_left(d, p):
    d[:p+1] = reversed(d[:p+1])


def flip_right(d, p):
    d[p:] = reversed(d[p:])


def trade(d, p):
    d[p], d[0] = d[0], d[p]


def unchanged(d, p):
    pass


def read_slots(deck, codes, op, scatter):
    d = deck.copy()
    for c in codes:
        p = d.index(c)
        yield p
        op(d, p)
        d = list(scatter(d))


def find_rules(deck, row):
    _, x, _, y, n = TRAIN
    for a in range(1, 83):
        for b in range(83):
            # Old slot i goes to (a*i + b) mod 83 after the card operation.
            source = [0] * 83
            for i in range(83):
                source[(a*i + b) % 83] = i
            scatter = itemgetter(*source)
            for op in (unchanged, last_in, first_in, to_front, to_back, trade, flip_left, flip_right):
                prev = []
                for t, p in enumerate(read_slots(deck, row[:y+n], op, scatter)):
                    if x <= t < x+n:
                        prev.append(p)
                    if t >= y and p != prev[t-y]:
                        break
                else:
                    yield op, a, b, scatter


def main():
    rows = read_rows(HERE / "original_eyes.txt")
    codes = [to_codes(r) for r in rows]
    seed, = possible_seeds([m[0] for m in codes])
    deck = shuffled(seed)
    print("Seed from headers", seed)
    print("Testing 8 card operations and 82 x 83 affine permutations")
    for op, a, b, scatter in find_rules(deck, codes[TRAIN[0]]):
        print(f"Matched W1[35:53] and W1[65:83] using {op.__name__}, a={a}, b={b}")
        slots = [list(read_slots(deck, m, op, scatter)) for m in codes]
        for i, x, j, y, n in TEST:
            hits = sum(slots[i][x+k] == slots[j][y+k] for k in range(n))
            print(f"  Check on messages {i+1} and {j+1} at {x} and {y} matched {hits}/{n}")
        print("  Slots used", len(set(sum(slots, []))))
        print("  First 25 positions of E1", *slots[0][:25])


if __name__ == "__main__":
    main()
