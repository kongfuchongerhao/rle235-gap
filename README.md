# Fastest Run-Length Decoder in Python 3

[![make.fun](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/kongfuchongerhao/rle235-gap/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/kongfuchongerhao/rle235-gap/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)

Reads the single `<id>.in` file from `/input` (one line of
letter+count pairs such as `a3b12c1`), writes the decoded string
plus a trailing LF to `/output/<id>.out`.
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` override the directories.

## DESIGN

No per-pair Python loop, no regex: every stage is a bulk C-level
operation.

- **Separate letters**: `bytes.translate` with the digits as the
  delete set leaves exactly the letters, in order.
- **Single-digit fast path**: when `len(data) == 2 * len(letters)`
  every count is one digit sitting at an odd offset. A strided
  slice `data[1::2]` plus a digit-char-to-value translate table
  yields a `bytes` of small ints directly.
- **Multi-digit path**: a second translate table turns letters
  into spaces, `split()` produces the count tokens, and a prebuilt
  dict maps tokens `0..128` to ints via `map(dict.get, ...)`; the
  rare counts above 128 are patched with `int()` afterwards.
- **Expand**: `map(str.__mul__, letters, counts)` inside one
  `join`, then a single binary write with the trailing LF.

Complexity is linear in input plus output size, with the constant
factor dominated by C loops rather than interpreter steps. See
`DESIGN.md` for the full breakdown.
