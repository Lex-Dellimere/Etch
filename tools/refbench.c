/* Benchmark harness for the reference C libraries Etch is compared with.
   Not part of Etch (which is pure Mettle): `mbuild bench` downloads
   libspng, stb_image and qoi.h into .mbuild/refbench, builds this file with
   them and the system's libjpeg-turbo, libpng and zlib, and runs it on the
   same files as bench/main.mettle. Prints megapixels per second, best of N. */
#define _POSIX_C_SOURCE 199309L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <png.h>
#include <jpeglib.h>
#include "spng.h"
#define STB_IMAGE_IMPLEMENTATION
#include "stb_image.h"
#define QOI_IMPLEMENTATION
#include "qoi.h"

static double now(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec + t.tv_nsec * 1e-9;
}

static unsigned char *slurp(const char *dir, const char *name, size_t *n) {
  char path[1024];
  snprintf(path, sizeof path, "%s/%s", dir, name);
  FILE *f = fopen(path, "rb");
  if (!f) { fprintf(stderr, "missing %s\n", path); exit(1); }
  fseek(f, 0, SEEK_END);
  *n = (size_t)ftell(f);
  fseek(f, 0, SEEK_SET);
  unsigned char *p = malloc(*n);
  if (fread(p, 1, *n, f) != *n) exit(1);
  fclose(f);
  return p;
}

static void report(const char *what, double px, double t, long size) {
  if (size >= 0) printf("%s\t%.1f MP/s\t%d ms\t%ld KiB\n", what, px / t / 1e6, (int)(t * 1000), size / 1024);
  else printf("%s\t%.1f MP/s\t%d ms\n", what, px / t / 1e6, (int)(t * 1000));
}

/* ---- decoders: each returns pixels decoded ---- */

static double spng_dec(const unsigned char *p, size_t n) {
  spng_ctx *c = spng_ctx_new(0);
  spng_set_png_buffer(c, p, n);
  struct spng_ihdr h;
  spng_get_ihdr(c, &h);
  int fmt = h.color_type == 6 ? SPNG_FMT_RGBA8 : SPNG_FMT_RGB8;
  size_t sz;
  spng_decoded_image_size(c, fmt, &sz);
  unsigned char *o = malloc(sz);
  spng_decode_image(c, o, sz, fmt, 0);
  free(o);
  spng_ctx_free(c);
  return (double)h.width * h.height;
}

static double libpng_dec(const unsigned char *p, size_t n) {
  png_image im;
  memset(&im, 0, sizeof im);
  im.version = PNG_IMAGE_VERSION;
  png_image_begin_read_from_memory(&im, p, n);
  im.format = (im.format & PNG_FORMAT_FLAG_ALPHA) ? PNG_FORMAT_RGBA : PNG_FORMAT_RGB;
  unsigned char *o = malloc(PNG_IMAGE_SIZE(im));
  png_image_finish_read(&im, NULL, o, 0, NULL);
  free(o);
  return (double)im.width * im.height;
}

static double stb_dec(const unsigned char *p, size_t n) {
  int w, h, c;
  unsigned char *o = stbi_load_from_memory(p, (int)n, &w, &h, &c, 0);
  stbi_image_free(o);
  return (double)w * h;
}

static double turbo_dec(const unsigned char *p, size_t n) {
  struct jpeg_decompress_struct d;
  struct jpeg_error_mgr e;
  d.err = jpeg_std_error(&e);
  jpeg_create_decompress(&d);
  jpeg_mem_src(&d, p, (unsigned long)n);
  jpeg_read_header(&d, TRUE);
  jpeg_start_decompress(&d);
  size_t row = (size_t)d.output_width * d.output_components;
  unsigned char *o = malloc(row * d.output_height);
  while (d.output_scanline < d.output_height) {
    JSAMPROW r = o + row * d.output_scanline;
    jpeg_read_scanlines(&d, &r, 1);
  }
  jpeg_finish_decompress(&d);
  double px = (double)d.output_width * d.output_height;
  jpeg_destroy_decompress(&d);
  free(o);
  return px;
}

static double qoi_dec(const unsigned char *p, size_t n) {
  qoi_desc q;
  void *o = qoi_decode(p, (int)n, &q, 0);
  free(o);
  return (double)q.width * q.height;
}

static void bench_dec(const char *what, double (*f)(const unsigned char *, size_t), const char *dir, const char *name, int runs) {
  size_t n;
  unsigned char *p = slurp(dir, name, &n);
  double best = 1e9, px = 0;
  for (int i = 0; i < runs; i++) {
    double t0 = now();
    px = f(p, n);
    double t = now() - t0;
    if (t < best) best = t;
  }
  report(what, px, best, -1);
  free(p);
}

