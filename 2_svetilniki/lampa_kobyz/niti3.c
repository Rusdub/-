/* Картинка прямо по нитям из G-code: каждая нить — сплюснутый цилиндр, лучи по дереву коробок (BVH), мягкий свет, просвет пластика, огоньки внутри.
   niti нити.f32 n  огни.f32 nl  глаз(3) цель(3) фокус W H путей выход.f32  цвет(3) просвет  небо ключ  фон(3) стол(3) яркость_огней */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef struct { float A[3], u[2], L, a, b; int m, f; } Seg;                 /* начало, направление, длина, полуширина, полувысота */
typedef struct { float lo[3], hi[3]; int l, n; } Node;
static Seg *S; static Node *N; static int *I, nn = 1; static float (*Cn)[3], (*Lo)[3], (*Hi)[3]; static float *Li; static int nl;
static float *Mt; static float pt[3], kt, sky, key, bg[3], tb[3], gl, K[3];
static void build(int k, int s, int n) {
  Node *q = N + k; for (int j = 0; j < 3; j++) { q->lo[j] = 1e9; q->hi[j] = -1e9; } float cl[3] = {1e9, 1e9, 1e9}, ch[3] = {-1e9, -1e9, -1e9};
  for (int i = s; i < s + n; i++) for (int j = 0; j < 3; j++) { int p = I[i]; if (Lo[p][j] < q->lo[j]) q->lo[j] = Lo[p][j]; if (Hi[p][j] > q->hi[j]) q->hi[j] = Hi[p][j]; if (Cn[p][j] < cl[j]) cl[j] = Cn[p][j]; if (Cn[p][j] > ch[j]) ch[j] = Cn[p][j]; }
  q->l = s; q->n = n; if (n <= 4) return;
  float best = 1e30; int bx = -1, bb = 0; enum { B = 16 };
  for (int x = 0; x < 3; x++) { float w = ch[x] - cl[x]; if (w < 1e-5) continue; int c[B] = {0}; float l[B][3], h[B][3]; for (int i = 0; i < B; i++) for (int j = 0; j < 3; j++) { l[i][j] = 1e9; h[i][j] = -1e9; }
    for (int i = s; i < s + n; i++) { int p = I[i], b = (Cn[p][x] - cl[x]) / w * B; if (b > B - 1) b = B - 1; c[b]++; for (int j = 0; j < 3; j++) { l[b][j] = fminf(l[b][j], Lo[p][j]); h[b][j] = fmaxf(h[b][j], Hi[p][j]); } }
    float ra[B]; int rc[B]; float cl2[3] = {1e9, 1e9, 1e9}, ch2[3] = {-1e9, -1e9, -1e9}; int m = 0; for (int i = B - 1; i > 0; i--) { m += c[i]; for (int j = 0; j < 3; j++) { cl2[j] = fminf(cl2[j], l[i][j]); ch2[j] = fmaxf(ch2[j], h[i][j]); } float a = ch2[0] - cl2[0], b = ch2[1] - cl2[1], d = ch2[2] - cl2[2]; ra[i] = m ? a * b + b * d + d * a : 0; rc[i] = m; }
    float l1[3] = {1e9, 1e9, 1e9}, h1[3] = {-1e9, -1e9, -1e9}; m = 0; for (int i = 0; i < B - 1; i++) { m += c[i]; for (int j = 0; j < 3; j++) { l1[j] = fminf(l1[j], l[i][j]); h1[j] = fmaxf(h1[j], h[i][j]); } if (!m || !rc[i + 1]) continue; float a = h1[0] - l1[0], b = h1[1] - l1[1], d = h1[2] - l1[2], e = (a * b + b * d + d * a) * m + ra[i + 1] * rc[i + 1]; if (e < best) { best = e; bx = x; bb = i; } } }
  if (bx < 0) return; float w = ch[bx] - cl[bx]; int i = s, j = s + n - 1; while (i <= j) { int p = I[i], b = (Cn[p][bx] - cl[bx]) / w * B; if (b > B - 1) b = B - 1; if (b <= bb) i++; else { int t = I[i]; I[i] = I[j]; I[j--] = t; } }
  int m = i - s; if (!m || m == n) return; int c = nn; nn += 2; q->l = c; q->n = 0; build(c, s, m); build(c + 1, s + m, n - m); }
