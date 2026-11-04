#!/bin/sh
# Remakes the test files in tests/data (except the PngSuite) and their
# expected.txt. Needs ImageMagick 7, libjpeg-turbo's cjpeg/djpeg, Pillow and
# ffmpeg. The images are small on purpose.
set -e
cd "$(dirname "$0")/.."
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
D=tests/data
mkdir -p $D/jpeg $D/bmp $D/tga $D/gif $D/qoi $D/hdr $D/apng
magick -seed 7 -size 227x149 plasma:fractal -blur 0x1 $T/src.ppm
magick -seed 3 -size 17x9 plasma: $T/small.ppm
magick -size 1x1 xc:'#3080c0' $T/one.ppm
S=$T/src.ppm
cjpeg -quality 85 $S > $D/jpeg/base420.jpg
cjpeg -quality 85 -sample 1x1 $S > $D/jpeg/base444.jpg
cjpeg -quality 85 -sample 2x1 $S > $D/jpeg/base422.jpg
cjpeg -quality 85 -sample 1x2 $S > $D/jpeg/base440.jpg
cjpeg -quality 85 -sample 4x1 $S > $D/jpeg/base411.jpg
cjpeg -quality 85 -grayscale $S > $D/jpeg/gray.jpg
cjpeg -quality 85 -progressive $S > $D/jpeg/prog420.jpg
cjpeg -quality 85 -progressive -sample 1x1 $S > $D/jpeg/prog444.jpg
cjpeg -quality 85 -progressive -grayscale $S > $D/jpeg/proggray.jpg
cjpeg -quality 85 -restart 1 $S > $D/jpeg/restart.jpg
cjpeg -quality 85 -progressive -restart 2 $S > $D/jpeg/progrestart.jpg
cjpeg -quality 85 -optimize $S > $D/jpeg/optimize.jpg
cjpeg -quality 5 $S > $D/jpeg/q5.jpg
cjpeg -quality 100 -sample 1x1 $S > $D/jpeg/q100.jpg
cjpeg -quality 90 $T/small.ppm > $D/jpeg/small.jpg
cjpeg -quality 90 -progressive $T/small.ppm > $D/jpeg/smallprog.jpg
cjpeg -quality 90 $T/one.ppm > $D/jpeg/one.jpg
cjpeg -quality 85 -rgb $S > $D/jpeg/rgb.jpg
cjpeg -quality 85 -arithmetic $S > $D/jpeg/xarith.jpg
magick $S -colorspace CMYK -quality 85 $D/jpeg/cmyk.jpg
magick $S -resize 61x43! $T/c.ppm
magick $T/c.ppm \( -size 61x43 gradient:white-'rgba(0,0,0,0.3)' \) -alpha off -compose copy_opacity -composite $T/a.png
C=$T/c.ppm
A=$T/a.png
magick $C BMP3:$D/bmp/rgb24.bmp
magick $C -type palette -colors 200 BMP3:$D/bmp/pal8.bmp
magick $C -type palette -colors 14 BMP3:$D/bmp/pal4.bmp
magick $C -monochrome BMP3:$D/bmp/mono1.bmp
magick $C -type palette -colors 100 -compress RLE BMP3:$D/bmp/rle8.bmp
magick $C -define bmp:subtype=RGB565 BMP:$D/bmp/rgb565.bmp
magick $C -define bmp:subtype=RGB555 BMP:$D/bmp/rgb555.bmp
magick $A BMP:$D/bmp/argb32.bmp
magick $C BMP2:$D/bmp/os2.bmp
python3 -c "
from PIL import Image
im = Image.open('$C'); im.save('$D/bmp/pil24.bmp')
im.convert('P', palette=Image.ADAPTIVE, colors=16).save('$D/bmp/pil_p.bmp')
im.save('$D/tga/pil_rle.tga', rle=True)
im.transpose(Image.FLIP_TOP_BOTTOM).save('$D/tga/pil_bl.tga')"
magick $C TGA:$D/tga/rgb24.tga
magick $C -compress RLE TGA:$D/tga/rgb24rle.tga
magick $A TGA:$D/tga/rgba32.tga
magick $A -compress RLE TGA:$D/tga/rgba32rle.tga
magick $C -colorspace gray TGA:$D/tga/gray.tga
magick $C -colorspace gray -compress RLE TGA:$D/tga/grayrle.tga
magick $C -type palette -colors 60 TGA:$D/tga/pal.tga
magick $C $D/qoi/rgb.qoi
magick $A $D/qoi/rgba.qoi
magick $C -colors 64 $D/gif/still.gif
magick $C -colors 64 -interlace GIF $D/gif/interlace.gif
magick $A -colors 32 $D/gif/trans.gif
magick -delay 20 -dispose none -size 40x30 xc:red \( -size 20x10 xc:blue -repage +5+5 \) \( -size 10x10 xc:lime -repage +20+15 \) -loop 0 $D/gif/anim_none.gif
magick -delay 7 -dispose background -size 40x30 xc:none \( -size 20x10 xc:blue -repage +5+5 \) \( -size 10x10 xc:yellow -repage +20+15 \) -loop 3 $D/gif/anim_bg.gif
magick -delay 10 -size 40x30 xc:white -dispose previous \( -size 20x10 xc:blue -repage +5+5 \) \( -size 10x10 xc:red -repage +2+2 \) -loop 0 $D/gif/anim_prev.gif
magick $S -resize 50x40! -colorspace RGB -evaluate multiply 3.7 -depth 32 -define quantum:format=floating-point $D/hdr/scene.hdr
ffmpeg -loglevel error -f lavfi -i testsrc=size=48x32:rate=5 -frames:v 4 -plays 0 -f apng -y $D/apng/testsrc.png
ffmpeg -loglevel error -f lavfi -i "color=c=red@0.5:size=32x24:rate=4,format=rgba" -frames:v 3 -plays 2 -f apng -y $D/apng/alpha.png
python3 tools/apng.py $D/apng/ops.png
for d in pngsuite jpeg bmp tga gif qoi hdr apng; do python3 tools/refs.py $D/$d; done
