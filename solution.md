# Solving the eyes from six openings

The first three messages start like this.

```text
E1   50  66  5  48  62  13  75  29  24  61
W1   80  66  5  48  62  13  75  29  24  61
E2   36  66  5  48  62  13  75  29  24  61
```

Only the first number changes. In fact, the next 24 are identical. The [community's guess](https://github.com/Lymm37/eye-messages/wiki/Message-Starts) was that the messages might be numbered. If so, the first triangle of each message gives us one character we already know.

## Reading the triangles

Number the eye directions from 0 to 4 in the order center, up, right, down, left. Take the staggered rows in pairs.

```text
a b f
 c e d
```

Read `abc` and `def` as base-5 numbers. For example, E1 begins with `200` and `231`, giving 50 and 66. For each triangle orientation, only one of the six vertex orders gives the full range 0–82 without gaps. [inscriptions.py](inscriptions.py) checks this.

Think of those 83 numbers as labels on cards. The card you see is the ciphertext. Its position in the deck, called its slot, gives the character. Every message starts with the same shuffled deck.

## Getting the seed

Here are the first cards in the order the game stores the messages.

```text
 E1 W1 E2 | W2 E3 W3 E4 W4 E5
 50 80 36 | 76 63 34 27 77 33
```

Assume the alphabet ends in `0123456789`. Then the cards for 1 through 9 must occupy the last nine slots. **Set the first three openings aside.**

The [game code](GAME.md) offers two leads. The routine that places the eyes uses the Park–Miller generator. Two Lua scripts use a backwards Fisher–Yates shuffle. Start with cards 0 through 82 in order and try combining those two ingredients.

A backwards shuffle fills the last slot first. Card 33 must go there, then 77 must go into the next slot, and so on. None of the six cards has moved before its turn, so we know the first six swaps.

```text
Slot to fill     82  81  80  79  78  77
Swap with        33  77  27  34  63  76
```

Each swap tells us roughly how big a random draw was. For instance, the first was about 33/82. The draws are related by a known formula, so we can combine those rough measurements into six equations with exact integer answers.

This is the part that takes some math. [The derivation](MATH.md) shows how lattice reduction finds the equations and how to check them with ordinary arithmetic. Solving gives the first generated state `873322936`. Undoing one generator step gives **`234899046`**, the seed [Chase Brower first published](https://github.com/camelCase12/noita-brief).

Both common ways to convert a draw into an index fit the six swaps. Now predict the three openings we set aside.

| Index for a draw x at slot i | E1 | W1 | E2 |
| --- | ---: | ---: | ---: |
| Floor of (i + 1) × x | 51 | 80 | 36 |
| Nearest integer to i × x | 50 | 80 | 36 |
| Actual | 50 | 80 | 36 |

Nearest rounding wins. Here is the full initial shuffle in Python.

```python
d = list(range(83))
s = 234899046
for i in range(82, 0, -1):
    s = 16807 * s % 2147483647
    j = round(i * s / 2147483647)
    d[i], d[j] = d[j], d[i]
```

## A possible hint in the map

The game puts four messages in the west and five in the east. Write out the western group first, then put the messages back in numerical order.

```text
West then east   W1 W2 W3 W4 | E1 E2 E3 E4 E5
Message order    E1 W1 E2 W2 E3 W3 E4 W4 E5
```

That's a perfect interleave starting with the longer half. Try it on 83 cards. Split after 41 and take one card from the second half, one from the first, and so on.

**Count slots from 1 for the next example.** Slots 1, 2 and 3 go to 2, 4 and 6. Slots 42 and 43 go to 1 and 3. In other words, double the slot number modulo 83, counting zero as the last slot.

## Why the last card moves

Every message starts with a different card followed by **66 and 5**. Suppose the line starts with a number, a period and a space. Also suppose that the move before each interleave only affects cards from the selected slot to the end. The numbers 1–9 occupy slots 75–83, so that first move leaves both 66 and 5 alone.

| Card | Starting slot | After the first interleave |
| --- | ---: | ---: |
| 66 | 55 | 27 |
| 5 | 69 | 55 |

Slot 27 is a plausible place for a period, right after 26 letters. You can even work backwards from that guess. For a shuffle that multiplies each slot by a constant, `55 × a ≡ 27 (mod 83)` gives `a = 2`.

Now card 5 is exactly where 66 started. Interleaving again would put it in slot 27 too. Every message would begin with two periods.

Moving a single card between the selected slot and the end shifts any card in between by at most one place. That leaves three possibilities for card 5.

| Slot before the next interleave | Slot afterwards | Reading |
| ---: | ---: | --- |
| 54 | 25 | A letter |
| 55 | 27 | Another period |
| 56 | 29 | Room for a space |

To get a different separator, card 5 has to shift one slot towards the end. Taking the last card and inserting it at the selected slot does exactly that.

Inserting it just **after** the selected card would also work here. The first difference comes at the eighth character of E1. One gives `1. What ` and the other gives `1. WhatN`. There’s a way to settle this before reading any English.

## Four copies of the same pattern

Look for repeated symbols with the same spacing, even when the numbers themselves change. Among patterns that appear twice without overlap in each of two messages, one has the most links between repeated symbols. Both scripts find it directly in the eyes.

```text
Pattern    A.....BCD.ED.BE.CA
W1         offsets 34 and 64
E2         offsets 39 and 74
```

Each letter marks a repeated card. Each dot stands for a card that appears only once in that stretch. Offsets start at zero and include the message number.

If these are four copies of the same phrase, all four should select identical slots. Inserting after gives four different sequences. **Inserting before gives the same 18 slots every time.** The phrase turns out to be `he knowledge to cr`.

[solve.py](solve.py) also checks this without assuming where the period and space go. For the move, it tries doing nothing or using either end of the deck to insert, extract, swap or reverse. For the deal, it tries leaving the deck alone, interleaving with either half first, or undoing either interleave. Only one of the 45 combinations passes. [affine.py](affine.py) keeps the punctuation guess and [derives the deal](MATH.md#finding-the-deal-without-the-map) without using the map analogy.

## Reading the alphabet

Slot 29 is the most frequent. It works as a space. Slot 27 comes after each message number and ends every line once trailing spaces are ignored. It works as a period. Place capitals immediately before the digits and try the first 26 slots in both directions.

```text
Forward   1. Wszg rh nliv ezofzyov
Reverse   1. What is more valuable
```

The scripts choose the direction in which E occurs more often than V. Of the remaining two punctuation marks, one appears exactly once in every message, between the question and its answer. The other reads as a comma. Only 40 slots occur, so some of the original alphabet remains unknown.

| Slot, counting from 1 | Python index | Character |
| --- | --- | --- |
| 1–26 | 0–25 | `zyxwvutsrqponmlkjihgfedcba` |
| 27, 28, 29 | 26, 27, 28 | Period, comma, space |
| 34 | 33 | Question mark |
| 48–73 | 47–72 | `ABCDEFGHIJKLMNOPQRSTUVWXYZ` |
| 74–83 | 73–82 | `0123456789` |

To encrypt, look up each character's slot and output the card in that slot. For either direction, update the deck after every character, including the message number. In Python, with zero-based index `p`, the update is

```python
d.insert(p, d.pop())
d[::2], d[1::2] = d[41:], d[:41]
```

Start a fresh shuffled deck for each message. Keep the deck when a row wraps. Encrypting [the nine texts](messages.txt) reproduces the original eyes, line breaks and packed game data.
