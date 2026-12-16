# Noita eye messages

[How the cipher was solved](solution.md)

Read each triangle of three eyes as a base-5 number. Center, up, right, down and left correspond to 0 through 4.

Start each message with a deck numbered 0 to 82. Shuffle it using Fisher–Yates with a Park–Miller seed of `234899046`. This is the only seed that puts the nine opening symbols in positions 74–82, which encode the digits 1–9.

For each triangle, find its number in the deck. Its position gives the character in `ALPHABET`. Insert the last card at that position, then split the deck into 41 and 42 cards. Interleave the halves starting with the 42-card half.

## Verification

```sh
python noita_eyes.py --recover --verify
```

This recovers the seed, prints all nine messages and re-encrypts them to check all 3,108 eyes. Requires Python 3.9+ with no dependencies.

Add `--exe "path/to/noita.exe"` to check the 150 packed values against the supported game build. Run `python rediscover.py` to derive the shuffle from the repeated pattern in West 1.

<details open>
<summary>Read the nine decrypted messages</summary>

1. What is more valuable gold or the knowledge to make gold? The knowledge to make gold, of course.

2. What is more valuable life or the knowledge to create life? The knowledge to create life, of course.

3. What is more valuable happiness or the knowledge to create happiness? The knowledge to create happiness, of course.

4. If gold has no value, why do seek it? We seek it, so our God can use the riches to gain knowledge.

5. If our lives have no value, why do we live? We live to serve our God, so that our God may gain knowledge through our lives and deaths.

6. If happiness has no value, why do we exist? We exist to serve our God, may our God use our empty lives to gain knowledge.

7. If our God has no eyes, how can our God see? We must give our eyes to our God, so that our God can see what is true.

8. If our God has no hands, how can our God feel? We must give our hands to our God, so that our God can feel the truth.

9. If our God has no ears, how can our God hear? We must give our ears to our God, so that our God hear the truth.

</details>

## Credits

- Seed `234899046` and the nine-opening match first published by Chase Brower ([camelCase12/noita-brief](https://github.com/camelCase12/noita-brief), 13 Dec 2026)
- [Patterns and cipher research](https://github.com/Lymm37/eye-messages/wiki) by the silmä community, especially Lymm, Pyry, Toboter and CodeWarrior0
- [Eye transcoder](https://gist.github.com/Xkeeper0/a6eda18571ef889be291822c400cc6c8) by Xkeeper0
- Further research by [ngraham20](https://github.com/ngraham20/NoitaCryptographyResearch), [hansborr](https://github.com/hansborr/noita-eye-puzzle-scratchpad), [trapperl](https://github.com/trapperl/noita-eye-puzzle), [lamia-zamia](https://github.com/lamia-zamia/Noita_eyes) and [mvelzel](https://github.com/mvelzel/eye-vibe)
