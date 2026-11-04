#!/usr/bin/env python3
"""Writes an APNG that uses frame offsets, both blend modes and all three
dispose modes, for the Etch tests. Run: python3 tools/apng.py OUT.png"""
import struct, sys, zlib

def chunk(t, d):
    return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)

def idat(w, h, px):
    raw = b''.join(b'\0' + bytes(px[y * w * 4:(y + 1) * w * 4]) for y in range(h))
    return zlib.compress(raw)

def rect(w, h, rgba):
    return list(rgba) * (w * h)

def checker(w, h, rgba):
    # alternate the color with fully clear pixels, so OVER must keep what is below
    px = []
    for y in range(h):
        for x in range(w):
            px += list(rgba) if (x + y) % 2 == 0 else [9, 9, 9, 0]
    return px

W, H = 24, 16
seq = 0
def fctl(w, h, x, y, dn, dd, dispose, blend):
    global seq
    d = struct.pack('>IIIIIHHBB', seq, w, h, x, y, dn, dd, dispose, blend)
    seq += 1
    return chunk(b'fcTL', d)

out = b'\x89PNG\r\n\x1a\n'
out += chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 6, 0, 0, 0))
frames = [
    (W, H, 0, 0, 1, 10, 0, 0, rect(W, H, (255, 0, 0, 255))),        # red, keep
    (10, 6, 2, 3, 2, 10, 1, 1, checker(10, 6, (0, 0, 255, 255))),   # blue checker over, then clear
    (8, 8, 12, 4, 3, 100, 2, 0, rect(8, 8, (0, 255, 0, 100))),      # half green replace, then restore
    (6, 4, 1, 1, 0, 0, 0, 1, checker(6, 4, (255, 255, 0, 255))),    # yellow checker over, delay 0/0
]
out += chunk(b'acTL', struct.pack('>II', len(frames), 0))
for i, (w, h, x, y, dn, dd, dis, bl, px) in enumerate(frames):
    out += fctl(w, h, x, y, dn, dd, dis, bl)
    z = idat(w, h, px)
    if i == 0:
        out += chunk(b'IDAT', z)
    else:
        out += chunk(b'fdAT', struct.pack('>I', seq) + z)
        seq += 1
out += chunk(b'IEND', b'')
open(sys.argv[1], 'wb').write(out)
