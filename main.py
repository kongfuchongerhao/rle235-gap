"""Fastest run-length decoder: one line of letter+count pairs in,
the expanded string out.

Strategy: never loop over pairs in Python.  Every stage is a bulk
C-level operation -- bytes.translate to separate letters from digits,
strided slicing for the all-single-digit case, split + a prebuilt
dict for multi-digit counts, and map(str.__mul__, ...) + join to
expand.  No regular expressions anywhere.
"""

import os

# --- translation tables, built once at import time -------------------

_DIGIT_BYTES = b"0123456789"

# Letters -> space, so split() yields the count tokens directly.
_letter_to_space = bytearray(range(256))
for _c in b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ":
    _letter_to_space[_c] = 0x20  # ' '
LETTER_TO_SPACE = bytes(_letter_to_space)

# Digit character -> its numeric value (everything else unchanged),
# so a bytes of digit chars becomes a bytes of small ints.
_digit_value = bytearray(range(256))
for _i, _c in enumerate(_DIGIT_BYTES):
    _digit_value[_c] = _i
DIGIT_VALUE = bytes(_digit_value)
# Prebuilt token -> int map for the common small counts.  Tokens
# above the table (rare, huge runs) are patched afterwards.
TOKEN_TO_INT = {str(i).encode(): i for i in range(129)}

def decode(data: bytes) -> str:
    """Expand b'a3b12c1' to 'aaabbbbbbbbbbbbc' with bulk ops only."""
    if not data:
        return ""
    # Deleting the digits leaves exactly the letters, in order.
    letters = data.translate(None, _DIGIT_BYTES).decode("ascii")

    if len(data) == 2 * len(letters):
        # Every count is a single digit: they sit at odd offsets.
        # Stride-slice them out and turn chars into values in place;
        # iterating the resulting bytes yields ints for free.
        counts = data[1::2].translate(DIGIT_VALUE)
    else:
        # Some counts have several digits.  Blank the letters and
        # split: the pieces are the count tokens, in order.
        tokens = data.translate(LETTER_TO_SPACE).split()
        counts = list(map(TOKEN_TO_INT.get, tokens))
        if None in counts:
            # Only counts > 128 miss the table; fix just those.
            counts = [
                c if c is not None else int(t)
                for c, t in zip(counts, tokens)
            ]

    # str.__mul__ per pair inside map (C loop), one join at the end.
    return "".join(map(str.__mul__, letters, counts))


def main() -> None:
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")

    # The kit drops exactly one <id>.in file into the input dir.
    name = next(n for n in os.listdir(input_dir) if n.endswith(".in"))
    with open(os.path.join(input_dir, name), "rb") as fh:
        raw = fh.read()
    parts = raw.split()  # drops the trailing LF (and any stray space)
    data = parts[0] if parts else b""

    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, name[:-3] + ".out")
    with open(out_path, "wb") as fh:
        fh.write(decode(data).encode("ascii") + b"\n")


if __name__ == "__main__":
    main()
