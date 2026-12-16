# What the game supplies

Run from this directory. The programs read a local installation. They don't launch the game, load saves, install mods or edit game files.

```powershell
python -X utf8 direct.py --game "C:\path\to\Noita"
python -m pip install pefile unicorn
python -X utf8 solve.py --game "C:\path\to\Noita" --emulate
```

Both commands with `--game` start with the game's own ciphertext. They ignore `eyes.txt` and `messages.txt`. The optional emulator checks are specific to the Windows executable with SHA-256 `808d2a0ab51ea0b46e9ad2aeb3327a4b0ce3feae04f32ba26326bf585b5779bd`. Addresses below are virtual addresses in this build unless labeled otherwise.

## Reading the messages

[inscriptions.py](inscriptions.py) scans for nine consecutive branches that test the message ID and assemble packed words. It finds one match at file offset `0x21e1b0`. Each word stores base-seven digits. The values 1 through 5 mean the five eye directions, 6 ends a row and 0 ends a word. When re-encoding, the program packs greedily while reserving space for the trailing zero, without supplying individual word lengths.

[layout.py](layout.py) reads the five bitmap initializers near `0x61e8ca`. The pupils confirm center, up, right, down and left. The eyes are 11 by 7 pixels with a 12-pixel horizontal stride, a 6-pixel vertical stride and a 6-pixel offset on alternating rows. A sweep across two rows alternates the upper and lower centers. This suggests interleaving, but the drawing alone doesn't fix a deck cut.

## A shuffle suggested by the game

[game_clues.py](game_clues.py) checks the following using `data/data.wak` and selected machine instructions in a private Unicorn emulator.

* The placement loop at `0x61ff80` uses the Park–Miller multiplier 16807 and modulus 2147483647. It places already encoded messages. The placement XOR value 239847392 is separate. Its constructor advances once. The seed recovered by the equations refers to the internal state immediately before the first shuffle draw.
* The loops beginning at line 37 of `data/scripts/perks/perk.lua` and line 18 of `data/biome_impl/biome_map_newgame_plus.lua` use descending Fisher–Yates with `Random(1,i)`.
* The registered integer `Random` scales by the number of choices and truncates. A branch of `RandomDistribution` at `0x7ca3f9` scales by the endpoint difference and calls `roundf`. The latter normally follows a nonuniform rejection sampler.
* Combining a single uniform `Randomf` draw with the second branch's final conversion reproduces all 82 swap choices of the exact nearest-integer solution. The harness supplies the external roundf for nonnegative inputs and its result spill. Integer Random differs on 15 choices. The two Lua scripts use the integer API. Calling RandomDistribution directly would consume additional draws.

The suggested composition is an experiment. No call site showing the original encryption has been identified.

## West and east

The world-generation callers at `0xb0a72a` and `0xb0a7d3` pass −1 for west and +1 for east. The parity check at `0x61ff61` occurs before the position draw. It allows IDs 1, 3, 5, 7 in the west and IDs 0, 2, 4, 6, 8 in the east.

The emulator supplies a controlled 70 by 48 biome grid based on the dimensions in the archive. It replaces biome eligibility and records draw calls. Both sides start with the same world seed. With every cell eligible, the first four placements use four matching coordinate attempts on each side. With only every seventh cell eligible, they use thirteen matching attempts. Each pair is separated by two world widths. This tests the dispatch and retries, without asserting what tiles every live world generates.

In west-then-east order, the list of IDs is `1 3 5 7 0 2 4 6 8`. The old zero-based index i goes to `(2i+1) mod 9` in ID order. Count from one instead, and this is doubling modulo 9. Applying the same split to 83 cards gives the recovered deal.

The geographic order, numeric ID order and parity split are observable. The leap from that pattern to a cipher instruction is a conjecture. The independent repetition check also tests the opposite cut and both inverse deals.