static int hits0(const Seg *s, const float *o, const float *d, float *t, float *nr) {
  double x = o[0] - s->A[0], y = o[1] - s->A[1], z = (o[2] - s->A[2]) / s->b, ou = x * s->u[0] + y * s->u[1], on = (-x * s->u[1] + y * s->u[0]) / s->a, du = d[0] * s->u[0] + d[1] * s->u[1], dn = (-d[0] * s->u[1] + d[1] * s->u[0]) / s->a, dz = d[2] / s->b; int r = 0;
  double A = dn * dn + dz * dz, B = on * dn + z * dz, C = on * on + z * z - 1; if (A > 1e-12f) { double D = B * B - A * C; if (D > 0) { double q = (-B - sqrt(D)) / A; if (q > 1e-3f && q < *t) { double p = ou + q * du; if (p >= 0 && p <= s->L) { double a = (on + q * dn) / s->a, b = (z + q * dz) / s->b; nr[0] = -a * s->u[1]; nr[1] = a * s->u[0]; nr[2] = b; *t = q; return 1; } } } else return 0; }
  for (int e = 0; e < 2; e++) { double oe = (ou - (e ? s->L : 0)) / s->a, de = du / s->a, a = A + de * de, b = B + oe * de, c = C + oe * oe, D = b * b - a * c; if (D <= 0) continue; double q = (-b - sqrt(D)) / a; if (q > 1e-3f && q < *t) { double p = ou + q * du; if (e ? p > s->L : p < 0) { double nu = (oe + q * de) / s->a, m = (on + q * dn) / s->a, w = (z + q * dz) / s->b; nr[0] = nu * s->u[0] - m * s->u[1]; nr[1] = nu * s->u[1] + m * s->u[0]; nr[2] = w; *t = q; r = 1; } } }
  return r; }
/* f = 1 (номер материала + 100): деталь напечатана лёжа, а стоит лицом к зрителю: её x, y, z — это x, высота, минус глубина */
static int hits(const Seg *s, const float *o, const float *d, float *t, float *nr) {
  if (!s->f) return hits0(s, o, d, t, nr); float p[3] = {o[0], o[2], -o[1]}, q[3] = {d[0], d[2], -d[1]}, m[3]; if (!hits0(s, p, q, t, m)) return 0; nr[0] = m[0]; nr[1] = -m[2]; nr[2] = m[1]; return 1; }
static int cast_(const float *o, const float *d, float *t, float *nr, int any, int *id) {
  float iv[3] = {1 / (fabsf(d[0]) < 1e-9f ? 1e-9f : d[0]), 1 / (fabsf(d[1]) < 1e-9f ? 1e-9f : d[1]), 1 / (fabsf(d[2]) < 1e-9f ? 1e-9f : d[2])}; int st[96], sp = 0, k = 0, r = 0; 
  #define BOX(m, tt) ({ Node *q_ = N + (m); float a_ = 0, b_ = *t; for (int j_ = 0; j_ < 3; j_++) { float p_ = (q_->lo[j_] - o[j_]) * iv[j_], w_ = (q_->hi[j_] - o[j_]) * iv[j_]; a_ = fmaxf(a_, fminf(p_, w_)); b_ = fminf(b_, fmaxf(p_, w_)); } tt = a_; a_ <= b_; })
  float t0; if (!BOX(0, t0)) return 0;
  for (;;) { Node *q = N + k; if (q->n) { for (int i = q->l; i < q->l + q->n; i++) if (hits(S + i, o, d, t, nr)) { r = 1; *id = i; if (any) return 1; } }
    else { float a, b; int x = BOX(q->l, a), y = BOX(q->l + 1, b); if (x && y) { int f = a <= b ? q->l : q->l + 1; st[sp++] = f == q->l ? q->l + 1 : q->l; k = f; continue; } if (x) { k = q->l; continue; } if (y) { k = q->l + 1; continue; } }
    if (!sp) return r; k = st[--sp]; } }
