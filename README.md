# Noita eye messages

[How to solve it](solution.md) · [Seed calculation](MATH.md) · [Game code](GAME.md)

The nine messages use the same 83-card deck. Six opening triangles give enough information to calculate the shuffle seed, `234899046`, without trying seeds. The other three openings tell us how to round the random numbers.

The deck changes after every character. Move the last card into the selected slot, split the deck into 41 and 42 cards, then interleave the halves starting with the longer one. Reset the deck at the start of each message.

## Run it

From this directory, with Python 3.9 or later and no extra packages, run

```sh
python direct.py
```

This recovers the seed from [the eye rows](eyes.txt), prints the nine messages and encrypts them again. It checks all 3,108 eyes and 86 row breaks. To read the ciphertext directly from the tested Windows build and compare all 150 packed integers, run

```sh
python direct.py --game "path/to/Noita"
```

For a second check, `python solve.py --verbose` tests 45 deck rules using repeated patterns alone to select the update. Only one matches all four copies of the same passage.

For the [interactive walkthrough](trace.html), download the HTML file and open it locally. It works offline.

## The nine messages

This keeps the wording in the game. The fourth message also has one trailing space, preserved in [messages.txt](messages.txt).

1. What is more valuable gold or the knowledge to make gold? The knowledge to make gold, of course.

2. What is more valuable life or the knowledge to create life? The knowledge to create life, of course.

3. What is more valuable happiness or the knowledge to create happiness? The knowledge to create happiness, of course.

4. If gold has no value, why do seek it? We seek it, so our God can use the riches to gain knowledge.

5. If our lives have no value, why do we live? We live to serve our God, so that our God may gain knowledge through our lives and deaths.

6. If happiness has no value, why do we exist? We exist to serve our God, may our God use our empty lives to gain knowledge.

7. If our God has no eyes, how can our God see? We must give our eyes to our God, so that our God can see what is true.

8. If our God has no hands, how can our God feel? We must give our hands to our God, so that our God can feel the truth.

9. If our God has no ears, how can our God hear? We must give our ears to our God, so that our God hear the truth.

## Credits

- Seed `234899046` and the nine-opening match first published by Chase Brower ([camelCase12/noita-brief](https://github.com/camelCase12/noita-brief), 13 Dec 2026)
- [Patterns and cipher research](https://github.com/Lymm37/eye-messages/wiki) by the silmä community, especially Lymm, Pyry, Toboter and CodeWarrior0
- [Eye transcoder](https://gist.github.com/Xkeeper0/a6eda18571ef889be291822c400cc6c8) by Xkeeper0
- Further research by [ngraham20](https://github.com/ngraham20/NoitaCryptographyResearch), [hansborr](https://github.com/hansborr/noita-eye-puzzle-scratchpad), [trapperl](https://github.com/trapperl/noita-eye-puzzle), [lamia-zamia](https://github.com/lamia-zamia/Noita_eyes) and [mvelzel](https://github.com/mvelzel/eye-vibe)

We found the deck update through a [larger search](https://github.com/Amon0x/noita-eyes/blob/11bc46166c338c6fc1317f52d4651b2c62e25184/solution.md). The shorter derivation here came afterwards. The west and east message order suggests the interleave, but we don't know whether the developers intended that clue.
