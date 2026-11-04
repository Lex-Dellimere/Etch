#!/usr/bin/env python3
"""Writes expected.txt for a folder of test images.

Each line is: file width height frames hash... One hash per frame: 64-bit
FNV-1a of the pixels as RGBA, 16 bits a channel, little-endian, with fully
clear pixels counted as zeros. Files whose
names start with 'x' are broken on purpose and get the word "bad".

Where the pixels come from:
  JPEG    djpeg (libjpeg-turbo), or ImageMagick for CMYK
  APNG    Pillow, which composes the frames
  GIF     ImageMagick with -coalesce
  others  ImageMagick, first frame

Run: python3 tools/refs.py tests/data/pngsuite
"""
import os, subprocess, sys

def fnv(b):
    # fully clear pixels count as 0, 0, 0, 0 whatever color they hide
    h = 0xcbf29ce484222325
    for i in range(0, len(b), 8):
        px = b[i:i + 8]
        if px[6] == 0 and px[7] == 0:
            px = bytes(8)
        for c in px:
            h ^= c
            h = (h * 0x100000001b3) & 0xffffffffffffffff
    return h

def run(args):
    return subprocess.run(args, capture_output=True, check=True).stdout

def rgba16_from_8(b):
    out = bytearray(len(b) * 2)
    for i, v in enumerate(b):
        out[i * 2] = v
        out[i * 2 + 1] = v
    return bytes(out)

def pnm_to_rgba16(b):
    parts, i = [], 0
    while len(parts) < 4:
        while b[i:i + 1].isspace():
            i += 1
        j = i
        while not b[j:j + 1].isspace():
            j += 1
        parts.append(b[i:j])
        i = j
    i += 1
    w, h = int(parts[1]), int(parts[2])
    c = 1 if parts[0] == b'P5' else 3
    px = b[i:i + w * h * c]
    rgba = bytearray()
    for k in range(w * h):
        s = px[k * c:(k + 1) * c]
        rgba += (s * 3 if c == 1 else s) + b'\xff'
    return w, h, rgba16_from_8(bytes(rgba))

def frames_of(path, name, folder):
    ext = name.rsplit('.', 1)[-1].lower()
    if ext in ('jpg', 'jpeg') and not name.startswith('cmyk') and not name.startswith('x'):
        w, h, raw = pnm_to_rgba16(run(['djpeg', '-pnm', path]))
        return w, h, [raw]
    if folder == 'apng':
        from PIL import Image, ImageSequence
        im = Image.open(path)
        w, h = im.size
        return w, h, [rgba16_from_8(f.convert('RGBA').tobytes()) for f in ImageSequence.Iterator(im)]
    if ext == 'gif':
        size = run(['magick', 'identify', '-format', '%W %H\n', path]).split()
        w, h = int(size[0]), int(size[1])
        raw = rgba16_from_8(run(['magick', path, '-coalesce', '-depth', '8', 'rgba:-']))
        n = w * h * 8
        return w, h, [raw[i:i + n] for i in range(0, len(raw), n)]
    size = run(['magick', 'identify', '-format', '%w %h\n', path + '[0]']).split()
    if ext in ('png', 'hdr'):
        raw = run(['magick', path + '[0]', '-depth', '16', '-endian', 'LSB', 'rgba:-'])
    else:
        # 8-bit formats: take ImageMagick's 8-bit result, so its 16-bit
        # internal math (CMYK, 5-bit channels) does not differ in the last bits
        raw = rgba16_from_8(run(['magick', path + '[0]', '-depth', '8', 'rgba:-']))
    return int(size[0]), int(size[1]), [raw]

def main(d):
    folder = os.path.basename(os.path.normpath(d))
    lines = []
    for name in sorted(os.listdir(d)):
        if name in ('expected.txt', 'LICENSE') or name.endswith('.md'):
            continue
        if name.startswith('x'):
            lines.append(f'{name} bad')
            continue
        try:
            w, h, frames = frames_of(os.path.join(d, name), name, folder)
        except subprocess.CalledProcessError:
            lines.append(f'{name} bad')
            continue
        hashes = ' '.join(f'{fnv(f):016x}' for f in frames)
        lines.append(f'{name} {w} {h} {len(frames)} {hashes}')
    with open(os.path.join(d, 'expected.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')

if __name__ == '__main__':
    for d in sys.argv[1:]:
        main(d)
