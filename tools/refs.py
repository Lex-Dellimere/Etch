#!/usr/bin/env python3
"""Writes expected.txt for a folder of test images.

Each line is: file width height hash. The hash is 64-bit FNV-1a of the
decoded pixels as RGBA, 16 bits a channel, little-endian, from ImageMagick.
Files ImageMagick cannot read (or that start with 'x', the PngSuite's broken
files) get the word "bad". Run: python3 tools/refs.py tests/data/pngsuite
"""
import os, subprocess, sys

def fnv(b):
    h = 0xcbf29ce484222325
    for c in b:
        h ^= c
        h = (h * 0x100000001b3) & 0xffffffffffffffff
    return h

def main(d):
    lines = []
    for name in sorted(os.listdir(d)):
        ext = name.rsplit('.', 1)[-1].lower()
        if ext in ('txt', 'md') or name == 'LICENSE':
            continue
        path = os.path.join(d, name)
        if name.startswith('x'):
            lines.append(f'{name} bad')
            continue
        try:
            size = subprocess.run(['magick', 'identify', '-format', '%w %h\n', path + '[0]'],
                                  capture_output=True, check=True, text=True).stdout.split()
            raw = subprocess.run(['magick', path + '[0]', '-depth', '16', '-endian', 'LSB', 'rgba:-'],
                                 capture_output=True, check=True).stdout
        except subprocess.CalledProcessError:
            lines.append(f'{name} bad')
            continue
        lines.append(f'{name} {size[0]} {size[1]} {fnv(raw):016x}')
    with open(os.path.join(d, 'expected.txt'), 'w') as f:
        f.write('\n'.join(lines) + '\n')

if __name__ == '__main__':
    main(sys.argv[1])