/* ---- encoders, on the decoded RGB8 photo ---- */

static long libpng_enc(const unsigned char *px, int w, int h, int level) {
  png_image im;
  memset(&im, 0, sizeof im);
  im.version = PNG_IMAGE_VERSION;
  im.width = w;
  im.height = h;
  im.format = PNG_FORMAT_RGB;
  (void)level;  /* the simplified API uses zlib's default level, 6 */
  png_alloc_size_t sz = 0;
  png_image_write_to_memory(&im, NULL, &sz, 0, px, 0, NULL);
  void *o = malloc(sz);
  png_image_write_to_memory(&im, o, &sz, 0, px, 0, NULL);
  free(o);
  return (long)sz;
}

static long turbo_enc(const unsigned char *px, int w, int h) {
  struct jpeg_compress_struct c;
  struct jpeg_error_mgr e;
  c.err = jpeg_std_error(&e);
  jpeg_create_compress(&c);
  unsigned char *o = NULL;
  unsigned long sz = 0;
  jpeg_mem_dest(&c, &o, &sz);
  c.image_width = w;
  c.image_height = h;
  c.input_components = 3;
  c.in_color_space = JCS_RGB;
  jpeg_set_defaults(&c);
  jpeg_set_quality(&c, 90, TRUE);
  jpeg_start_compress(&c, TRUE);
  while (c.next_scanline < c.image_height) {
    JSAMPROW r = (JSAMPROW)(px + (size_t)c.next_scanline * w * 3);
    jpeg_write_scanlines(&c, &r, 1);
  }
  jpeg_finish_compress(&c);
  jpeg_destroy_compress(&c);
  free(o);
  return (long)sz;
}

static long qoi_enc(const unsigned char *px, int w, int h) {
  qoi_desc q = { (unsigned)w, (unsigned)h, 3, 0 };
  int len = 0;
  void *o = qoi_encode(px, &q, &len);
  free(o);
  return len;
}

int main(int argc, char **argv) {
  const char *d = argc > 1 ? argv[1] : ".mbuild/bench";
  printf("C references, 1920x1080, best of 5\n");
  bench_dec("png decode rgb8 (libspng)", spng_dec, d, "photo.png", 5);
  bench_dec("png decode rgb8 (libpng)", libpng_dec, d, "photo.png", 5);
  bench_dec("png decode rgb8 (stb_image)", stb_dec, d, "photo.png", 5);
  bench_dec("png decode rgba8 (libspng)", spng_dec, d, "photo_rgba.png", 5);
  bench_dec("jpeg decode 4:2:0 (libjpeg-turbo)", turbo_dec, d, "photo.jpg", 5);
  bench_dec("jpeg decode 4:2:0 (stb_image)", stb_dec, d, "photo.jpg", 5);
  bench_dec("jpeg decode progressive (libjpeg-turbo)", turbo_dec, d, "photo_prog.jpg", 5);
  bench_dec("jpeg decode progressive (stb_image)", stb_dec, d, "photo_prog.jpg", 5);
  bench_dec("qoi decode (qoi.h)", qoi_dec, d, "photo.qoi", 5);
  bench_dec("bmp decode (stb_image)", stb_dec, d, "photo.bmp", 5);
  bench_dec("tga decode (stb_image)", stb_dec, d, "photo.tga", 5);
  bench_dec("gif decode (stb_image)", stb_dec, d, "photo.gif", 5);
  size_t n;
  unsigned char *p = slurp(d, "photo.png", &n);
  int w, h, c;
  unsigned char *px = stbi_load_from_memory(p, (int)n, &w, &h, &c, 3);
  double best = 1e9;
  long sz = 0;
  for (int i = 0; i < 3; i++) { double t0 = now(); sz = libpng_enc(px, w, h, 6); double t = now() - t0; if (t < best) best = t; }
  report("png encode level 6 (libpng)", (double)w * h, best, sz);
  best = 1e9;
  for (int i = 0; i < 3; i++) { double t0 = now(); sz = turbo_enc(px, w, h); double t = now() - t0; if (t < best) best = t; }
  report("jpeg encode q90 (libjpeg-turbo)", (double)w * h, best, sz);
  best = 1e9;
  for (int i = 0; i < 5; i++) { double t0 = now(); sz = qoi_enc(px, w, h); double t = now() - t0; if (t < best) best = t; }
  report("qoi encode (qoi.h)", (double)w * h, best, sz);
  stbi_image_free(px);
  free(p);
  return 0;
}
