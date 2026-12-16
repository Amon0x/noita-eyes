# How the eye messages were solved

The useful question was whether two parts of West 1 would decrypt to the same 18 characters. We could test that without knowing a single word.

The [silmä community](https://github.com/Lymm37/eye-messages/wiki) had already worked out how to read the eyes in triangles, found the repeated patterns and proposed an 83-card deck cipher. [Chase Brower](https://github.com/camelCase12/noita-brief) first published the seed `234899046` and the match for all nine openings on 13 December 2026. What was missing was how the deck changed after each character.

## What the openings gave us

Reading the triangles as base-5 numbers gives 83 distinct symbols, numbered 0 through 82. Here are the first few from three messages.

```text
E1   50  66  5  48  62  13  75  29  24  61
W1   80  66  5  48  62  13  75  29  24  61
E2   36  66  5  48  62  13  75  29  24  61
```

Only the first number changes. In fact the next 24 are identical. If the messages were numbered 1 through 9 and each started with the same deck, the first triangle of each message would tell us where to look for nine cards.

We tested several random number generators and shuffles. The first search required the openings to be in order and missed. The [next search](search/hset.cu) relaxed that to nine cards anywhere within ten consecutive positions, allowing wraparound. That put the Park–Miller seed above on a [list of 24 candidates](search/openings.log) for one shuffle variant.

Here are the last nine slots of a descending Fisher–Yates shuffle with that seed, compared with the first triangles in order from E1, W1, E2, W2 through E5.

```text
Expected     50 80 36 76 63 34 27 77 33
Floor        51 80 36 76 63 34 27 77 33
Nearest      50 80 36 76 63 34 27 77 33
```

The difference was how a random draw became a swap index. The GPU search used `floor((i+1) * state / 2^31)`. Using `round(i * state / 2147483647)` gave all nine. Each draw updates `state = (16807 * state) % 2147483647`.

The final verifier recovers the seed much faster. A descending shuffle fixes positions 82 through 74 in its first nine swaps. Those swaps have to use indices `33 77 27 34 63 76 36 27 50`. Each one narrows the possible generator states. Only one nonzero seed satisfies all nine under this model.

## Testing a rule without guessing the words

These are the two stretches of West 1 used in the search. Positions start at zero and include the opening triangle.

```text
35–52   54 20 14 21 70 47 44 48 42 19 48 13 47 19 49 44 26 59
65–82    6 33 25 64 81 68 46 17 36 13 17 21 68 13  9 46 67 57
```

Give the first distinct number in each row the label A, the next B and so on. Reuse a label when a number repeats. Both rows give `ABCDEFGHIJHKFJLGMN`. This is one of the [isomorphs documented by the community](https://github.com/Lymm37/eye-messages/wiki/Isomorphs-%28Gap-Patterns%29).

In the deck model, the **card** is the number we see and the **slot** is the character. Two copies of a phrase can produce different card numbers because the deck has changed. But they should still select exactly the same slots.

That gave us a test for any proposed update rule.

1. Start West 1 with the shuffled deck.
2. Find each triangle's card, record its slot and apply the proposed rule. Keep going through the whole prefix, including the message number.
3. Compare the 18 slots starting at 35 with the 18 starting at 65.

Simple swaps and moving the selected card to a fixed spot didn't work. We tried pairs of operations such as moving or reversing cards, followed by a fixed rearrangement of the deck. One family sent slot `i` to `(a*i + b) % 83`. This covers rotations and interleaving the two halves, among other shuffles.

## The search result

The [original C++ search](search/gram.cpp) tried 313,740 pairs of operations. It used the shared message openings to discard pairs that moved the common cards inconsistently. That left 18,902 pairs and roughly 129 million combinations with the fixed rearrangements. Candidates that started missing the repeat were cut short.

The first hit in the [original log](search/gramb.log) was

```text
18/18 labels=70  3(0,81) + 3(0,82) + aff2,1
```

There were 11 hits. Comparing their effects for every selected slot and every card position shows that all 11 describe the same operation. For a selected slot `p`, the first hit means

1. Reverse the cards from `p` through 81.
2. Reverse the cards from `p` through 82.
3. Send each position `i` to `(2*i + 1) % 83`.

To see what the reversals do, take the last five cards and select A.

```text
A B C D E
D C B A E
E A B C D
```

That's just inserting the last card at the selected slot. The final formula puts the original positions 41–82 in the even slots and 0–40 in the odd slots. So the whole update is two lines of Python.

```python
d.insert(p, d.pop())
d[::2], d[1::2] = d[41:], d[:41]
```

## Why the first hit still used 70 slots

The search code sorted the endpoints of every reversal. When `p = 82`, it interpreted “82 through 81” as “81 through 82” and swapped the last two cards. Inserting the last card back into its own slot should leave it alone before the interleave.

That case happens on the very first character of message 9. West 1 couldn't catch it. Fixing it brought the number of distinct slots across the nine messages down from 70 to 40.

## Reading the slots

The first 25 slots of East 1 were

```text
74 26 28 69 18 25 6 28 17 7 28 13 11 8 21 28 4 25 14 5 25 24 14 21 28
```

Try reading slots 0–25 as lowercase letters in reverse alphabetical order. Leave everything else as a number.

```text
[74][26][28][69]hat[28]is[28]more[28]valuable[28]
```

That gives a space at 28 and W at 69. The numbered openings give 1–9 at 74–82. With the punctuation and capitals filled in, the line starts `1. What is more valuable `. The West 1 repeat turns out to be `e knowledge to cre`.

The same rule matched other predicted repeats in 23/23, 32/32 and 29/29 positions. Re-encrypting [all nine messages](README.md) reproduced all 3,108 eyes, 86 row breaks and 150 packed integers in the tested executable. Even the space after the last period in West 2 matters. The texts only use 40 slots, so they can't tell us the entire original alphabet.

## Reproduce it

Run these from the repository root with Python 3.9 or later. No packages are needed.

```sh
python rediscover.py
python search/replay.py
python noita_eyes.py --recover --verify
```

- [rediscover.py](rediscover.py) runs a smaller search from the eye rows alone. It tries eight card operations and 6,806 rearrangements of the form above. Only last-card insertion with `a=2, b=1` passes the West 1 test.
- [search/replay.py](search/replay.py) checks the saved hits, compares the two rounding rules and reproduces the 70-to-40 change.
- [noita_eyes.py](noita_eyes.py) recovers the seed, prints the messages and encrypts them again. Add `--exe "path/to/noita.exe"` to check the packed game data directly.

The [original search files and build commands](search/README.md) are included for anyone who wants to run the broader search.
