#!/usr/bin/env python3
"""A small QR code maker, so the skill needs no library: byte mode, error correction level M, versions 1-6
(up to 106 bytes, plenty for a short link). Follows ISO/IEC 18004, in the steps of Project Nayuki's reference encoder.
Usage: qr.py text out.png"""
import re, struct, sys, zlib

DATA = {1: (16, 1), 2: (28, 1), 3: (44, 1), 4: (64, 2), 5: (86, 2), 6: (108, 4)}  # data codewords, blocks (level M)
EC = {1: 10, 2: 16, 3: 26, 4: 18, 5: 24, 6: 16}  # error-correction codewords per block
MASKS = [lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0, lambda x, y: x % 3 == 0, lambda x, y: (x + y) % 3 == 0,
         lambda x, y: (x // 3 + y // 2) % 2 == 0, lambda x, y: x * y % 2 + x * y % 3 == 0,
         lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0, lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0]


def qr(text):
    """The QR code for text: rows of booleans, True for dark, without the quiet zone."""
    data = text.encode()
    v = next((v for v in DATA if len(data) + 2 <= DATA[v][0]), None)
    if not v: raise ValueError(f'{len(data)} bytes is too long for this QR code maker (106 at most)')
    size = 17 + 4 * v
    grid, fixed = [[False] * size for _ in range(size)], [[False] * size for _ in range(size)]
    patterns(grid, fixed, v)
    place(grid, fixed, codewords(data, v))
    return min((masked(grid, fixed, m) for m in range(8)), key=penalty)


def png(g, scale=12, border=4):
    """A black-on-white PNG of the code, with the quiet zone readers need."""
    n, side = len(g), (len(g) + 2 * border) * scale
    rows = b''.join(b'\0' + bytes(0 if 0 <= y // scale - border < n and 0 <= x // scale - border < n and g[y // scale - border][x // scale - border]
                                  else 255 for x in range(side)) for y in range(side))
    chunk = lambda kind, body: struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', side, side, 8, 0, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b'')


# ---------- the steps ----------

def codewords(data, v):
    total, blocks = DATA[v]
    bits = '0100' + format(len(data), '08b') + ''.join(format(b, '08b') for b in data)
    bits += '0' * min(4, total * 8 - len(bits))
    bits += '0' * (-len(bits) % 8)
    out = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    out += [(0xEC, 0x11)[i % 2] for i in range(total - len(out))]
    n, div = total // blocks, divisor(EC[v])
    groups = [out[i * n:(i + 1) * n] for i in range(blocks)]
    ecs = [remainder(g, div) for g in groups]
    return [g[i] for i in range(n) for g in groups] + [e[i] for i in range(EC[v]) for e in ecs]


def patterns(grid, fixed, v):
    size = len(grid)
    def put(x, y, dark): grid[y][x] = dark; fixed[y][x] = True
    for i in range(size): put(6, i, i % 2 == 0); put(i, 6, i % 2 == 0)  # timing
    for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):  # finders, with their light separators
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                if 0 <= cx + dx < size and 0 <= cy + dy < size: put(cx + dx, cy + dy, max(abs(dx), abs(dy)) not in (2, 4))
    if v > 1:  # versions 2-6 have one alignment pattern
        c = 4 * v + 10
        for dy in range(-2, 3):
            for dx in range(-2, 3): put(c + dx, c + dy, max(abs(dx), abs(dy)) != 1)
    format_bits(put, size, 0)  # reserves the format areas; each mask redraws them


def format_bits(put, size, mask):
    data = mask  # level M is 00
    rem = data
    for _ in range(10): rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    bits = (data << 10 | rem) ^ 0x5412
    bit = lambda i: (bits >> i) & 1 == 1
    for i in range(6): put(8, i, bit(i))
    put(8, 7, bit(6)); put(8, 8, bit(7)); put(7, 8, bit(8))
    for i in range(9, 15): put(14 - i, 8, bit(i))
    for i in range(8): put(size - 1 - i, 8, bit(i))
    for i in range(8, 15): put(8, size - 15 + i, bit(i))
    put(8, size - 8, True)  # the dark module


def place(grid, fixed, cw):
    size, bits, i, right = len(grid), ''.join(format(b, '08b') for b in cw), 0, len(grid) - 1
    while right >= 1:  # two columns at a time, zigzagging up and down from the bottom right
        if right == 6: right = 5
        for vert in range(size):
            for j in range(2):
                x = right - j
                y = size - 1 - vert if ((right + 1) & 2) == 0 else vert
                if not fixed[y][x] and i < len(bits): grid[y][x] = bits[i] == '1'; i += 1
        right -= 2


def masked(grid, fixed, m):
    g = [[grid[y][x] != (not fixed[y][x] and MASKS[m](x, y)) for x in range(len(grid))] for y in range(len(grid))]
    format_bits(lambda x, y, dark: g[y].__setitem__(x, dark), len(g), m)
    return g


def penalty(g):
    n = len(g)
    rows = [''.join('1' if c else '0' for c in r) for r in g]
    p = 0
    for line in rows + [''.join(r[x] for r in rows) for x in range(n)]:
        p += sum(len(run) - 2 for run in re.findall(r'0{5,}|1{5,}', line))
        p += 40 * (len(re.findall('(?=10111010000)', line)) + len(re.findall('(?=00001011101)', line)))
    p += 3 * sum(g[y][x] == g[y][x + 1] == g[y + 1][x] == g[y + 1][x + 1] for y in range(n - 1) for x in range(n - 1))
    return p + 10 * (abs(sum(map(sum, g)) * 20 - n * n * 10) // (n * n))


def mul(x, y):  # in GF(2^8), modulo x^8 + x^4 + x^3 + x^2 + 1
    z = 0
    for i in range(7, -1, -1):
        z = (z << 1) ^ ((z >> 7) * 0x11D)
        z ^= ((y >> i) & 1) * x
    return z


def divisor(degree):
    r, root = [0] * (degree - 1) + [1], 1
    for _ in range(degree):
        for j in range(degree):
            r[j] = mul(r[j], root)
            if j + 1 < degree: r[j] ^= r[j + 1]
        root = mul(root, 2)
    return r


def remainder(data, div):
    r = [0] * len(div)
    for b in data:
        f = b ^ r.pop(0); r.append(0)
        for i, c in enumerate(div): r[i] ^= mul(c, f)
    return r


if __name__ == '__main__':
    open(sys.argv[2], 'wb').write(png(qr(sys.argv[1])))
