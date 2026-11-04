# Etch

Images for [Mettle](https://github.com/The-Mettle-Project/Mettle), written
in pure Mettle: no C and no shared libraries.

| Format | Decode | Encode |
|---|---|---|
| PNG | every color type and bit depth, palettes, transparency, interlacing | gray, gray+alpha, RGB, RGBA at 8 or 16 bits |
| APNG | every frame, composed (offsets, blending, disposal) | |
| JPEG | baseline and progressive, gray, YCbCr, RGB, CMYK, any subsampling | baseline, 4:2:0 or 4:4:4, gray |
| QOI | RGB, RGBA | RGB, RGBA |
| BMP | 1 to 32 bits, palettes, bit fields, RLE4, RLE8 | 24-bit, 32-bit with alpha |
| TGA | color-mapped, true-color, gray, raw or RLE | gray, RGB, RGBA, raw or RLE |
| GIF | every frame, transparency, interlacing, disposal | |
| Radiance HDR | flat and run-length | run-length |
| PGM, PPM, PAM | 8 and 16-bit | 8 and 16-bit |

- **Pixel tools:** one image type (gray, gray+alpha, RGB, RGBA; 8-bit,
  16-bit or float), conversion between any formats, flip, rotate, crop
  (with or without a copy), blit, fill, resize (nearest, box, bilinear,
  Catmull-Rom, Mitchell, Lanczos), premultiplied alpha, sRGB and linear
  light.
- **Ready for the GPU:** the OpenGL formats and unpack settings for any
  image, for [Glint](https://github.com/Lex-Dellimere/Glint).
- **Safe:** size limits are checked before anything is allocated, every
  decoder is fuzzed under Mettle's `--safe` bounds checks, and broken files
  give an error code, never a crash.
- **Correct:** all of the PngSuite, and JPEGs that decode bit for bit the
  same as libjpeg-turbo's `djpeg`.

```mettle
import "std/io";
import "etch/etch";

fn main() -> int32 {
  var img: EtchImage;
  var rc: int32 = etch_load("photo.jpg", &img, (EtchOpts*)0);
  if (rc != ETCH_OK) { println("load: {etch_error_text(rc)}"); return 1; }

  var small: EtchImage;
  etch_resize(&img, img.width / 4, img.height / 4, ETCH_FILTER_LANCZOS, &small);
  rc = etch_save("thumb.png", &small);      // format from the extension

  etch_image_free(&small);
  etch_image_free(&img);
  return 0;
}
```

## Install

Etch uses [Press](https://github.com/Lex-Dellimere/Press) for PNG's
DEFLATE. Until both are on the registry, clone them side by side:

```bash
git clone https://github.com/Lex-Dellimere/Press press
```

```bash
git clone https://github.com/Lex-Dellimere/Etch etch
```

and add Etch to your project's `mbuild.mettle`:

```mettle
fn deps() {
  mb_dep_path("etch", "../etch");
}
```

Then `import "etch/etch";`. `mbuild new app --from etch` starts a project
that loads, resizes and saves an image.

## Examples

- [examples/convert](examples/convert): `mbuild run convert -- in.jpg out.png`
  converts between any formats.
- [examples/info](examples/info): `mbuild run info -- a.png b.gif` prints
  what Etch sees in files, frame by frame.

## Documentation

- [docs/api.md](docs/api.md): every function, the image type, options and
  limits, animations, buffers
- [docs/formats.md](docs/formats.md): what each decoder reads and each
  encoder writes
- [docs/textures.md](docs/textures.md): images as OpenGL textures
- [docs/references.md](docs/references.md): the standards, the libraries
  whose methods Etch uses, and how it is tested

## Tests

```bash
mbuild test
```

```bash
mbuild test -r
```

```bash
mbuild fuzz 300
```

`mbuild test` runs the PngSuite, about 60 files made by libjpeg-turbo,
ImageMagick, Pillow and ffmpeg (checked pixel for pixel, frame by frame),
round trips through every encoder, and a short fuzz run. `mbuild fuzz N`
runs N rounds of mutations per test file under `--safe`, where every memory
access is bounds checked. `tools/make_testdata.sh` remakes the test files.

## Speed

BENCH

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
