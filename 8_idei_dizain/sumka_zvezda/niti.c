/* Нити из G-code: niti файл.gcode выход.f32 BX BY YMAX -> строки x0 y0 x1 y1 z h ширина материал (координаты вещи). YMAX — дальше него башня и полоски чистки. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
int main(int c, char **a) {
    FILE *f = fopen(a[1], "r"), *o = fopen(a[2], "wb"); float bx = atof(a[3]), by = atof(a[4]), ym = atof(a[5]); char l[512]; double x = 0, y = 0, z = 0, h = .3; int t = 0, L = -1; long n = 0; const int mt[4] = {1, 4, 2, 5};
    while (fgets(l, sizeof l, f)) {
        if (!strncmp(l, ";LAYER:", 7)) { L++; continue; }
        if (l[0] == ';' && l[1] == 'H' && l[2] >= '0' && l[2] <= '9') { h = atof(l + 2); continue; }
        if (l[0] == 'T' && l[1] >= '0' && l[1] <= '3') { t = l[1] - '0'; continue; }
        if (l[0] != 'G' || (l[1] != '0' && l[1] != '1') || l[2] != ' ') continue;
        double nx = x, ny = y, e = 0; char *p = l + 2; while (*p && *p != ';') { if (*p == 'X') nx = strtod(p + 1, &p); else if (*p == 'Y') ny = strtod(p + 1, &p); else if (*p == 'Z') z = strtod(p + 1, &p); else if (*p == 'E') e = strtod(p + 1, &p); else p++; }
        double d = hypot(nx - x, ny - y);
        if (L >= 0 && e > 0 && d > 1e-3 && (ny > y ? ny : y) < ym) { double w = e * 2.40528 / h / d / 1.02; if (w > 1.1) w = 1.1; float r[8] = {x - bx, y - by, nx - bx, ny - by, z, h, w, mt[t]}; fwrite(r, 4, 8, o); n++; }
        x = nx; y = ny;
    }
    fclose(o); printf("%ld\n", n); return 0;
}
