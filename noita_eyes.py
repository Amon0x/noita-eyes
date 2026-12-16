"""Noita eye messages. Python 3.9+, standard library only.

Run with --recover to derive the seed from the first eye triangle of each
message, --verify to check the decoded text and re-encrypt every eye,
and --exe PATH to work from a retail noita.exe instead of original_eyes.txt.
No executable is ever launched or modified.
"""
import argparse
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
LABELS = "E1 W1 E2 W2 E3 W3 E4 W4 E5".split()
SEED, MODULUS, MULTIPLIER = 234899046, 2147483647, 16807
# Nine lines in message order, LF separators, no final newline. Keep all spaces.
TEXT_SHA256 = "872b384f803bfd62d77b33f9f1241043c84ee9558d1db6e2faa6f8fb2ee914e5"
# The gaps do not occur. No assignment to them is needed to run the cipher.
ALPHABET = dict(enumerate("zyxwvutsrqponmlkjihgfedcba"))
ALPHABET.update({26: ".", 27: ",", 28: " ", 33: "?"})
ALPHABET.update(enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", 47))
SLOT = {ch: p for p, ch in ALPHABET.items()}


def shuffled(seed=SEED):
    """Descending Fisher-Yates with *nearest* rounding, using only integers."""
    d = list(range(83))
    for i in range(82, 0, -1):
        seed = MULTIPLIER * seed % MODULUS
        j = (i * seed + MODULUS // 2) // MODULUS
        d[i], d[j] = d[j], d[i]
    return d


def advance(d, p):
    """Insert the last card at the selected slot, then interleave 42 and 41."""
    d.insert(p, d.pop())
    out = [None] * 83
    out[::2] = d[41:]
    out[1::2] = d[:41]
    return out


def decrypt(codes, seed=SEED):
    d = shuffled(seed)
    chars = []
    for c in codes:
        p = d.index(c)
        chars.append(ALPHABET[p])
        d = advance(d, p)
    return "".join(chars)


def encrypt(text, seed=SEED):
    d = shuffled(seed)
    codes = []
    for ch in text:
        p = SLOT[ch]
        codes.append(d[p])
        d = advance(d, p)
    return codes


def to_codes(rows):
    """Take alternating triangles from each pair of staggered rows."""
    codes = []
    if len(rows) % 2:
        raise ValueError("Unpaired row")
    for top, bottom in zip(rows[::2], rows[1::2]):
        for j in range(0, len(top), 3):
            codes.append(int(top[j:j+2] + bottom[j], 5))
            if j+2 < len(top):
                codes.append(int(bottom[j+2] + bottom[j+1] + top[j+2], 5))
    return codes


def to_rows(codes):
    """Inverse of to_codes. Wrap after each 26 triangles (39 eyes per row)."""
    rows = []
    for k in range(0, len(codes), 26):
        top, bottom = "", ""
        for j, c in enumerate(codes[k:k+26]):
            x, y, z = str(c // 25), str(c // 5 % 5), str(c % 5)
            if j % 2 == 0:
                top += x + y
                bottom += z
            else:
                top += z
                bottom += y + x
        rows.extend([top, bottom])
    return rows


# Derive the seed without using the message bodies, ciphertext beyond the
# first symbol, or the SEED constant.
def possible_seeds(headers):
    """All nonzero Park-Miller states giving this suffix at slots 74..82."""
    cards = list(range(83))
    swaps = []
    for i, card in zip(range(82, 73, -1), reversed(headers)):
        j = cards.index(card)
        if j > i:
            return []
        swaps.append((i, j))
        cards[i], cards[j] = cards[j], cards[i]

    # Integer states s for which round(i*s/M) == j, as a half-open interval.
    def bounds(i, j):
        lo = (j * MODULUS - MODULUS // 2 + i - 1) // i
        hi = ((j + 1) * MODULUS - MODULUS // 2 + i - 1) // i
        return max(1, lo), min(MODULUS, hi)

    intervals = [bounds(*pair) for pair in swaps]
    (lo, hi), (lo2, hi2) = intervals[:2]
    inv = pow(MULTIPLIER, -1, MODULUS)
    seeds = []
    # Narrow the first interval with the second, one wrap of the RNG at a time.
    for q in range(lo * MULTIPLIER // MODULUS, (hi-1) * MULTIPLIER // MODULUS + 1):
        a = (q * MODULUS + lo2 + MULTIPLIER - 1) // MULTIPLIER
        b = (q * MODULUS + hi2 + MULTIPLIER - 1) // MULTIPLIER
        for first in range(max(a, lo), min(b, hi)):
            s = first * MULTIPLIER % MODULUS
            for low, high in intervals[2:]:
                s = s * MULTIPLIER % MODULUS
                if not low <= s < high:
                    break
            else:
                seeds.append(first * inv % MODULUS)
    return seeds


# The game packs the digits into unsigned 64-bit words. 1..5 mean eyes,
# 6 ends a row and 0 ends a word. Packing here does not use original lengths.
def pack(rows):
    words, value = [], 0
    for ch in "5".join(rows) + "5":
        digit = int(ch) + 1
        if (value * 7 + digit) * 7 >= (1 << 64):
            words.append(value * 7)
            value = 0
        value = value * 7 + digit
    words.append(value * 7)
    return words


def unpack(words):
    stream = ""
    for word in words:
        if word <= 0 or word % 7:
            raise ValueError("Bad word terminator")
        word //= 7
        part = ""
        while word:
            word, digit = divmod(word, 7)
            if digit == 0:
                raise ValueError("Embedded terminator")
            part = str(digit - 1) + part
        stream += part
    if not stream.endswith("5"):
        raise ValueError("Missing final row break")
    return stream[:-1].split("5")


EXE_SHA256 = "808d2a0ab51ea0b46e9ad2aeb3327a4b0ce3feae04f32ba26326bf585b5779bd"
STARTS = (0x21e1be, 0x21e32c, 0x21e4ad, 0x21e669, 0x21e7ea,
          0x21e9ed, 0x21ebc3, 0x21ed7f, 0x21ef3b, 0x21f0e0)


def pupil_offsets(data):
    """Recover pupil displacement from the game's five bitmap initializers."""
    def value(va):
        offset = va - 0x400c00
        return int.from_bytes(data[offset:offset+4], "little")

    def pair(low, high):
        return value(low) + (value(high) << 32)

    mask = pair(0x61e923, 0x61e92b)
    add = pair(0x61e936, 0x61e940)
    offsets = []
    for lo, hi in [(0x61e8e8, 0x61e8ef), (0x61e8cd, 0x61e8d4), (0x61e8db, 0x61e8e2),
                   (0x61e904, 0x61e90b), (0x61e8f6, 0x61e8fd)]:
        bits = ((pair(lo, hi) ^ mask) + add) >> 1
        # The five-pixel pupil is inside the middle five columns of the 11x7 eye.
        pixels = [(x-5, y-2) for y in range(5) for x in range(3, 8)
                  if abs(x-5) + abs(y-2) <= 2 and bits & (1 << (11*y + x))]
        check(len(pixels) == 5, "Unexpected pupil area")
        offsets.append(tuple(sum(axis) // 5 for axis in zip(*pixels)))
    return offsets


def extract_exe(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != EXE_SHA256:
        raise ValueError("Different build. Use original_eyes.txt or locate the constants in your build.")
    offsets = pupil_offsets(data)
    check(offsets == [(0, 0), (0, -1), (1, 0), (0, 1), (-1, 0)], "Unexpected eye directions")
    print(f"Pupil offsets for digits 0 through 4 {offsets}")
    # File offsets point at the low dword immediates of mov [ebp-0x4c], imm32.
    # The high half is written separately to [ebp-0x48] if nonzero.
    pattern = re.compile(rb"\xc7\x45\xb4(.{4})(?:(?:\x50\x8d\x4d\xa8|\x8d\x45\xb4)?\xc7\x45\xb8(.{4}))?", re.S)
    groups = []
    for a, b in zip(STARTS, STARTS[1:]):
        pairs = pattern.findall(data[a-3:b-3])
        groups.append([int.from_bytes(lo+hi, "little") for lo, hi in pairs])
    return groups


def read_rows(path):
    groups = path.read_text(encoding="utf-8-sig").strip().split("\n\n")
    result = {}
    for group in groups:
        label, *rows = group.splitlines()
        result[label] = rows
    return [result[label] for label in LABELS]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, help="read the original words from this game build")
    parser.add_argument("--recover", action="store_true", help="find the seed from the nine headers")
    parser.add_argument("--verify", action="store_true", help="check the text hash and re-encrypt every eye")
    args = parser.parse_args()
    words = extract_exe(args.exe) if args.exe else None
    rows = [unpack(g) for g in words] if words else read_rows(HERE / "original_eyes.txt")
    if words:
        print(f"noita.exe SHA-256 {EXE_SHA256}")
    codes = [to_codes(r) for r in rows]
    headers = [m[0] for m in codes]
    if args.recover:
        seeds = possible_seeds(headers)
        print(f"Ordered headers {headers}")
        print(f"All initial seeds for this shuffle and these slots {seeds}")
        check(len(seeds) == 1, "Expected exactly one seed")
        seed = seeds[0]
    else:
        seed = SEED
    check(shuffled(seed)[74:] == headers, "Header mismatch")
    plain = [decrypt(m, seed) for m in codes]
    for label, line in zip(LABELS, plain):
        print(f"{label} {line!r}")
    if not args.verify:
        return
    original = read_rows(HERE / "original_eyes.txt")
    digest = hashlib.sha256("\n".join(plain).encode("utf-8")).hexdigest()
    check(digest == TEXT_SHA256, "Plaintext hash mismatch")
    print("\nLabel  Characters  Eyes  Lines  Words  Check")
    totals = [0] * 4
    for i, label in enumerate(LABELS):
        recoded = encrypt(plain[i], seed)
        rebuilt = to_rows(recoded)
        packed = pack(rebuilt)
        check(recoded == codes[i], label + " ciphertext mismatch")
        check(rebuilt == original[i] == rows[i], label + " eye or line break mismatch")
        check(unpack(packed) == rebuilt, label + " packing mismatch")
        if words:
            check(packed == words[i], label + " original game word mismatch")
        counts = [len(recoded), sum(map(len, rebuilt)), len(rebuilt), len(packed)]
        totals = [a+b for a, b in zip(totals, counts)]
        print(f"{label:5} {counts[0]:11} {counts[1]:5} {counts[2]:6} {counts[3]:6}  PASS")
    check(totals == [1036, 3108, 86, 150], "Incorrect totals")
    print(f"Total {totals[0]:11} {totals[1]:5} {totals[2]:6} {totals[3]:6}  PASS")
    if words:
        print("All 150 reconstructed unsigned 64-bit words equal the executable constants.")


if __name__ == "__main__":
    main()
