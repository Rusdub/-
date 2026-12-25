/* Картинка по объёму с прозрачным пластиком: лучи преломляются, красятся по толщине, рассеиваются (трассировка путей).
   steklo поле цвета nx ny nz шаг  азимут наклон расст фокус  W H выход.f32  cx cy cz  материалы.txt путей пол свет lx ly lz lr lI
   выход — две независимые половины путей подряд (по ним видно, где шум); lr — светильник внутри, вытянутый шар
   материалы: номер вид r g b k  (вид 0 — плотный: цвет и блеск; вид 1 — прозрачный: пропускание на 1 мм и муть 1/мм) */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
static signed char *F; static unsigned char *G, *B; static int nx, ny, nz, bx, by, bz; static float s;
#define BS 8
static inline int fv(int a, int b, int c) { return (a < 0 || b < 0 || c < 0 || a >= nx || b >= ny || c >= nz) ? -127 : F[((size_t)c * ny + b) * nx + a]; }
static inline int gv(float x, float y, float z) { int a = (int)(x / s), b = (int)(y / s), c = (int)(z / s); return (a < 0 || b < 0 || c < 0 || a >= nx || b >= ny || c >= nz) ? 0 : G[((size_t)c * ny + b) * nx + a]; }
static inline float tri(float x, float y, float z) { x = x / s - .5f; y = y / s - .5f; z = z / s - .5f; int a = (int)floorf(x), b = (int)floorf(y), c = (int)floorf(z); float u = x - a, v = y - b, w = z - c;
  float c00 = fv(a, b, c) * (1 - u) + fv(a + 1, b, c) * u, c10 = fv(a, b + 1, c) * (1 - u) + fv(a + 1, b + 1, c) * u, c01 = fv(a, b, c + 1) * (1 - u) + fv(a + 1, b, c + 1) * u, c11 = fv(a, b + 1, c + 1) * (1 - u) + fv(a + 1, b + 1, c + 1) * u;
  return ((c00 * (1 - v) + c10 * v) * (1 - w) + (c01 * (1 - v) + c11 * v) * w) * .01f; }
static int march(const float *o, const float *d, float tmax, float *th) {
  float t0 = 0, t1 = tmax, M[3] = {nx * s, ny * s, nz * s};
  for (int k = 0; k < 3; k++) { if (fabsf(d[k]) < 1e-9f) { if (o[k] < 0 || o[k] > M[k]) return 0; continue; } float a = -o[k] / d[k], b = (M[k] - o[k]) / d[k]; if (a > b) { float q = a; a = b; b = q; } if (a > t0) t0 = a; if (b < t1) t1 = b; }
  float t = t0 + 1e-3f, tp = t, bs = BS * s;                      /* поле верно только в шаге от нити: шаг не больше клетки, иначе луч перепрыгнет нить */
  while (t < t1) { float x = o[0] + d[0] * t, y = o[1] + d[1] * t, z = o[2] + d[2] * t; int a = (int)(x / bs), b = (int)(y / bs), c = (int)(z / bs);
    if (a < 0 || b < 0 || c < 0 || a >= bx || b >= by || c >= bz || !B[((size_t)c * by + b) * bx + a]) { float q = 1e9f;
      for (int k = 0; k < 3; k++) if (fabsf(d[k]) > 1e-9f) { float p = k == 0 ? x : k == 1 ? y : z; int i = (int)floorf(p / bs); float e = ((d[k] > 0 ? i + 1 : i) * bs - p) / d[k]; if (e < 1e-4f) e = bs / fabsf(d[k]); if (e < q) q = e; }
      t += q + 1e-3f; tp = t - 2e-3f; continue; }
    float f = tri(x, y, z); if (f > 0) { float lo = tp, hi = t; for (int i = 0; i < 6; i++) { float m = (lo + hi) / 2; if (tri(o[0] + d[0] * m, o[1] + d[1] * m, o[2] + d[2] * m) > 0) hi = m; else lo = m; } *th = hi; return 1; }
    float q = -f * .8f; tp = t; t += q > .95f * s ? .95f * s : q > .3f * s ? q : .3f * s; }
  return 0; }
