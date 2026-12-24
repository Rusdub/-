/* Нити из G-code -> объём (поле int8 0,01 мм внутри +, цвет) для svet.c.
   vid_gcode нити.f32 (x0 y0 x1 y1 zверх h w цвет) число  x0 y0 z0 nx ny nz шаг  поле.bin цвет.bin */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
int main(int c, char **v) {
  long n = atol(v[2]); float X0 = atof(v[3]), Y0 = atof(v[4]), Z0 = atof(v[5]); int nx = atoi(v[6]), ny = atoi(v[7]), nz = atoi(v[8]); float s = atof(v[9]); float *a = malloc(n * 32); FILE *f = fopen(v[1], "rb"); if (fread(a, 32, n, f) != (size_t)n) return 1; fclose(f);
  size_t N = (size_t)nx * ny * nz; signed char *F = malloc(N); unsigned char *C = calloc(N, 1); memset(F, -127, N);
  #pragma omp parallel for schedule(dynamic, 2)
  for (int k = 0; k < nz; k++) { float z = Z0 + (k + .5f) * s;
    for (long i = 0; i < n; i++) { float *p = a + 8 * i, h = p[5], dz = fabsf(z - (p[4] - h / 2)), ez = h / 2 + .05f - dz; if (ez < -s) continue;
      float w = p[6] / 2 + .03f, R = w + 1.1f * s, dx = p[2] - p[0], dy = p[3] - p[1], q = dx * dx + dy * dy; int xa = (int)floorf((fminf(p[0], p[2]) - R - X0) / s), xb = (int)ceilf((fmaxf(p[0], p[2]) + R - X0) / s), ya = (int)floorf((fminf(p[1], p[3]) - R - Y0) / s), yb = (int)ceilf((fmaxf(p[1], p[3]) + R - Y0) / s);
      if (xa < 0) xa = 0; if (ya < 0) ya = 0; if (xb > nx) xb = nx; if (yb > ny) yb = ny;
      for (int j = ya; j < yb; j++) { float y = Y0 + (j + .5f) * s; for (int m = xa; m < xb; m++) { float x = X0 + (m + .5f) * s, t = q > 0 ? ((x - p[0]) * dx + (y - p[1]) * dy) / q : 0; t = t < 0 ? 0 : t > 1 ? 1 : t; float ex = p[0] + t * dx - x, ey = p[1] + t * dy - y, e = w - sqrtf(ex * ex + ey * ey); if (ez < e) e = ez; if (e < -1.2f) continue;
          size_t o = ((size_t)k * ny + j) * nx + m; int b = (int)lrintf(e * 100); if (b > 127) b = 127; if (b > F[o]) { F[o] = b; C[o] = (unsigned char)p[7]; } } } } }
  f = fopen(v[10], "wb"); fwrite(F, 1, N, f); fclose(f); f = fopen(v[11], "wb"); fwrite(C, 1, N, f); fclose(f); return 0; }
