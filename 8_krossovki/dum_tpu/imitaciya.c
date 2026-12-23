/* Имитация печати: карта высот 0,1 мм. Ищет нить в воздухе, удары сопла о напечатанное, пишет объёмную сетку для картинки.
   gcc -O2 -o imitaciya imitaciya.c -lm ; ./imitaciya файл.gcode [сетка.bin x0 y0 z0 nx ny nz шаг] */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define N 2570
#define S 10.0
static float top[N][N]; static unsigned char col[N][N]; static float fz[N][N];
typedef struct { float len, x, y, z; int t, ln; } Run; static Run runs[200000]; static int nr = 0;
typedef struct { float d, x, y, z; int t, ln, ex; } Hit; static Hit hits[400000]; static int nh = 0;
int main(int c, char **v) {
  FILE *f = fopen(v[1], "r"); char l[256]; double x = 0, y = 0, z = 5, h = .25, F = 1000; int T = 0, ln = 0, st = 0; double vol[4] = {0}, volz[4] = {0};
  unsigned char *g = 0; double gx = 0, gy = 0, gz = 0, gs = .2; int nx = 0, ny = 0, nz = 0;
  if (c > 9) { gx = atof(v[3]); gy = atof(v[4]); gz = atof(v[5]); nx = atoi(v[6]); ny = atoi(v[7]); nz = atoi(v[8]); gs = atof(v[9]); g = calloc((size_t)nx * ny * nz, 1); }
  double bv[60] = {0}, ba[60] = {0};
  double run = 0, rx = 0, ry = 0; double maxz = 0, bx0 = 1e9, bx1 = -1e9, by0 = 1e9, by1 = -1e9; long nseg = 0; double unsA = 0, totA = 0, ovA = 0; double deep = 0; int nd = 0; int prevext = 0;
  while (fgets(l, 256, f)) { ln++;
    if (l[0] == ';') { if (l[1] == 'H' && l[2] >= '0' && l[2] <= '9') h = atof(l + 2); if (strstr(l, "start_gcode end")) st = 1; if (strstr(l, "end_gcode")) if (!strstr(l, "start")) break; continue; }
    if (l[0] == 'T' && l[1] >= '0' && l[1] <= '3') { T = l[1] - '0'; prevext = 0; continue; }
    if (l[0] != 'G' || (l[1] != '0' && l[1] != '1') || l[2] != ' ') continue;
    double nX = x, nY = y, nZ = z, e = 0; char *p = l + 3; while (*p) { while (*p == ' ') p++; char k = *p; if (!k || k == '\n' || k == ';') break; double q = strtod(p + 1, &p); if (k == 'X') nX = q; else if (k == 'Y') nY = q; else if (k == 'Z') nZ = q; else if (k == 'E') e = q; else if (k == 'F') F = q; }
    double dx = nX - x, dy = nY - y, d = hypot(dx, dy); if (isnan(nX) || isnan(nY) || isnan(e)) { printf("NaN строка %d\n", ln); return 1; }
    if (st) {
      int ext = e > 0 && d > 1e-4;
      /* удары: плоский кончик 0,6 мм и конус 45° */
      int ns = (int)(d / .15) + 1; double worst = 0, wx = 0, wy = 0;
      for (int i = (d > 1e-4 ? 0 : ns); i <= ns; i++) { double t = (double)i / ns, px = x + dx * t, py = y + dy * t, pz = z + (nZ - z) * t; int cx = (int)lround(px * S), cy = (int)lround(py * S); int R_ = 16;
        if (maxz < pz + .03) break;
        for (int b = -R_; b <= R_; b++) for (int a = -R_; a <= R_; a++) { int X = cx + a, Y = cy + b; if (X < 0 || Y < 0 || X >= N || Y >= N) continue; double r = sqrt(a * a + b * b) / S; if (r > 1.6) continue; double lim = pz + .03 + (r > .6 ? (r - .6) * 1.2 : 0); if (top[Y][X] > lim) { double q = top[Y][X] - lim + .03; if (q > worst) { worst = q; wx = px; wy = py; } } } }
      if (worst > .05 && nh < 400000) { hits[nh++] = (Hit){worst, wx, wy, z, T, ln, ext}; }
      if (d > 1e-4 || fabs(nZ - z) > 1e-6) { double q = maxz - nZ; if (q > deep) { deep = q; nd = ln; } }
      if (ext) { nseg++; double A = e * 2.40528 / d, w = A / h; vol[T] += e * 2.40528; if (w > 1.2) w = 1.2; if (w < .15) w = .15; double hw = w / 2, ux = dx / d, uy = dy / d;
        if (nX < bx0) bx0 = nX; if (nX > bx1) bx1 = nX; if (nY < by0) by0 = nY; if (nY > by1) by1 = nY; int cells = 0, uns = 0, ov = 0, nc = 0;
        double lim_ = (c > 10 && nZ > atof(v[10]) && nZ < atof(v[10]) + .35) ? .35 : .06;   /* первый слой полотна: зазор до опоры допустим */
        { int ms = (int)(d / .2) + 1; for (int i = 0; i < ms; i++) { double t = (i + .5) / ms, qx = x + dx * t, qy = y + dy * t; int sup = 0, tot = 0; for (double q = -hw + .05; q < hw; q += .1) { int X = (int)lround((qx - uy * q) * S), Y = (int)lround((qy + ux * q) * S); if (X < 0 || Y < 0 || X >= N || Y >= N) continue; tot++; if (nZ - h - top[Y][X] <= lim_) sup++; }
            if (sup < .25 * tot) { if (!run) { rx = qx; ry = qy; } run += d / ms; } else { if (run > .8 && nr < 200000) runs[nr++] = (Run){run, rx, ry, nZ, T, ln}; run = 0; } } }
        int X0 = (int)floor((fmin(x, nX) - hw) * S), X1 = (int)ceil((fmax(x, nX) + hw) * S), Y0 = (int)floor((fmin(y, nY) - hw) * S), Y1 = (int)ceil((fmax(y, nY) + hw) * S);
        for (int Y = Y0; Y <= Y1; Y++) for (int X = X0; X <= X1; X++) { if (X < 0 || Y < 0 || X >= N || Y >= N) continue; double px = X / S - x, py = Y / S - y, s = px * ux + py * uy, q = fabs(-px * uy + py * ux); if (q > hw) continue; if (s < 0 || s > d) { double r = s < 0 ? hypot(px, py) : hypot(px - dx, py - dy); if (r > hw) continue; if (s < 0 && prevext) { } }
            if (s >= 0 && s <= d) { cells++; double gap = nZ - h - top[Y][X]; if (top[Y][X] >= nZ - 1e-3) ov++; else { if (gap > lim_) uns++; } }
            if (top[Y][X] < nZ - 1e-3) { top[Y][X] = nZ; nc++; } col[Y][X] = T + 1; }
        if (g) { double st2 = gs * .5; int m = (int)(d / st2) + 1, k = (int)(hw / st2) + 1; int z0 = (int)floor((nZ - h - gz) / gs + .5 + 1e-4), z1 = (int)floor((nZ - gz) / gs + .5 + 1e-4); if (z1 <= z0) z1 = z0 + 1; for (int i = 0; i <= m; i++) for (int j = -k; j <= k; j++) { double q = hw * j / k, px = x + dx * i / m - uy * q, py = y + dy * i / m + ux * q; int a = (int)floor((px - gx) / gs), b = (int)floor((py - gy) / gs); if (a < 0 || b < 0 || a >= nx || b >= ny) continue; for (int zz = z0; zz < z1; zz++) if (zz >= 0 && zz < nz) g[((size_t)zz * ny + b) * nx + a] = T + 1; } }
        { int b = (int)(nZ / 2.); if (b < 60) { bv[b] += e * 2.40528; ba[b] += nc * h / (S * S); } }
        totA += cells; unsA += uns; ovA += ov; if (nZ > maxz) maxz = nZ;
        prevext = 1;
      } else { if (run > .8 && nr < 200000) runs[nr++] = (Run){run, rx, ry, z, T, ln}; run = 0; prevext = 0; }
    }
    x = nX; y = nY; z = nZ; }
  printf("отрезков %ld; рамка X %.1f–%.1f Y %.1f–%.1f, верх %.2f\n", nseg, bx0, bx1, by0, by1, maxz);
  printf("объём см³ ч/к/б/з: %.1f %.1f %.1f %.1f; площадь нитей без опоры %.2f%%, внахлёст %.1f%%\n", vol[0] / 1000, vol[1] / 1000, vol[2] / 1000, vol[3] / 1000, 100 * unsA / totA, 100 * ovA / totA);
  printf("сопло ниже самого высокого места детали: до %.2f мм (строка %d)\n", deep, nd);
  printf("выдавлено / занято места по высоте (2 мм):"); for (int b = 0; b < 60; b++) if (ba[b] > 1) printf(" %.2f", bv[b] / ba[b]); printf("\n");
  /* висящие нити по высотам */
  double bins[400] = {0}, mx[400] = {0}; int cn[400] = {0}; int im[400] = {0};
  for (int i = 0; i < nr; i++) { int b = (int)(runs[i].z / .5); if (b > 399) b = 399; bins[b] += runs[i].len; cn[b]++; if (runs[i].len > mx[b]) { mx[b] = runs[i].len; im[b] = i; } }
  printf("нити в воздухе (длиннее 0,8 мм) по высоте:\n"); for (int b = 0; b < 400; b++) if (cn[b]) { Run r = runs[im[b]]; printf("  z %.1f: %d шт, всего %.0f мм, самая длинная %.1f мм у (%.1f, %.1f) z %.2f T%d стр %d\n", b * .5, cn[b], bins[b], mx[b], r.x, r.y, r.z, r.t, r.ln); }
  double hb[400] = {0}; int hc[400] = {0}, hi[400] = {0}, he[400] = {0};
  for (int i = 0; i < nh; i++) { int b = (int)(hits[i].z / 1.); if (b > 399) b = 399; hc[b]++; he[b] += hits[i].ex; if (hits[i].d > hb[b]) { hb[b] = hits[i].d; hi[b] = i; } }
  printf("удары сопла (глубже 0,05 мм): %d\n", nh); for (int b = 0; b < 400; b++) if (hc[b]) { Hit q = hits[hi[b]]; printf("  z %d: %d (при печати %d), худший %.2f мм у (%.1f, %.1f) z %.2f T%d стр %d\n", b, hc[b], he[b], hb[b], q.x, q.y, q.z, q.t, q.ln); }
  { char nm[600]; snprintf(nm, 600, "%s.runs", c > 2 ? v[2] : "/tmp/karta"); FILE *o = fopen(nm, "w"); if (o) { for (int i = 0; i < nr; i++) fprintf(o, "%.2f %.2f %.2f %.3f %d %d\n", runs[i].len, runs[i].x, runs[i].y, runs[i].z, runs[i].t, runs[i].ln); fclose(o); } }
  if (g) { FILE *o = fopen(v[2], "wb"); fwrite(g, 1, (size_t)nx * ny * nz, o); fclose(o); }
  char nm[600]; snprintf(nm, 600, "%s.top", c > 2 ? v[2] : "/tmp/karta"); FILE *o = fopen(nm, "wb"); if (o) { fwrite(top, 4, (size_t)N * N, o); fwrite(col, 1, (size_t)N * N, o); fclose(o); }
  return 0; }
