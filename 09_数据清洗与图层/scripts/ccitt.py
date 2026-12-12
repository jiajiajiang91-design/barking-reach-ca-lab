"""Pure-Python CCITT Group 4 (ITU-T T.6) decoder.

Needed because the libtiff build in the anaconda interpreter crashes on any Group 4 TIFF and no poppler tools
are installed.  Code tables are the standard T.4 modified-Huffman tables.  Self-checks at import: every table is
prefix-free.  Checks at decode time: every row must end exactly at the image width and the stream must hold the
stated number of rows; any table or logic error breaks these.

decode_g4(data, width, height) -> numpy uint8 array (height, width), 255 = white, 0 = black.
"""
import numpy as np

WHITE_T = ["00110101", "000111", "0111", "1000", "1011", "1100", "1110", "1111", "10011", "10100", "00111", "01000",
           "001000", "000011", "110100", "110101", "101010", "101011", "0100111", "0001100", "0001000", "0010111",
           "0000011", "0000100", "0101000", "0101011", "0010011", "0100100", "0011000", "00000010", "00000011",
           "00011010", "00011011", "00010010", "00010011", "00010100", "00010101", "00010110", "00010111", "00101000",
           "00101001", "00101010", "00101011", "00101100", "00101101", "00000100", "00000101", "00001010", "00001011",
           "01010010", "01010011", "01010100", "01010101", "00100100", "00100101", "01011000", "01011001", "01011010",
           "01011011", "01001010", "01001011", "00110010", "00110011", "00110100"]
WHITE_M = ["11011", "10010", "010111", "0110111", "00110110", "00110111", "01100100", "01100101", "01101000",
           "01100111", "011001100", "011001101", "011010010", "011010011", "011010100", "011010101", "011010110",
           "011010111", "011011000", "011011001", "011011010", "011011011", "010011000", "010011001", "010011010",
           "011000", "010011011"]
BLACK_T = ["0000110111", "010", "11", "10", "011", "0011", "0010", "00011", "000101", "000100", "0000100", "0000101",
           "0000111", "00000100", "00000111", "000011000", "0000010111", "0000011000", "0000001000", "00001100111",
           "00001101000", "00001101100", "00000110111", "00000101000", "00000010111", "00000011000", "000011001010",
           "000011001011", "000011001100", "000011001101", "000001101000", "000001101001", "000001101010",
           "000001101011", "000011010010", "000011010011", "000011010100", "000011010101", "000011010110",
           "000011010111", "000001101100", "000001101101", "000011011010", "000011011011", "000001010100",
           "000001010101", "000001010110", "000001010111", "000001100100", "000001100101", "000001010010",
           "000001010011", "000000100100", "000000110111", "000000111000", "000000100111", "000000101000",
           "000001011000", "000001011001", "000000101011", "000000101100", "000001011010", "000001100110",
           "000001100111"]
BLACK_M = ["0000001111", "000011001000", "000011001001", "000001011011", "000000110011", "000000110100",
           "000000110101", "0000001101100", "0000001101101", "0000001001010", "0000001001011", "0000001001100",
           "0000001001101", "0000001110010", "0000001110011", "0000001110100", "0000001110101", "0000001110110",
           "0000001110111", "0000001010010", "0000001010011", "0000001010100", "0000001010101", "0000001011010",
           "0000001011011", "0000001100100", "0000001100101"]
EXT_M = ["00000001000", "00000001100", "00000001101", "000000010010", "000000010011", "000000010100",
         "000000010101", "000000010110", "000000010111", "000000011100", "000000011101", "000000011110",
         "000000011111"]
MODES = {"1": ("V", 0), "011": ("V", 1), "000011": ("V", 2), "0000011": ("V", 3), "010": ("V", -1),
         "000010": ("V", -2), "0000010": ("V", -3), "0001": ("P", 0), "001": ("H", 0)}


def _table(term, makeup):
    t = {c: i for i, c in enumerate(term)}
    t.update({c: 64 * (i + 1) for i, c in enumerate(makeup)})
    t.update({c: 1792 + 64 * i for i, c in enumerate(EXT_M)})
    assert len(t) == len(term) + len(makeup) + len(EXT_M), "duplicate code"
    codes = sorted(t)
    for a, b in zip(codes, codes[1:]):
        assert not b.startswith(a), ("not prefix-free", a, b)
    return t


WHITE = _table(WHITE_T, WHITE_M)
BLACK = _table(BLACK_T, BLACK_M)
assert len(WHITE_T) == 64 and len(BLACK_T) == 64 and len(WHITE_M) == 27 and len(BLACK_M) == 27


def decode_g4(data, width, height):
    bits = bin(int.from_bytes(b"\x01" + data, "big"))[3:]
    n = len(bits)
    pos = 0
    out = np.full((height, width), 255, np.uint8)
    ref = [width, width]

    def run(table):
        nonlocal pos
        total = 0
        while True:
            for ln in range(2, 14):
                v = table.get(bits[pos:pos + ln])
                if v is not None:
                    break
            else:
                raise ValueError("bad run code at bit %d" % pos)
            pos += ln
            total += v
            if v < 64:
                return total

    for row in range(height):
        cur = []
        a0 = -1
        colour = 0          # 0 white, 1 black
        i = 0
        while a0 < width:
            # b1: first changing element right of a0 whose new colour is opposite to `colour`
            while i > 0 and ref[i - 1] > a0:
                i -= 1
            while ref[i] <= a0 and ref[i] < width:
                i += 1
            if (i & 1) != colour and ref[i] < width:
                i += 1
            if ref[i] <= a0 and ref[i] < width:      # can happen after the parity step
                i += 2
            b1 = ref[i]
            b2 = ref[i + 1] if i + 1 < len(ref) else width
            for ln in range(1, 8):
                m = MODES.get(bits[pos:pos + ln])
                if m is not None:
                    break
            else:
                raise ValueError("bad mode code at bit %d (row %d)" % (pos, row))
            pos += ln
            kind, d = m
            if kind == "P":
                a0 = b2
            elif kind == "H":
                r1 = run(BLACK if colour else WHITE)
                r2 = run(WHITE if colour else BLACK)
                s = max(a0, 0)
                cur.append(s + r1); cur.append(s + r1 + r2)
                a0 = s + r1 + r2
            else:
                a1 = b1 + d
                cur.append(a1)
                a0 = a1
                colour ^= 1
        if a0 != width:
            raise ValueError("row %d ends at %d, not at width %d" % (row, a0, width))
        # paint black runs: cur[0]..cur[1], cur[2]..cur[3], ...
        c = [min(v, width) for v in cur]
        for k in range(0, len(c) - 1, 2):
            out[row, c[k]:c[k + 1]] = 0
        if len(c) & 1 and c[-1] < width:
            out[row, c[-1]:] = 0
        ref = [v for v in cur if v < width] + [width, width, width]
    rest = bits[pos:]
    eofb = rest.startswith("000000000001000000000001")
    return out, dict(rows=height, bits_used=pos, bits_total=n, eofb_found=bool(eofb), trailing_bits=n - pos)
