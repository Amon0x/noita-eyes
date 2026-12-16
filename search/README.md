# Original search files

[solution.md](../solution.md) explains the results. The two programs here are the exploratory searches that produced the saved logs. They have fixed input sizes and hardware requirements. The [smaller Python search](../rediscover.py) runs without either of them.

Run the commands below from the repository root. The examples use PowerShell.

## Opening symbols

[hset.cu](hset.cu) needs an NVIDIA GPU and the CUDA compiler. The nine first triangles are the constant array `H`. To repeat the run that produced [openings.log](openings.log), use

```powershell
nvcc -O3 -std=c++17 search/hset.cu -o hset.exe
.\hset.exe 3 3 2 31
```

The arguments select generator 3 only, shuffle mask 2 and a range of 2³¹ initial states starting at zero. This is the original floor-based search. It tries one and two passes, with both ways of interpreting the deck. The log is the corresponding section of a larger run. The order of hits and timing can vary.

`10/9` means the nine cards fit in a window of ten slots, counting around the end of the deck. It isn't a score out of nine. With seed 234899046 the floor-based shuffle puts the first card at slot 1 and the other eight at 75–82. The nearest-rounding check is in [replay.py](replay.py).

## Deck update

[gram.cpp](gram.cpp) uses AVX-512 VBMI instructions. Compile and run on a CPU supporting those instructions. Use the generated input file as-is. The program assumes the lengths of these nine messages and doesn't validate arbitrary input.

```powershell
python search/replay.py --key key.txt
clang++ -O3 -march=native -std=c++17 search/gram.cpp -o gram.exe
.\gram.exe key.txt 1 0 1
```

The first command creates a new file. Each number is the initial slot of a ciphertext card in the recovered deck. This relabeling lets the search start with the identity permutation. The file contains no plaintext.

The arguments after the filename select the restricted endpoint set (0, 1, 41, 82), the full set of fixed permutations and the second list of operations first. The program compares the resulting rules against the West 1 repeat. It stops early if fewer than three of the first five slots match. It prints results with at least 16 of 18 matches. The final test count includes equivalent and padded permutations.

[gramb.log](gramb.log) is the run with these arguments. Its 11 hits all score 18/18. The first two numeric lines after each hit are the first 26 slots of E1 and W1. The source retains the endpoint bug discussed in [solution.md](../solution.md#why-the-first-hit-still-used-70-slots). The [working decoder](../noita_eyes.py) uses insertion directly.
