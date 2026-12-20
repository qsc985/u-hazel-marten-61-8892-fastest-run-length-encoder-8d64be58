"""Fastest run-length encoder.

Reads the only file in the input directory (MAKEFUN_INPUT_DIR, else
/input), encodes its one line of lowercase letters as run-length pairs
(aaabbc -> a3b2c1), and writes the encoding to the output directory
(MAKEFUN_OUTPUT_DIR, else /output) under the same id with a .out suffix.

The hot path keeps every per-byte and per-run step in C:

* Run starts are found with big-integer arithmetic: for the input read
  as one big-endian integer x, x ^ (x >> 8) has a zero byte exactly
  where a letter repeats its predecessor and a nonzero byte at every
  run start. Translating that to a 0/1 mask gives the run boundaries.
* The run letters are the input masked with 0xFF at run starts and
  0x00 elsewhere, with the zero bytes deleted by translate.
* Run lengths come from splitting the mask on its 1 bytes: the pieces
  are the zero runs after each start, so piece length + 1 is the run
  length. map(len, ...) measures them in C.
* The output is a bytearray interleaving run letters with digit
  bytes; runs of 10 or more get a ':' placeholder digit that is then
  spliced out for the real multi-digit count, so the Python-level
  loop only touches those (rare) long runs.
"""

import os

# Byte-translation tables.
MASK = b"\x00" + b"\x01" * 255        # 0 -> 0, nonzero -> 1
# Run length minus 1 (0..8) -> digit '1'..'9'; 9 and above -> ':'
# placeholder, replaced by the real count during the splice step.
DIGIT = bytes([49, 50, 51, 52, 53, 54, 55, 56, 57]) + b":" * 247


def encode(data):
    n = len(data)
    x = int.from_bytes(data)
    diff = (x ^ (x >> 8)).to_bytes(n, "big")
    mask = diff.translate(MASK)
    # 0xFF at each run start, 0x00 elsewhere: the mask read as an
    # integer has a 0x01 byte at each start, and multiplying by 255
    # fills exactly those bytes (adjacent starts cannot carry into
    # each other, since each product byte is at most 0xFF).
    letters = (x & (int.from_bytes(mask) * 255)).to_bytes(n, "big").translate(
        None, b"\x00"
    )

    parts = mask.split(b"\x01")
    del parts[0]  # empty piece before the first run start
    lengths = list(map(len, parts))  # each is run length - 1

    try:
        digits = bytes(lengths).translate(DIGIT)
    except ValueError:
        # Some run is longer than 255: take the low byte of each
        # length from an array, then mark every run whose length
        # needs a higher byte as a long run. Imported lazily because
        # importing array costs milliseconds on runs that never
        # need it.
        from array import array

        raw = array("I", lengths).tobytes()
        digits = bytearray(raw[0::4].translate(DIGIT))
        for higher in (raw[1::4], raw[2::4]):
            marks = higher.translate(MASK)
            pos = marks.find(1)
            while pos >= 0:
                digits[pos] = 58  # ':'
                pos = marks.find(1, pos + 1)

    out = bytearray(2 * len(letters))
    out[0::2] = letters
    out[1::2] = digits

    pos = digits.find(58)
    if pos < 0:
        return bytes(out)

    # Splice the real count in place of each ':' placeholder. The
    # count table is built only here, where long runs exist, and
    # only up to 99: longer counts are rare enough to format singly.
    num = [str(i).encode() for i in range(100)]
    segments = []
    prev = 0
    while pos >= 0:
        offset = 2 * pos + 1
        segments.append(out[prev:offset])
        count = lengths[pos] + 1
        segments.append(num[count] if count < 100 else str(count).encode())
        prev = offset + 1
        pos = digits.find(58, pos + 1)
    segments.append(out[prev:])
    return b"".join(segments)


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(input_dir)[0]
    with open(os.path.join(input_dir, name), "rb") as handle:
        data = handle.read()
    if data.endswith(b"\n"):
        data = data[:-1]
        if data.endswith(b"\r"):
            data = data[:-1]
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(output_dir, out_name), "wb") as handle:
        handle.write(encode(data))
        handle.write(b"\n")


main()
