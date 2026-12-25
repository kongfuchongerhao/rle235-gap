# Design: bulk-C run-length decoding

## Problem shape

Input: one file `/input/<id>.in`, a single line of letter+count
pairs (`a3b12c1`) terminated by LF. Output: `/output/<id>.out`,
the expanded string plus LF. Directories are overridable via
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`. This is a speed
contest, so the design goal is to keep every per-pair operation
inside C loops and out of the Python interpreter.

## Pipeline

1. **Read once, strip once.** The file is read as `bytes`;
   `raw.split()` drops the trailing LF (and any stray whitespace)
   in one C pass.
2. **Letters via translate-delete.** `data.translate(None, digits)`
   deletes every digit byte, leaving the letters in order. One
   pass, no scanning logic in Python.
3. **Path selection by length.** If `len(data) == 2 * len(letters)`
   then each pair is exactly two bytes, so every count is a single
   digit. This O(1) check picks the fast path whenever the input
   allows it.
4. **Single-digit counts.** Counts live at odd offsets, so
   `data[1::2]` stride-slices them out and a prebuilt translate
   table maps digit chars `'0'..'9'` to values `0..9`. The result
   is a `bytes` object whose iteration yields ints — zero
   conversion calls.
5. **Multi-digit counts.** A second translate table rewrites every
   letter to a space; `split()` then yields the count tokens in
   order. `map(TOKEN_TO_INT.get, tokens)` converts them through a
   dict prebuilt for `0..128`, avoiding `int()` call overhead for
   the overwhelmingly common small counts. Tokens above 128 miss
   the table (`None`) and are patched with `int()` in a short
   comprehension — this branch only runs when such counts exist,
   so the common path stays loop-free.
6. **Expansion.** `"".join(map(str.__mul__, letters, counts))`
   builds each run inside `map`'s C loop and concatenates once.
   The result is encoded and written with its trailing LF in a
   single `write`.

Tables and the token dict are built once at import; the timed
path only touches them.

## Complexity

Let `n` be the input length, `k` the number of pairs, and `m`
the decoded length.

- Time: `O(n + m)` — a constant number of linear C passes over
  the input (translate, slice/split, map) plus one linear pass
  building the output. No Python-level per-pair work on either
  path except the rare >128 patch, which is `O(k)` worst case
  but only when huge counts are present.
- Space: `O(n + m)` for the letter string, count sequence, and
  the joined output; tables are fixed-size (256-byte translate
  tables, 129-entry dict).

## Why not the obvious approaches

- A hand-written scan loop pays interpreter cost per byte/pair —
  orders of magnitude slower at contest sizes.
- `re.findall` + loop still materializes tuples and loops in
  Python to expand; regex is also explicitly out of bounds here.
- `int()` per token is correct but call-heavy; the dict + patch
  scheme keeps the common case in `map` and only pays for the
  outliers.
