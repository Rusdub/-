/* Картинка по объёму: поле расстояний (int8, 0,01 мм, внутри +) и цвета. Мягкие тени, пол.
   svet поле цвета nx ny nz шаг  азимут наклон расст фокус  W H выход.ppm  cx cy cz  палитра.txt [семплов=2] [пол=1] */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
static signed char *F; static unsigned char *G, *B; static int nx, ny, nz, bx, by, bz; static float s;
#define BS 8
static inline int fv(int a, int b, int c) { return (a < 0 || b < 0 || c < 0 || a >= nx || b >= ny || c >= nz) ? -127 : F[((size_t)c * ny + b) * nx + a]; }
static inline float tri(float x, float y, float z) { x = x / s - .5f; y = y / s - .5f; z = z / s - .5f; int a = (int)floorf(x), b = (int)floorf(y), c = (int)floorf(z); float u = x - a, v = y - b, w = z - c;
  float c00 = fv(a, b, c) * (1 - u) + fv(a + 1, b, c) * u, c10 = fv(a, b + 1, c) * (1 - u) + fv(a + 1, b + 1, c) * u, c01 = fv(a, b, c + 1) * (1 - u) + fv(a + 1, b, c + 1) * u, c11 = fv(a, b + 1, c + 1) * (1 - u) + fv(a + 1, b + 1, c + 1) * u;
  return ((c00 * (1 - v) + c10 * v) * (1 - w) + (c01 * (1 - v) + c11 * v) * w) * .01f; }
static int march(const float *o, const float *d, float tmax, float *th) {
  float t0 = 0, t1 = tmax, M[3] = {nx * s, ny * s, nz * s}; for (int k = 0; k < 3; k++) { if (fabsf(d[k]) < 1e-9f) { if (o[k] < 0 || o[k] > M[k]) return 0; continue; } float a = -o[k] / d[k], b = (M[k] - o[k]) / d[k]; if (a > b) { float q = a; a = b; b = q; } if (a > t0) t0 = a; if (b < t1) t1 = b; }
  float t = t0 + 1e-3f, bs = BS * s; while (t < t1) { float x = o[0] + d[0] * t, y = o[1] + d[1] * t, z = o[2] + d[2] * t; int a = (int)(x / bs), b = (int)(y / bs), c = (int)(z / bs);
    if (a < 0 || b < 0 || c < 0 || a >= bx || b >= by || c >= bz || !B[((size_t)c * by + b) * bx + a]) { float q = 1e9f; for (int k = 0; k < 3; k++) if (fabsf(d[k]) > 1e-9f) { float p = k == 0 ? x : k == 1 ? y : z; int i = (int)(p / bs); float e = ((d[k] > 0 ? i + 1 : i) * bs - p) / d[k]; if (e < 1e-4f) e = bs / fabsf(d[k]); if (e < q) q = e; } t += q + 1e-3f; continue; }
    float f = tri(x, y, z); if (f > 0) { float lo = t - .5f * s, hi = t; for (int i = 0; i < 6; i++) { float m = (lo + hi) / 2; if (tri(o[0] + d[0] * m, o[1] + d[1] * m, o[2] + d[2] * m) > 0) hi = m; else lo = m; } *th = hi; return 1; }
    float q = -f * .55f; t += q > .45f * s ? q : .45f * s; }
  return 0; }
