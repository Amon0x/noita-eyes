# Six observations, one state

The seed calculation takes the last six opening cards as input. The first three are held out until the rounding check. These six are convenient because a shuffle fills the deck from the end. Five draws at about 80 choices per draw are already comparable in information content to a 31-bit state. The sixth gives some margin. This is a sufficient set, with no claim of minimality.

## The measurements

Use **zero-based** swap indices. Let `M = 2147483647`, `A = 16807`, `s₀` be the state before any swaps and `sₖ = A sₖ₋₁ mod M`. Put `xₖ = sₖ/M`.

The ordered starting deck contains each card at its own index. If the last six cards must be `76 63 34 27 77 33`, these are the first six steps.

```text
i   82 81 80 79 78 77
j   33 77 27 34 63 76
```

For example, the first swap sends card 33 to slot 82. The second sends card 77 to slot 81. After that swap card 81 is in slot 77. None of these displacements changes where we find the remaining four required cards. The code tracks displacements explicitly.

A draw landing at j constrains x. Endpoints may be included on both sides for safe bounds.

| Assumed conversion | Lower bound | Upper bound |
| --- | --- | --- |
| floor((i + 1)x) | j / (i + 1) | (j + 1) / (i + 1) |
| round(ix) | (j − ½) / i | (j + ½) / i |

## Why an approximate value can give an exact answer

The recurrence means `16807 x₁ − x₂` is a whole number. The same holds for each consecutive pair. Also `M x₁` is a whole number. Adding or subtracting integer multiples of such equations preserves this property.

The raw coefficients are too big to use with rounded measurements. [seed.py](seed.py) applies LLL lattice reduction to these six relations to obtain equivalent ones with small coefficients. It only uses the multiplier, modulus and dimension. It never uses the eye data to choose coefficients.

For example, the first short relation is

```text
19 x₁ − 2 x₂ − 13 x₃ − 17 x₄ + 6 x₅ − 6 x₆ = an integer
```

Substitute the measurement intervals. For a lower bound take the low end of each positive term and the high end of each negative term. Reverse those choices for the upper bound. The result lies between −7.418 and −6.639 under floor, or between −7.429 and −6.640 under nearest, to three decimals. The only possible integer in either case is −7.

Here is the entire calculation. The code uses fractions, so display rounding plays no role.

```text
             H                 floor interval       nearest interval    z
 19  -2 -13 -17   6  -6     [ -7.418, -6.639]     [ -7.429, -6.640]   -7
-11   5 -17  -5   5  22     [ 17.548, 18.360]     [ 17.779, 18.600]   18
 -3 -16 -21   6 -21  11     [-27.452,-26.480]     [-27.519,-26.534]  -27
-13 -16  -6   2  25 -21     [-22.563,-21.526]     [-22.666,-21.616]  -22
  6 -23  18  10  14  20     [ 21.409, 22.543]     [ 21.403, 22.551]   22
-15 -31  11 -36  -3   4     [-46.249,-45.015]     [-46.387,-45.137]  -46
```

## Verify it with just integer arithmetic

LLL is useful for finding H. A reader can check its validity without implementing LLL. For each row `h` calculate `h₁ + h₂ A + … + h₆ A⁵` modulo M. Every result is zero. Therefore each row dotted with the exact draw fractions is integral.

The equation is `H x = z`. To get just the first state, use the following weights.

```text
w = (60180615, −27214271, 3958695, −22361559, 25936334, −18016853)
```

Multiplying w by H gives exactly `(M, 0, 0, 0, 0, 0)`. This proves that any generator state satisfying the observations must have the same first draw. Now calculate

```text
s₁ = w · z = 873322936
s₀ = 1407677000 × s₁ mod 2147483647 = 234899046
```

The multiplier 1407677000 is the modular inverse of 16807. Replaying from this state verifies existence under either rounding rule. Combined with the preceding calculation this proves uniqueness for the six ordered observations and each of the two proposed conventions.

The held-out cards for messages 1 through 3 are `50 80 36`. Nearest predicts all three. Floor predicts `51 80 36`. The last of the nine swaps makes the difference. Its fraction is `1465118639/2147483647`, so rounding 74 times the fraction gives 50 while truncating 75 times it gives 51.

## A second proof without choosing a rounding convention

[solve.py](solve.py) uses all nine opening cards with the same method. Now track the earlier swaps carefully. The required indices are `33 77 27 34 63 76 36 27 50`. The second 27 is where the third swap put card 80.

This time assume only that `|j − ix| ≤ 1`. Every short row H has `sum(|hₖ|/iₖ) ≤ 0.479288`. Each whole number is therefore recovered by rounding the sum using `j/i` in place of each x. This includes floor and nearest and even permits varying the rounding per step. The recovered state is the same.

For a fixed conversion `floor(ix + β)`, the nine observations require `0.43184073 ≤ β < 0.50920178` (endpoints shown approximately). One half is the simplest conventional choice. Other biases are possible from the openings alone. The solver checks the rounded rule against the full message bodies.

## What this proves

The certificate rules out another initial state for this generator, deck initialization, descending shuffle and specified header placement under the stated bounds. It doesn't establish why the developers chose that state, or whether the internal state was itself obtained from another seed.

## Finding the deal without the map

This optional check keeps the guess that the two characters after the number are period and space, at **zero-based** slots 26 and 28. It drops the interleave assumption entirely. [affine.py](affine.py) allows any fixed deal of the form F(i) = ai + b modulo 83, with nonzero a. The local operation either moves the selected card to the end or brings the last card into the selected slot.

The two cards start at slots 54 and 68. The opening number is farther down, so the first local operation doesn't touch either one. Thus F(54) = 26, giving b = 26 − 54a. The other card moves to F(68) = 26 + 14a. If its slot changes by d before the next deal, we need F(26 + 14a + d) = 28. Substitution gives

```text
14a² + (d − 28)a − 2 = 0  modulo 83
```

The possible shifts are −1, 0 and +1. One exception is when the card itself reaches the last slot. That would give a = 4 and b = 59, which fails the next deal. Solve the three quadratics with the ordinary quadratic formula in modular arithmetic. A square root of a quadratic residue r is r²¹ modulo 83. Check the square to reject nonresidues and consider both signs.

| Shift | Roots | Consistency |
| --- | --- | --- |
| −1 | 36, 55 | Both allow moving the selected card to the end |
| 0 | None | No unchanged position works |
| +1 | 2, 77 | 77 puts the card at 25, outside the edited suffix |

The three remaining deals predict E1's fourth slot as 30, 2 and 69, respectively. Only the last is a capital in the proposed alphabet. It is also the only deal that gives the same slot sequence for all four copies of the repeated pattern. It gives a = 2 and b = 1, exactly the zero-based formula for the interleave.
