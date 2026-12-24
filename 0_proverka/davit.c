/* Где сопло давит: пластика в слое больше, чем места, или зазор до прошлого слоя меньше толщины нити. Вызывает davit.py. */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <omp.h>
typedef struct { float x0, y0, x1, y1, z, h, a, l; } S;
#define PX .1f
static void box(const float *in, float *out, int w, int h, int r) {   /* среднее в квадрате (2r+1)² */
    float *t = malloc(sizeof(float) * w * h); float k = 1.f / (2 * r + 1);
    for (int y = 0; y < h; y++) { float s = 0; const float *p = in + y * w; for (int x = 0; x < r && x < w; x++) s += p[x]; for (int x = 0; x < w; x++) { if (x + r < w) s += p[x + r]; if (x - r - 1 >= 0) s -= p[x - r - 1]; t[y * w + x] = s * k; } }
    float *c = calloc(w, sizeof(float)); for (int y = 0; y < r && y < h; y++) for (int x = 0; x < w; x++) c[x] += t[y * w + x];
    for (int y = 0; y < h; y++) { if (y + r < h) for (int x = 0; x < w; x++) c[x] += t[(y + r) * w + x]; if (y - r - 1 >= 0) for (int x = 0; x < w; x++) c[x] -= t[(y - r - 1) * w + x]; for (int x = 0; x < w; x++) out[y * w + x] = c[x] * k; }
    free(t); free(c);
}
int main(int c, char **v) {
    FILE *f = fopen(v[1], "rb"); fseek(f, 0, SEEK_END); long n = ftell(f) / sizeof(S); rewind(f); S *q = malloc(n * sizeof(S)); if (fread(q, sizeof(S), n, f) != (size_t)n) return 1; fclose(f);
    int L = (int)q[n - 1].l + 1; long *b = malloc(sizeof(long) * (L + 1)); long i = 0; for (int l = 0; l <= L; l++) { while (i < n && (int)q[i].l < l) i++; b[l] = i; }
    float *R = calloc(L * 5, sizeof(float));
#pragma omp parallel for schedule(dynamic, 2)
    for (int l = 0; l < L; l++) {
        if (b[l + 1] <= b[l]) continue; float X0 = 1e9, Y0 = 1e9, X1 = -1e9, Y1 = -1e9;
        for (long j = b[l]; j < b[l + 1]; j++) { S *s = q + j; X0 = fminf(X0, fminf(s->x0, s->x1)); X1 = fmaxf(X1, fmaxf(s->x0, s->x1)); Y0 = fminf(Y0, fminf(s->y0, s->y1)); Y1 = fmaxf(Y1, fmaxf(s->y0, s->y1)); }
        X0 -= 3; Y0 -= 3; X1 += 3; Y1 += 3; int w = (X1 - X0) / PX, h = (Y1 - Y0) / PX; float *D = calloc((long)w * h, 4), *M = calloc((long)w * h, 4), *A = malloc(4l * w * h), *B = malloc(4l * w * h);
        for (long j = b[l]; j < b[l + 1]; j++) {
            S *s = q + j; float dx = s->x1 - s->x0, dy = s->y1 - s->y0, d = hypotf(dx, dy); if (d < 1e-4f) continue; float ux = dx / d, uy = dy / d, r = s->a / s->h / 2, e = r + .15f + PX;
            int xa = fmaxf(0, (fminf(s->x0, s->x1) - e - X0) / PX), xb = fminf(w - 1, (fmaxf(s->x0, s->x1) + e - X0) / PX), ya = fmaxf(0, (fminf(s->y0, s->y1) - e - Y0) / PX), yb = fminf(h - 1, (fmaxf(s->y0, s->y1) + e - Y0) / PX);
            for (int y = ya; y <= yb; y++) for (int x = xa; x <= xb; x++) {
                float px = X0 + (x + .5f) * PX - s->x0, py = Y0 + (y + .5f) * PX - s->y0, t = px * ux + py * uy, o = fabsf(py * ux - px * uy), en = fminf(t, d - t) / PX + .5f; en = en < 0 ? 0 : en > 1 ? 1 : en;
                float k = (r - o) / PX + .5f; k = k < 0 ? 0 : k > 1 ? 1 : k; D[(long)y * w + x] += k * en;
                float tt = t < 0 ? 0 : t > d ? d : t, g = hypotf(px - tt * ux, py - tt * uy); if (g < r + .15f) M[(long)y * w + x] = 1;      /* сбоку нити свободно ещё 0,15 мм: туда она раздастся */
            }
        }
        box(D, A, w, h, 7); box(M, B, w, h, 7); float mx = 0, mx_x = 0, mx_y = 0; double iz = 0, vs = 0;
        for (long p = 0; p < (long)w * h; p++) { float g = A[p] - B[p]; vs += D[p]; if (g > 0) { iz += g; if (B[p] > .35f && g / B[p] > mx) { mx = g / B[p]; mx_x = X0 + (p % w) * PX; mx_y = Y0 + (p / w) * PX; } } }
        float *r = R + l * 5; r[0] = q[b[l]].z; r[1] = vs > 0 ? iz / vs : 0; r[2] = mx; r[3] = mx_x; r[4] = mx_y; free(D); free(M); free(A); free(B);
    }
    fwrite(R, 4, L * 5, stdout); return 0;
}