static inline float rn(unsigned *q) { *q ^= *q << 13; *q ^= *q >> 17; *q ^= *q << 5; return (*q >> 8) * (1.f / 16777216.f); }
static void norm(float *v) { float q = 1 / sqrtf(v[0] * v[0] + v[1] * v[1] + v[2] * v[2] + 1e-20f); v[0] *= q; v[1] *= q; v[2] *= q; }
int main(int c, char **v) {
  nx = atoi(v[3]); ny = atoi(v[4]); nz = atoi(v[5]); s = atof(v[6]); double az = atof(v[7]) * M_PI / 180, el = atof(v[8]) * M_PI / 180, dist = atof(v[9]), foc = atof(v[10]); int W = atoi(v[11]), H = atoi(v[12]); float cx = atof(v[14]), cy = atof(v[15]), cz = atof(v[16]); int spp = c > 18 ? atoi(v[18]) : 2, flo = c > 19 ? atoi(v[19]) : 1;
  size_t n = (size_t)nx * ny * nz; F = malloc(n); G = malloc(n); FILE *f = fopen(v[1], "rb"); if (fread(F, 1, n, f) != n) return 1; fclose(f); f = fopen(v[2], "rb"); if (fread(G, 1, n, f) != n) return 1; fclose(f);
  float P[16][3], sp[16]; memset(P, 0, sizeof P); f = fopen(v[17], "r"); int m; float r_, g_, b_, k_; while (fscanf(f, "%d %f %f %f %f", &m, &r_, &g_, &b_, &k_) == 5) if (m < 16) { P[m][0] = r_; P[m][1] = g_; P[m][2] = b_; sp[m] = k_; } fclose(f);
  bx = nx / BS + 1; by = ny / BS + 1; bz = nz / BS + 1; B = calloc((size_t)bx * by * bz, 1);
  #pragma omp parallel for
  for (int z = 0; z < nz; z++) for (int y = 0; y < ny; y++) for (int x = 0; x < nx; x++) if (F[((size_t)z * ny + y) * nx + x] > -100) { for (int dz = -1; dz <= 1; dz += 2) for (int dy = -1; dy <= 1; dy += 2) for (int dx = -1; dx <= 1; dx += 2) { int a = (x + dx) / BS, b = (y + dy) / BS, q = (z + dz) / BS; if (a >= 0 && b >= 0 && q >= 0 && a < bx && b < by && q < bz) B[((size_t)q * by + b) * bx + a] = 1; } }
  float w[3] = {cos(el) * cos(az), cos(el) * sin(az), sin(el)}, r[3] = {-sin(az), cos(az), 0}, u[3] = {-sin(el) * cos(az), -sin(el) * sin(az), cos(el)}, e[3] = {cx + w[0] * dist, cy + w[1] * dist, cz + w[2] * dist};
  float L[3]; for (int k = 0; k < 3; k++) L[k] = .35f * w[k] - .62f * r[k] + .0f * u[k]; L[2] += el < 0 ? -.95f : .95f; norm(L); float R2[3]; for (int k = 0; k < 3; k++) R2[k] = -.55f * w[k] + .8f * r[k]; R2[2] += .45f; norm(R2); unsigned char *im = malloc(3 * W * H); int sq = spp * spp;
  #pragma omp parallel for schedule(dynamic, 4)
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { unsigned q = (unsigned)(j * 7919 + i * 104729 + 12345) | 1; for (int k = 0; k < 6; k++) rn(&q); float A[3] = {0, 0, 0};
    for (int a = 0; a < sq; a++) { float px = (i + (a % spp + rn(&q)) / spp - W / 2.f) / foc, py = -(j + (a / spp + rn(&q)) / spp - H / 2.f) / foc, D[3]; for (int k = 0; k < 3; k++) D[k] = -w[k] + r[k] * px + u[k] * py; norm(D);
      float t, C[3], bg = .86f - .10f * j / H; int hit = march(e, D, 1e6f, &t); float N[3] = {0, 0, 1}, X[3], alb[3] = {bg, bg * 1.005f, bg * 1.02f}, ks = 0; int fl = 0;
      if (hit) { for (int k = 0; k < 3; k++) X[k] = e[k] + D[k] * t; float h = s * 1.1f; N[0] = tri(X[0] - h, X[1], X[2]) - tri(X[0] + h, X[1], X[2]); N[1] = tri(X[0], X[1] - h, X[2]) - tri(X[0], X[1] + h, X[2]); N[2] = tri(X[0], X[1], X[2] - h) - tri(X[0], X[1], X[2] + h); norm(N);
        int m = 0; for (float q2 = .35f; q2 < 2.2f && !m; q2 += .3f) { int x_ = (int)((X[0] - N[0] * q2 * s) / s), y_ = (int)((X[1] - N[1] * q2 * s) / s), z_ = (int)((X[2] - N[2] * q2 * s) / s); if (x_ >= 0 && y_ >= 0 && z_ >= 0 && x_ < nx && y_ < ny && z_ < nz) m = G[((size_t)z_ * ny + y_) * nx + x_]; } for (int k = 0; k < 3; k++) alb[k] = P[m & 15][k]; ks = sp[m & 15]; }
      else if (flo && D[2] < -1e-4f) { t = -e[2] / D[2]; for (int k = 0; k < 3; k++) X[k] = e[k] + D[k] * t; fl = 1; }
      else { for (int k = 0; k < 3; k++) A[k] += alb[k]; continue; }
      float o[3]; for (int k = 0; k < 3; k++) o[k] = X[k] + N[k] * s * .9f; float amb = 0, key = 0, tt; int na = 4, nk = 2;
      for (int z = 0; z < na; z++) { float a1 = 6.2831853f * rn(&q), a2 = rn(&q), sr = sqrtf(a2), T1[3] = {fabsf(N[0]) > .9f ? 0.f : 1.f, fabsf(N[0]) > .9f ? 1.f : 0.f, 0}, T2[3]; float dt = T1[0] * N[0] + T1[1] * N[1]; for (int k = 0; k < 3; k++) T1[k] -= dt * N[k]; norm(T1); T2[0] = N[1] * T1[2] - N[2] * T1[1]; T2[1] = N[2] * T1[0] - N[0] * T1[2]; T2[2] = N[0] * T1[1] - N[1] * T1[0];
        float d[3]; for (int k = 0; k < 3; k++) d[k] = T1[k] * sr * cosf(a1) + T2[k] * sr * sinf(a1) + N[k] * sqrtf(1 - a2); if (!march(o, d, 90.f, &tt)) amb += el < 0 ? .85f : d[2] > 0 ? .78f + .34f * d[2] : (flo ? .34f : .6f); }
      float nl = N[0] * L[0] + N[1] * L[1] + N[2] * L[2]; if (nl > 0) for (int z = 0; z < nk; z++) { float d[3]; for (int k = 0; k < 3; k++) d[k] = L[k] + .22f * (rn(&q) - .5f); norm(d); if (!march(o, d, 400.f, &tt)) key += nl; }
      amb /= na; key /= nk; float n2 = N[0] * R2[0] + N[1] * R2[1] + N[2] * R2[2]; if (n2 < 0) n2 = 0; float hv[3], hl = 0; for (int k = 0; k < 3; k++) hv[k] = L[k] - D[k]; norm(hv); hl = hv[0] * N[0] + hv[1] * N[1] + hv[2] * N[2]; float spc = hl > 0 && key > 0 ? powf(hl, 34) * ks * key : 0; float fr = 1 + (D[0] * N[0] + D[1] * N[1] + D[2] * N[2]); fr = fr < 0 ? 0 : fr * fr * fr;
      for (int k = 0; k < 3; k++) { if (fl) C[k] = alb[k] * (.36f * amb / .95f + .64f * key / (L[2] > 0 ? L[2] : 1)); else C[k] = alb[k] * (.62f * amb + .62f * key + .10f * n2 * amb) + spc + fr * ks * .35f * amb; A[k] += C[k]; } }
    for (int k = 0; k < 3; k++) { float x = A[k] / sq; x = x < 0 ? 0 : x; x = x > .8f ? .8f + .2f * (1 - expf(-(x - .8f) / .2f)) : x; im[3 * (j * W + i) + k] = (unsigned char)(255 * powf(x > 1 ? 1 : x, 1 / 1.6f) + .5f); } }
  f = fopen(v[13], "wb"); fprintf(f, "P6\n%d %d\n255\n", W, H); fwrite(im, 1, 3 * W * H, f); fclose(f); return 0; }