static inline float rn(unsigned *q) { *q ^= *q << 13; *q ^= *q >> 17; *q ^= *q << 5; return (*q >> 8) * (1.f / 16777216.f); }
static void norm(float *v) { float q = 1 / sqrtf(v[0] * v[0] + v[1] * v[1] + v[2] * v[2] + 1e-20f); v[0] *= q; v[1] *= q; v[2] *= q; }
static inline float dot(const float *a, const float *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
static void basis(const float *N, float *T1, float *T2) { T1[0] = fabsf(N[0]) > .9f ? 0 : 1; T1[1] = fabsf(N[0]) > .9f ? 1 : 0; T1[2] = 0; float dt = dot(T1, N); for (int k = 0; k < 3; k++) T1[k] -= dt * N[k]; norm(T1); T2[0] = N[1] * T1[2] - N[2] * T1[1]; T2[1] = N[2] * T1[0] - N[0] * T1[2]; T2[2] = N[0] * T1[1] - N[1] * T1[0]; }
static void cosdir(const float *N, float *d, unsigned *q) { float T1[3], T2[3], a = 6.2831853f * rn(q), r2 = rn(q), r = sqrtf(r2), c = sqrtf(1 - r2); basis(N, T1, T2); for (int k = 0; k < 3; k++) d[k] = T1[k] * r * cosf(a) + T2[k] * r * sinf(a) + N[k] * c; norm(d); }
static void hg(float *d, float g, unsigned *q) { float x = rn(q), c = fabsf(g) < 1e-3f ? 1 - 2 * x : (1 + g * g - powf((1 - g * g) / (1 - g + 2 * g * x), 2)) / (2 * g), sn = sqrtf(fmaxf(0, 1 - c * c)), a = 6.2831853f * rn(q), T1[3], T2[3], n[3] = {d[0], d[1], d[2]}; basis(n, T1, T2); for (int k = 0; k < 3; k++) d[k] = n[k] * c + T1[k] * sn * cosf(a) + T2[k] * sn * sinf(a); norm(d); }
static float L1[3], L2[3], envk = 1.f; static int vid_[16]; static float P[16][4]; static float lam[5];
static float nebo = .80f, lampa = 7.5f;                          /* NEBO, LAMPA — рассеянный свет и студийный ящик */
static inline float env(const float *d) { float e = nebo + .22f * d[2]; float a = dot(d, L1), b = dot(d, L2); if (a > .93f) e += lampa * fminf(1, (a - .93f) / .02f); if (b > .90f) e += 1.6f * fminf(1, (b - .90f) / .03f); return e * envk; }
static void normal(const float *X, float *N) { float h = s * 1.1f; N[0] = tri(X[0] - h, X[1], X[2]) - tri(X[0] + h, X[1], X[2]); N[1] = tri(X[0], X[1] - h, X[2]) - tri(X[0], X[1] + h, X[2]); N[2] = tri(X[0], X[1], X[2] - h) - tri(X[0], X[1], X[2] + h); norm(N); }
static float fresnel(float c, float e) { float s2 = (1 - c * c) * e * e; if (s2 >= 1) return 1; float ct = sqrtf(1 - s2), a = (e * c - ct) / (e * c + ct), b = (c - e * ct) / (c + e * ct); return .5f * (a * a + b * b); }
int main(int c, char **v) {
  if (getenv("NEBO")) nebo = atof(getenv("NEBO")); if (getenv("LAMPA")) lampa = atof(getenv("LAMPA"));
  nx = atoi(v[3]); ny = atoi(v[4]); nz = atoi(v[5]); s = atof(v[6]); double az = atof(v[7]) * M_PI / 180, el = atof(v[8]) * M_PI / 180, dist = atof(v[9]), foc = atof(v[10]); int W = atoi(v[11]), H = atoi(v[12]); float cx = atof(v[14]), cy = atof(v[15]), cz = atof(v[16]); int spp = atoi(v[18]), flo = atoi(v[19]); envk = atof(v[20]); for (int k = 0; k < 5; k++) lam[k] = c > 21 + k ? atof(v[21 + k]) : 0;
  size_t n = (size_t)nx * ny * nz; F = malloc(n); G = malloc(n); FILE *f = fopen(v[1], "rb"); if (fread(F, 1, n, f) != n) return 1; fclose(f); f = fopen(v[2], "rb"); if (fread(G, 1, n, f) != n) return 1; fclose(f);
  f = fopen(v[17], "r"); int m, tp; float r_, g_, b_, k_; while (fscanf(f, "%d %d %f %f %f %f", &m, &tp, &r_, &g_, &b_, &k_) == 6) if (m < 16) { vid_[m] = tp; P[m][0] = r_; P[m][1] = g_; P[m][2] = b_; P[m][3] = k_; if (tp) for (int k = 0; k < 3; k++) P[m][k] = -logf(P[m][k]); } fclose(f);
  bx = nx / BS + 1; by = ny / BS + 1; bz = nz / BS + 1; B = calloc((size_t)bx * by * bz, 1);
  #pragma omp parallel for
  for (int z = 0; z < nz; z++) for (int y = 0; y < ny; y++) for (int x = 0; x < nx; x++) if (F[((size_t)z * ny + y) * nx + x] > -100) for (int dz = -1; dz <= 1; dz += 2) for (int dy = -1; dy <= 1; dy += 2) for (int dx = -1; dx <= 1; dx += 2) { int a = (x + dx) / BS, b = (y + dy) / BS, c2 = (z + dz) / BS; if (x + dx >= 0 && y + dy >= 0 && z + dz >= 0 && a < bx && b < by && c2 < bz) B[((size_t)c2 * by + b) * bx + a] = 1; }
  float w[3] = {cos(el) * cos(az), cos(el) * sin(az), sin(el)}, r[3] = {-sin(az), cos(az), 0}, u[3] = {-sin(el) * cos(az), -sin(el) * sin(az), cos(el)}, e[3] = {cx + w[0] * dist, cy + w[1] * dist, cz + w[2] * dist};
  for (int k = 0; k < 3; k++) L1[k] = .35f * w[k] - .62f * r[k]; L1[2] += .95f; norm(L1); for (int k = 0; k < 3; k++) L2[k] = -.75f * w[k] + .7f * r[k]; L2[2] += .45f; norm(L2);
  float *im = calloc(6 * (size_t)W * H, 4);
  #pragma omp parallel for schedule(dynamic, 2)
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { unsigned q = (unsigned)(j * 7919 + i * 104729 + 12345) | 1; for (int k = 0; k < 6; k++) rn(&q); double A[6] = {0}; int sq = (int)ceilf(sqrtf(spp));
    for (int a = 0; a < sq * sq; a++) { float px = (i + (a % sq + rn(&q)) / sq - W / 2.f) / foc, py = -(j + (a / sq + rn(&q)) / sq - H / 2.f) / foc, d[3], o[3] = {e[0], e[1], e[2]}, T[3] = {1, 1, 1}, C[3] = {0, 0, 0}; for (int k = 0; k < 3; k++) d[k] = -w[k] + r[k] * px + u[k] * py; norm(d); int in = 0, mt = 0;
      for (int dep = 0; dep < 40; dep++) {
        if (dep > 8) { float p = fmaxf(T[0], fmaxf(T[1], T[2])); if (p > .95f) p = .95f; if (rn(&q) > p) break; for (int k = 0; k < 3; k++) T[k] /= p; }
        float X[3], N[3];
        if (!in) { float t = 1e9f, tf = 1e9f, tl = 1e9f; int hit = march(o, d, 1e6f, &t); if (!hit) t = 1e9f;
          if (flo && d[2] < -1e-5f) tf = -o[2] / d[2]; if (tf < 0) tf = 1e9f;
          if (lam[4] > 0) { float ax[3] = {2.4f * lam[3], .95f * lam[3], 2.f * lam[3]}, oc[3], dd[3]; for (int k = 0; k < 3; k++) { oc[k] = (o[k] - lam[k]) / ax[k]; dd[k] = d[k] / ax[k]; } float a2 = dot(dd, dd), b = dot(oc, dd), c2 = dot(oc, oc) - 1, D = b * b - a2 * c2; if (D > 0) { float q2 = (-b - sqrtf(D)) / a2; if (q2 > 1e-3f) tl = q2; } }
          if (tl < t && tl < tf) { C[0] += T[0] * lam[4]; C[1] += T[1] * lam[4] * .93f; C[2] += T[2] * lam[4] * .80f; break; }
          if (t > 1e8f && tf > 1e8f) { float E = env(d); if (dep == 0) E = (.80f + .08f * (H / 2.f - j) / H) * 1.62f * envk; for (int k = 0; k < 3; k++) C[k] += T[k] * E; break; }
          if (tf < t) { for (int k = 0; k < 3; k++) { X[k] = o[k] + d[k] * tf; N[k] = 0; } N[2] = 1; X[2] = 1e-3f; for (int k = 0; k < 3; k++) { o[k] = X[k]; T[k] *= .80f; } cosdir(N, d, &q); continue; }
          for (int k = 0; k < 3; k++) X[k] = o[k] + d[k] * t; normal(X, N); mt = 0; for (float q2 = .3f; q2 < 2.2f && !mt; q2 += .3f) mt = gv(X[0] - N[0] * q2 * s, X[1] - N[1] * q2 * s, X[2] - N[2] * q2 * s); if (!mt) mt = 1;
          if (vid_[mt]) { N[2] += .5f * (rn(&q) + rn(&q) - 1); norm(N); }
          float ci = -dot(d, N); if (ci < .02f) ci = .02f; float R = fresnel(ci, 1 / 1.5f);
          if (vid_[mt] == 0) { if (rn(&q) < R * P[mt][3]) { float gl = .28f; for (int k = 0; k < 3; k++) d[k] += 2 * ci * N[k] + gl * (rn(&q) - .5f); norm(d); if (dot(d, N) < 0) break; } else { for (int k = 0; k < 3; k++) T[k] *= P[mt][k]; cosdir(N, d, &q); } for (int k = 0; k < 3; k++) o[k] = X[k] + N[k] * s * .7f; continue; }
          if (rn(&q) < R) { for (int k = 0; k < 3; k++) d[k] += 2 * ci * N[k]; norm(d); for (int k = 0; k < 3; k++) o[k] = X[k] + N[k] * s * .7f; continue; }
          float et = 1 / 1.5f, ct = sqrtf(1 - et * et * (1 - ci * ci)); for (int k = 0; k < 3; k++) d[k] = et * d[k] + (et * ci - ct) * N[k]; norm(d); for (int k = 0; k < 3; k++) o[k] = X[k] + d[k] * s * .35f; in = 1; continue; }
        /* внутри прозрачного */
        float ts = P[mt][3] > 0 ? -logf(1 - rn(&q) * .999999f) / P[mt][3] : 1e9f, t = 0; int st = 0; while (1) { t += .4f * s; float x = o[0] + d[0] * t, y = o[1] + d[1] * t, z = o[2] + d[2] * t; if (t > ts) { t = ts; st = 1; break; } float f1 = tri(x, y, z); if (f1 < 0) { st = 2; break; } int g = gv(x, y, z); if (g && g != mt && f1 > .02f) { st = g; st += 10; break; } if (t > 60) { st = 0; break; } }
        for (int k = 0; k < 3; k++) { T[k] *= expf(-P[mt][k] * t); o[k] += d[k] * t; }
        if (st == 0) break; if (st == 1) { hg(d, .6f, &q); continue; }
        if (st > 10) { int g = st - 10; if (vid_[g]) { mt = g; continue; } for (int k = 0; k < 3; k++) { T[k] *= P[g][k]; d[k] = -d[k] + 1.2f * (rn(&q) - .5f); } norm(d); for (int k = 0; k < 3; k++) o[k] += d[k] * s * .5f; continue; }
        normal(o, N); N[2] += .5f * (rn(&q) + rn(&q) - 1); norm(N); float ci = dot(d, N); if (ci < .02f) ci = .02f; float R = fresnel(ci, 1.5f);
        if (rn(&q) < R) { for (int k = 0; k < 3; k++) d[k] -= 2 * ci * N[k]; norm(d); for (int k = 0; k < 3; k++) o[k] -= N[k] * s * .55f; continue; }
        float ct = sqrtf(fmaxf(0, 1 - 2.25f * (1 - ci * ci))); for (int k = 0; k < 3; k++) d[k] = 1.5f * d[k] + (ct - 1.5f * ci) * N[k]; norm(d); for (int k = 0; k < 3; k++) o[k] += N[k] * s * .6f; in = 0; }
      for (int k = 0; k < 3; k++) A[3 * (((a % sq) + (a / sq)) & 1) + k] += C[k] > 6 ? 6 : C[k]; }
    for (int k = 0; k < 3; k++) for (int h = 0; h < 2; h++) im[3 * ((size_t)(h * H + j) * W + i) + k] = A[3 * h + k] / ((sq * sq + 1 - h) / 2); }
  f = fopen(v[13], "wb"); fwrite(im, 4, 6 * (size_t)W * H, f); fclose(f); return 0; }
