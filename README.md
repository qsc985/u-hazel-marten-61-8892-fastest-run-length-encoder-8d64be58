[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58) [![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/qsc985/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58) [![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/qsc985/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

# Fastest Run-Length Encoder

A Python 3.13 entry for the make.fun bounty
[u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58).
It reads the only file in `/input` (one line of 1 to 900,000 lowercase
letters), run-length encodes it (`aaabbc` -> `a3b2c1`, every run counted,
including runs of length 1), and writes the encoding to `/output` under
the same id with a `.out` suffix. `MAKEFUN_INPUT_DIR` and
`MAKEFUN_OUTPUT_DIR` override those directories when set.

## Approach

Correct entries are ranked by CPU time, so the encoder keeps every
per-byte and per-run step in C and has no Python-level loop over the
input or over ordinary runs:

- **Run boundaries via big-integer XOR.** Reading the input as one
  big-endian integer `x`, `x ^ (x >> 8)` has a zero byte exactly where
  a letter repeats its predecessor and a nonzero byte at each run
  start. One `bytes.translate` turns that into a 0/1 mask.
- **Run letters via masking.** AND-ing `x` with 0xFF at run starts and
  0x00 elsewhere, then deleting the zero bytes with `translate`,
  leaves just the first letter of each run.
- **Run lengths via split.** Splitting the mask on its 1 bytes yields
  the zero run after each start; `map(len, ...)` measures them in C,
  and each piece length + 1 is the run length.
- **Output via interleave + splice.** A `bytearray` interleaves run
  letters with digit bytes by slice assignment. Runs of 10 or more
  carry a `:` placeholder digit, which a short loop then splices out
  for the real multi-digit count — that loop only touches long runs,
  which are rare in every test shape (all-length-1 runs, random
  two-letter and 26-letter lines, mixed short and very long runs, and
  digit-boundary run lengths).
- **Startup stays lean.** No `re` (importing and compiling it costs
  more than the whole encode on several tests); `array`, needed only
  when a run exceeds 255 letters, is imported lazily on that branch.

On synthetic inputs shaped like the hidden tests this runs several
times faster than the `itertools.groupby` reference and a plain
per-letter loop, including the 900,000-letter single-run case.

## License

MIT — see [LICENSE](LICENSE).
