import os
from operator import add

# Byte-parallel (SWAR) run-length encoder.
#
# The whole line is loaded as one little-endian integer, so byte i of the
# line is byte i of the integer and a right shift by 8*k moves byte i+k
# down to position i.  XOR with the 8-bit shift marks every position whose
# byte differs from the next one; turning those marks into 0xff bytes gives
# a mask with 0xff exactly at the first byte of each run.
#
# For a run starting at s, a boundary within the next k bytes means the run
# is at most k long.  OR-ing the boundary indicator shifted by 8, 16, ...,
# 64 therefore gives, per position, whether a boundary lies within 1..8
# bytes ahead, and summing those eight 0/1 bytes gives 9-L for a run of
# length L <= 9 (and 0 for a longer run).  Subtracting that sum from the
# repeated byte '9' yields the count digit for short runs and '9' as a
# placeholder for long ones, which are then patched with their true count.
# The final run has no following boundary, so its digit is fixed directly.
#
# Letters and digits are interleaved into a 2n buffer at run-start slots
# (zero elsewhere) and the zeros are deleted in one C-level translate,
# leaving letter/count pairs in order.

NZ = bytes([0] + [255] * 255)


def encode(data):
    n = len(data)
    if n == 0:
        return b""
    x = int.from_bytes(data, "little")
    diff = (x ^ (x >> 8)).to_bytes(n, "little")
    mask = b"\xff" + diff[:-1].translate(NZ)
    mask_int = int.from_bytes(mask, "little")
    ones = int.from_bytes(b"\x01" * n, "little")
    boundary = mask_int & ones
    seen = 0
    total = 0
    for k in range(1, 9):
        seen |= boundary >> (8 * k)
        total += seen
    seen9 = seen | (boundary >> 72)
    digits = bytearray(((57 * ones - total) & mask_int).to_bytes(n, "little"))
    last = mask.rfind(b"\xff")
    final_len = n - last
    counts = []
    long_mask = (mask_int & ~(seen9 * 255)).to_bytes(n, "little")
    start = 0
    while True:
        i = long_mask.find(255, start)
        if i < 0 or (i == last and final_len < 10):
            break
        digits[i] = 255
        j = mask.find(255, i + 1)
        counts.append(str((j if j >= 0 else n) - i).encode())
        start = i + 1
    if final_len < 10:
        digits[last] = 48 + final_len
    out = bytearray(n * 2)
    out[0::2] = (x & mask_int).to_bytes(n, "little")
    out[1::2] = digits
    out = out.translate(None, b"\x00")
    if counts:
        counts.append(b"")
        out = b"".join(map(add, out.split(b"\xff"), counts))
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(in_dir + "/" + name, "rb") as f:
        data = f.read().rstrip(b"\r\n")
    with open(out_dir + "/" + name[:-2] + "out", "wb") as f:
        f.write(encode(data))


main()
