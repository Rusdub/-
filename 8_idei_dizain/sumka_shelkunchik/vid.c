/* Картинка по объёмной сетке: ./vid сетка.bin nx ny nz шаг  азимут наклон  расст фокус  W H  выход.ppm [r g b × цветов] */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
static unsigned char *g; static int nx, ny, nz; static float *d;
static inline int at(int a, int b, int c) { return (a < 0 || b < 0 || c < 0 || a >= nx || b >= ny || c >= nz) ? 0 : g[((size_t)c * ny + b) * nx + a]; }
int main(int c, char **v) {
  nx = atoi(v[2]); ny = atoi(v[3]); nz = atoi(v[4]); double s = atof(v[5]), az = atof(v[6]) * M_PI / 180, el = atof(v[7]) * M_PI / 180, dist = atof(v[8]), foc = atof(v[9]); int W = atoi(v[10]), H = atoi(v[11]);
  size_t n = (size_t)nx * ny * nz; g = malloc(n); FILE *f = fopen(v[1], "rb"); if (fread(g, 1, n, f) != n) return 1; fclose(f);
  double C[5][3] = {{.1, .1, .11}, {.80, .05, .05}, {.95, .95, .93}, {.86, .62, .16}, {.35, .35, .38}}; 
  double X = nx * s, Y = ny * s, Z = nz * s, cx = X / 2, cy = Y / 2, cz = Z / 2; if (c > 15) { cx = atof(v[13]); cy = atof(v[14]); cz = atof(v[15]); }
  double w[3] = {cos(el) * cos(az), cos(el) * sin(az), sin(el)}, r[3] = {-sin(az), cos(az), 0}, u[3] = {-sin(el) * cos(az), -sin(el) * sin(az), cos(el)};
  if (c > 16) { double ro = atof(v[16]) * M_PI / 180, a = cos(ro), b = sin(ro); for (int i = 0; i < 3; i++) { double R = r[i] * a + u[i] * b, Q = -r[i] * b + u[i] * a; r[i] = R; u[i] = Q; } }
  double e[3] = {cx + w[0] * dist, cy + w[1] * dist, cz + w[2] * dist}; unsigned char *im = malloc(3 * W * H);
  double L1[3], L2[3]; for (int i = 0; i < 3; i++) { L1[i] = .55 * w[i] - .45 * r[i] + .70 * u[i]; L2[i] = .7 * w[i] + .7 * r[i] + .1 * u[i]; } double a1 = sqrt(L1[0] * L1[0] + L1[1] * L1[1] + L1[2] * L1[2]), a2 = sqrt(L2[0] * L2[0] + L2[1] * L2[1] + L2[2] * L2[2]); for (int i = 0; i < 3; i++) { L1[i] /= a1; L2[i] /= a2; }
  #pragma omp parallel for schedule(dynamic, 8)
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { double px = (i - W / 2.) / foc, py = -(j - H / 2.) / foc, D[3]; for (int k = 0; k < 3; k++) D[k] = -w[k] + r[k] * px + u[k] * py; double q = sqrt(D[0] * D[0] + D[1] * D[1] + D[2] * D[2]); for (int k = 0; k < 3; k++) D[k] /= q;
      double t0 = 0, t1 = 1e9, B[3] = {X, Y, Z}; for (int k = 0; k < 3; k++) { if (fabs(D[k]) < 1e-9) { if (e[k] < 0 || e[k] > B[k]) t1 = -1; continue; } double a = -e[k] / D[k], b = (B[k] - e[k]) / D[k]; if (a > b) { double t = a; a = b; b = t; } if (a > t0) t0 = a; if (b < t1) t1 = b; }
      unsigned char *P = im + 3 * (j * W + i); double bg = 236 - 26. * j / H; P[0] = bg * .97; P[1] = bg * .98; P[2] = bg; if (t0 >= t1) continue;
      double st = s * .5; for (double t = t0; t < t1; t += st) { double p[3] = {e[0] + D[0] * t, e[1] + D[1] * t, e[2] + D[2] * t}; int a = (int)(p[0] / s), b = (int)(p[1] / s), z = (int)(p[2] / s), m = at(a, b, z); if (!m) continue;
          double N[3] = {0, 0, 0}; int K = 4; for (int zz = -K; zz <= K; zz++) for (int yy = -K; yy <= K; yy++) for (int xx = -K; xx <= K; xx++) { int R2 = xx * xx + yy * yy + zz * zz; if (R2 > K * K || !R2) continue; if (at(a + xx, b + yy, z + zz)) { double wg = 1. / R2; N[0] -= xx * wg; N[1] -= yy * wg; N[2] -= zz * wg; } }
          double nn = sqrt(N[0] * N[0] + N[1] * N[1] + N[2] * N[2]); if (nn < 1e-9) { N[0] = w[0]; N[1] = w[1]; N[2] = w[2]; nn = 1; } for (int k = 0; k < 3; k++) N[k] /= nn;
          double d1 = N[0] * L1[0] + N[1] * L1[1] + N[2] * L1[2], d2 = N[0] * L2[0] + N[1] * L2[1] + N[2] * L2[2]; if (d1 < 0) d1 = 0; if (d2 < 0) d2 = 0;
          /* тень и затенение */ int sh = 0; if (d1 > 0) for (int k = 4; k < 60; k++) { if (at((int)((p[0] + L1[0] * k * s * 1.5 + N[0] * s) / s), (int)((p[1] + L1[1] * k * s * 1.5 + N[1] * s) / s), (int)((p[2] + L1[2] * k * s * 1.5 + N[2] * s) / s))) { sh = 1; break; } } if (sh) d1 *= .35;
          double hv[3], hl = 0; for (int k = 0; k < 3; k++) { hv[k] = L1[k] - D[k]; hl += hv[k] * hv[k]; } hl = sqrt(hl); double sp = (N[0] * hv[0] + N[1] * hv[1] + N[2] * hv[2]) / hl; sp = sp > 0 && !sh ? pow(sp, 40) * .35 : 0;
          double *cc = C[(m - 1) % 5]; for (int k = 0; k < 3; k++) { double q2 = cc[k] * (.30 + .62 * d1 + .22 * d2) + sp; q2 = q2 > 1 ? 1 : q2; P[k] = (unsigned char)(255 * pow(q2, .8)); } break; } }
  f = fopen(v[12], "wb"); fprintf(f, "P6\n%d %d\n255\n", W, H); fwrite(im, 1, 3 * W * H, f); fclose(f); return 0; }
