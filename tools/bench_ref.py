#!/usr/bin/env python3
"""Times the same work as bench/main.mettle with Pillow, whose PNG code uses
zlib and whose JPEG code uses libjpeg-turbo. Run after `mbuild bench`."""
import io, sys, time
from PIL import Image

D = sys.argv[1] if len(sys.argv) > 1 else '.mbuild/bench'

def best(f, runs):
    t = None
    for _ in range(runs):
        t0 = time.perf_counter()
        f()
        d = time.perf_counter() - t0
        t = d if t is None or d < t else t
    return t

def report(what, px, t, extra=''):
    print(f'{what}\t{px / t / 1e6:.1f} MP/s\t{int(t * 1000)} ms{extra}')

def decode(name):
    data = open(f'{D}/{name}', 'rb').read()
    def f():
        im = Image.open(io.BytesIO(data))
        im.load()
    return data, f

print('Pillow ' + Image.__version__ + ', same files and runs')
for what, name in [('png decode rgb8', 'photo.png'), ('png decode rgba8', 'photo_rgba.png'),
                   ('jpeg decode 4:2:0', 'photo.jpg'), ('jpeg decode progressive', 'photo_prog.jpg'),
                   ('qoi decode', 'photo.qoi'), ('bmp decode', 'photo.bmp'), ('tga decode', 'photo.tga'),
                   ('gif decode', 'photo.gif')]:
    try:
        data, f = decode(name)
        im = Image.open(io.BytesIO(data))
        report(what, im.size[0] * im.size[1], best(f, 5))
    except Exception as e:
        print(f'{what}\t(Pillow cannot: {e})')
img = Image.open(f'{D}/photo.png').convert('RGB')
px = img.size[0] * img.size[1]
for what, kw, runs in [('png encode level 1', dict(format='PNG', compress_level=1), 3),
                       ('png encode level 6', dict(format='PNG', compress_level=6), 3),
                       ('jpeg encode q90', dict(format='JPEG', quality=90), 3)]:
    out = [0]
    def f():
        b = io.BytesIO()
        img.save(b, **kw)
        out[0] = b.tell()
    report(what, px, best(f, runs), f'\t{out[0] // 1024} KiB')
w, h = img.size
report('resize 1/4 bilinear', px, best(lambda: img.resize((w // 4, h // 4), Image.BILINEAR), 3))
report('resize 1/4 lanczos', px, best(lambda: img.resize((w // 4, h // 4), Image.LANCZOS), 3))
report('convert rgb8 to rgba8', px, best(lambda: img.convert('RGBA'), 5))