static inline float rn(unsigned *q) { *q ^= *q << 13; *q ^= *q >> 17; *q ^= *q << 5; return (*q >> 8) * (1.f / 16777216.f); }
static void nrm(float *v) { float q = 1 / sqrtf(v[0] * v[0] + v[1] * v[1] + v[2] * v[2] + 1e-20f); v[0] *= q; v[1] *= q; v[2] *= q; }
#define DOT(a, b) ((a)[0] * (b)[0] + (a)[1] * (b)[1] + (a)[2] * (b)[2])
static void cosd(const float *n, float *d, unsigned *q) { float z = 1 - 2 * rn(q), a = 6.2831853f * rn(q), r = sqrtf(fmaxf(0, 1 - z * z)); d[0] = n[0] + r * cosf(a); d[1] = n[1] + r * sinf(a); d[2] = n[2] + z; nrm(d); }
static float env0(const float *d) { return sky * (.55f + .45f * d[2]); }
static float env(const float *d) { float e = sky * (.55f + .45f * d[2]); float a = DOT(d, K); if (a > .90f) e += key * fminf(1, (a - .90f) / .04f); return e; }
int main(int c, char **v) {
  int n = atoi(v[2]); nl = atoi(v[4]); float *q = malloc((size_t)n * 8 * 4 + 4); FILE *f = fopen(v[1], "rb"); if (fread(q, 32, n, f) != n) return 1; fclose(f); Li = malloc(nl * 16 + 16); if (nl) { f = fopen(v[3], "rb"); if (fread(Li, 16, nl, f) != nl) return 1; fclose(f); }
  float e[3] = {atof(v[5]), atof(v[6]), atof(v[7])}, g[3] = {atof(v[8]), atof(v[9]), atof(v[10])}, F = atof(v[11]); int W = atoi(v[12]), H = atoi(v[13]), spp = atoi(v[14]); for (int k = 0; k < 3; k++) { pt[k] = atof(v[16 + k]); bg[k] = atof(v[22 + k]); tb[k] = atof(v[25 + k]); } kt = atof(v[19]); sky = atof(v[20]); key = atof(v[21]); gl = atof(v[28]);
  Seg *S0 = malloc(n * sizeof(Seg)); S = malloc(n * sizeof(Seg)); N = malloc(2 * n * sizeof(Node) + 64); I = malloc(n * 4); Cn = malloc(n * 12); Lo = malloc(n * 12); Hi = malloc(n * 12);
  for (int i = 0; i < n; i++) { float *p = q + 8 * i, dx = p[3] - p[0], dy = p[4] - p[1], L = sqrtf(dx * dx + dy * dy); Seg *s = S0 + i; s->A[0] = p[0]; s->A[1] = p[1]; s->A[2] = p[2]; s->u[0] = dx / L; s->u[1] = dy / L; s->L = L; s->a = p[5]; s->b = p[6]; s->f = p[7] > 99; s->m = s->f ? p[7] - 100 : p[7]; I[i] = i; for (int j = 0; j < 2; j++) { Lo[i][j] = fminf(p[j], p[3 + j]) - s->a; Hi[i][j] = fmaxf(p[j], p[3 + j]) + s->a; } Lo[i][2] = p[2] - s->b; Hi[i][2] = p[2] + s->b; for (int j = 0; j < 3; j++) Cn[i][j] = (Lo[i][j] + Hi[i][j]) / 2;  if (s->f) { float y0 = Lo[i][1], y1 = Hi[i][1]; Lo[i][1] = -p[2] - s->b; Hi[i][1] = -p[2] + s->b; Lo[i][2] = y0; Hi[i][2] = y1; for (int j = 0; j < 3; j++) Cn[i][j] = (Lo[i][j] + Hi[i][j]) / 2; }}
  int nm = atoi(v[30]); Mt = malloc(nm * 24); f = fopen(v[29], "rb"); if (fread(Mt, 24, nm, f) != nm) return 1; fclose(f); build(0, 0, n); for (int i = 0; i < n; i++) S[i] = S0[I[i]];
  float z[3] = {g[0] - e[0], g[1] - e[1], g[2] - e[2]}; nrm(z); float x[3] = {z[1], -z[0], 0}; nrm(x); float y[3] = {x[1] * z[2] - x[2] * z[1], x[2] * z[0] - x[0] * z[2], x[0] * z[1] - x[1] * z[0]}; if (y[2] < 0) for (int k = 0; k < 3; k++) y[k] = -y[k];
  for (int k = 0; k < 3; k++) K[k] = -.45f * z[k] - .75f * x[k]; K[2] += .75f; nrm(K); float *im = calloc(W * H * 3, 4);
  #pragma omp parallel for schedule(dynamic, 4)
  for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { unsigned r = (unsigned)(j * 7919 + i * 104729 + 12345) | 1; for (int k = 0; k < 6; k++) rn(&r); double A[3] = {0};
    for (int a = 0; a < spp; a++) { float px = (i + rn(&r) - W / 2.f) / F, py = (H / 2.f - j - rn(&r)) / F, d[3], o[3] = {e[0], e[1], e[2]}, T[3] = {1, 1, 1}, C[3] = {0}; for (int k = 0; k < 3; k++) d[k] = z[k] + px * x[k] + py * y[k]; nrm(d);
      int zerk = 0, dif = 0; for (int dep = 0; dep < 26; dep++) { float t = 1e9f, nr[3], tf = d[2] < -1e-5f ? -o[2] / d[2] : 1e9f; int id = 0, h = cast_(o, d, &t, nr, 0, &id); float tl = 1e9f; int il = -1;
        if (dep == 0 || 1) for (int k = 0; k < nl; k++) { float *l = Li + 4 * k, m[3] = {l[0] - o[0], l[1] - o[1], l[2] - o[2]}, b = DOT(m, d), D = b * b - DOT(m, m) + l[3] * l[3]; if (D > 0 && b > 0) { float w = b - sqrtf(D); if (w > 0 && w < tl) { tl = w; il = k; } } }
        if (il >= 0 && tl < t && tl < tf) { float r_ = Li[4 * il + 3]; if (dep == 0) { C[0] += 6; C[1] += 5; C[2] += 3.4f; } else if (zerk && r_ > 8) { float e_ = gl / (r_ * r_); C[0] += T[0] * e_; C[1] += T[1] * e_ * .84f; C[2] += T[2] * e_ * .58f; } break; }     /* лампочка (r > 8 мм) видна и в отражении */
        if (!h && tf > 1e8f) { if (dep == 0) for (int k = 0; k < 3; k++) C[k] += bg[k] * (1.15f - .5f * j / H); else for (int k = 0; k < 3; k++) C[k] += T[k] * (dif ? env0(d) : env(d)); break; }
        float alb[3]; int fl = !h || tf < t; const float *mt = Mt + 6 * S[id].m; if (fl && dep == 0) { float fd = (tf - 950) / 1500; if (fd > 0 && rn(&r) < fd * (2 - fmin(fd, 1))) { for (int k = 0; k < 3; k++) C[k] += bg[k] * (1.15f - .5f * j / H); break; } } if (fl) { for (int k = 0; k < 3; k++) { o[k] += d[k] * tf; alb[k] = tb[k]; } nr[0] = nr[1] = 0; nr[2] = 1; } else { for (int k = 0; k < 3; k++) { o[k] += d[k] * t; alb[k] = mt[k]; } nrm(nr); }
        float cs = -DOT(d, nr); if (cs < 0) { for (int k = 0; k < 3; k++) nr[k] = -nr[k]; cs = -cs; }
        float fr = (fl ? .02f : .045f) + (fl ? .10f : .95f) * powf(1 - cs, 5); int th = 0;
        if (rn(&r) < fr) { for (int k = 0; k < 3; k++) d[k] += 2 * cs * nr[k]; float s[3]; cosd(d, s, &r); for (int k = 0; k < 3; k++) d[k] = d[k] * .92f + s[k] * .08f; nrm(d); for (int k = 0; k < 3; k++) o[k] += nr[k] * 2e-3f; zerk = 1; dif = 0; continue; }
        if (!fl && rn(&r) < mt[4]) { float s[3]; for (int k = 0; k < 3; k++) { d[k] += 2 * cs * nr[k]; T[k] *= alb[k]; } cosd(d, s, &r); for (int k = 0; k < 3; k++) d[k] = d[k] * (1 - mt[5]) + s[k] * mt[5]; nrm(d); if (DOT(d, nr) < 0) { float w = DOT(d, nr); for (int k = 0; k < 3; k++) d[k] -= 2 * w * nr[k]; } for (int k = 0; k < 3; k++) o[k] += nr[k] * 2e-3f; zerk = 1; dif = 0; continue; } if (!fl && rn(&r) < mt[3]) th = 1; float m[3] = {nr[0], nr[1], nr[2]}; if (th) for (int k = 0; k < 3; k++) m[k] = -nr[k];
        for (int k = 0; k < 3; k++) { T[k] *= alb[k]; o[k] += m[k] * (th ? .5f : 2e-3f); }
        zerk = 0; dif = 1; { float cz = 1 - .10f * rn(&r), sz = sqrtf(1 - cz * cz), a_ = 6.2831853f * rn(&r), e1[3] = {K[1], -K[0], 0}, w[3]; nrm(e1); float e2[3] = {K[1] * e1[2] - K[2] * e1[1], K[2] * e1[0] - K[0] * e1[2], K[0] * e1[1] - K[1] * e1[0]};
          for (int u = 0; u < 3; u++) w[u] = K[u] * cz + sz * (cosf(a_) * e1[u] + sinf(a_) * e2[u]); float co = DOT(w, m); if (co > 0) { float tt = 1e9f, q_[3]; int i_; if (!cast_(o, w, &tt, q_, 1, &i_)) { float E = key * fminf(1, (cz - .90f) / .04f) * co * .2f; C[0] += T[0] * E * 1.05f; C[1] += T[1] * E; C[2] += T[2] * E * .92f; } } }
        if (nl) { int k = rn(&r) * nl; if (k >= nl) k = nl - 1; float *l = Li + 4 * k, w[3] = {l[0] - o[0], l[1] - o[1], l[2] - o[2]}; if (l[3] > 8) { float z_ = 1 - 2 * rn(&r), a_ = 6.2831853f * rn(&r), q_ = sqrtf(fmaxf(0, 1 - z_ * z_)) * l[3]; w[0] += q_ * cosf(a_); w[1] += q_ * sinf(a_); w[2] += z_ * l[3]; } float D = DOT(w, w), R = sqrtf(D), co; for (int u = 0; u < 3; u++) w[u] /= R; co = DOT(w, m); if (co > 0) { float tt = R - fminf(l[3], 8.f), q_[3]; int i_; if (!cast_(o, w, &tt, q_, 1, &i_)) { float E = gl * nl * co / (D + 30); C[0] += T[0] * E; C[1] += T[1] * E * .84f; C[2] += T[2] * E * .58f; } } }
        cosd(m, d, &r); if (dep > 3) { float p = fmaxf(T[0], fmaxf(T[1], T[2])); if (rn(&r) > p) break; for (int k = 0; k < 3; k++) T[k] /= p; } }
      for (int k = 0; k < 3; k++) A[k] += fminf(C[k], 8.f); }
    for (int k = 0; k < 3; k++) im[(j * W + i) * 3 + k] = A[k] / spp; }
  f = fopen(v[15], "wb"); fwrite(im, 12, W * H, f); fclose(f); return 0; }
