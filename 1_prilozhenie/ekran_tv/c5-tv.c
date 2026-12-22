/* c5-tv — экран Creator 5 Pro как телевизор.
 *   c5-tv -l 8099            ждёт поток JPEG-кадров по сети (ffmpeg -f mjpeg tcp://принтер:8099)
 *   c5-tv -f video.mjpeg -r 15   играет файл
 * Ничего в принтере не меняет: пока идёт показ, забирает касания себе и приостанавливает
 * GuppyScreen/HelixScreen, потом возвращает прежнюю картинку. Касание экрана = выход.
 * Заводскую программу firmwareExe не останавливает никогда: она управляет печатью.  */
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <setjmp.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <time.h>
#include <unistd.h>
#include <linux/input.h>
#include <jpeglib.h>

enum { W = 800, H = 480, FBSZ = W * H * 4, BUF = 1 << 20, IDLE_MS = 5000 };
static const char *fbdev = "/dev/fb0", *touchdev;
static unsigned char *fb, *saved, *buf, row[W * 4 * 3];
static unsigned shot[H][W];
static int tfd = -1;
static pid_t held[8]; static int nheld;
static volatile sig_atomic_t quit;

static long now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000L + t.tv_nsec / 1000000; }
static void onsig(int s) { (void)s; quit = 1; }

/* ---------- JPEG ---------- */
struct err { struct jpeg_error_mgr m; jmp_buf j; };
static void die(j_common_ptr c) { longjmp(((struct err *)c->err)->j, 1); }
static void hush(j_common_ptr c, int l) { (void)c; (void)l; }

static int show(unsigned char *p, size_t n) {
    static struct jpeg_decompress_struct c; struct err e;      /* битый кадр пропускаем */
    c.err = jpeg_std_error(&e.m); e.m.error_exit = die; e.m.emit_message = hush;
    if (setjmp(e.j)) { jpeg_destroy_decompress(&c); return 0; }
    jpeg_create_decompress(&c); jpeg_mem_src(&c, p, n); jpeg_read_header(&c, TRUE);
    if (c.image_width > 4096 || c.image_height > 4096) longjmp(e.j, 1);
    c.scale_num = 1; c.scale_denom = 1;
    while (c.scale_denom < 8 && (c.image_width / c.scale_denom > W || c.image_height / c.scale_denom > H)) c.scale_denom *= 2;
    c.out_color_space = JCS_EXT_BGRX; c.dct_method = JDCT_IFAST; c.do_fancy_upsampling = FALSE;
    jpeg_start_decompress(&c);
    int w = c.output_width, h = c.output_height;
    if (w > W || h > H) longjmp(e.j, 1);
    /* вписать с сохранением сторон */
    int dw = W, dh = h * W / w; if (dh > H) { dh = H; dw = w * H / h; }
    int ox = (W - dw) / 2, oy = (H - dh) / 2, y = 0;
    static int pw, ph; if (pw != dw || ph != dh) { memset(shot, 0, sizeof shot); pw = dw; ph = dh; }
    JSAMPROW r = row;
    for (int s = 0; s < h; s++) {
        jpeg_read_scanlines(&c, &r, 1);
        int y1 = (s + 1) * dh / h; if (y1 <= y) continue;
        unsigned *src = (unsigned *)row, *d = shot[oy + y] + ox;
        if (dw == w) memcpy(d, src, dw * 4);
        else { unsigned st = ((unsigned)w << 16) / dw, a = 0; for (int x = 0; x < dw; x++, a += st) d[x] = src[a >> 16]; }
        for (int k = y + 1; k < y1; k++) memcpy(shot[oy + k] + ox, d, dw * 4);
        y = y1;
    }
    jpeg_finish_decompress(&c); jpeg_destroy_decompress(&c);
    /* панель стоит боком: точка (x,y) лежит в fb[(799-x)*480+y]; плитками, чтобы щадить кэш */
    unsigned *o = (unsigned *)fb;
    for (int ty = 0; ty < H; ty += 16) for (int tx = 0; tx < W; tx += 16)
        for (int x = tx; x < tx + 16; x++) { unsigned *q = o + (W - 1 - x) * H + ty; for (int k = 0; k < 16; k++) q[k] = shot[ty + k][x] | 0xFF000000u; }
    return 1;
}

/* ---------- экран взять / вернуть ---------- */
static void hold_ui(void) {
    DIR *d = opendir("/proc"); struct dirent *e; char p[300], c[32];
    while (d && (e = readdir(d)) && nheld < 8) {
        int id = atoi(e->d_name); if (id <= 1) continue;
        snprintf(p, sizeof p, "/proc/%d/comm", id); FILE *f = fopen(p, "r"); if (!f) continue;
        if (fgets(c, sizeof c, f) && (!strncmp(c, "guppyscreen", 11) || !strncmp(c, "helix-screen", 12)) && !kill(id, SIGSTOP)) held[nheld++] = id;
        fclose(f);
    }
    if (d) closedir(d);
}
/* Сенсор ищем сами: на разных прошивках номер event разный. */
static int open_touch(void) {
    if (touchdev) return open(touchdev, O_RDONLY | O_NONBLOCK);
    for (int i = 0; i < 10; i++) {
        char p[40]; unsigned long ab[(ABS_MAX / 8 / sizeof(long)) + 1]; memset(ab, 0, sizeof ab);
        snprintf(p, sizeof p, "/dev/input/event%d", i); int f = open(p, O_RDONLY | O_NONBLOCK); if (f < 0) continue;
        int b = ABS_MT_POSITION_X, l = 8 * sizeof(long);
        if (ioctl(f, EVIOCGBIT(EV_ABS, sizeof ab), ab) >= 0 && (ab[b / l] >> (b % l) & 1)) { printf("сенсор %s\n", p); return f; }
        close(f);
    }
    puts("сенсор не найден"); return -1;
}
static void take(void) {
    memcpy(saved, fb, FBSZ); memset(shot, 0, sizeof shot);
    tfd = open_touch();
    /* Без захвата касаний экран не морозим: иначе нажатия «сквозь видео» сработали бы потом. */
    if (tfd >= 0 && ioctl(tfd, EVIOCGRAB, 1) == 0) hold_ui();
    else if (tfd >= 0) { close(tfd); tfd = -1; }
}
static void give(void) {
    memcpy(fb, saved, FBSZ);
    while (nheld) kill(held[--nheld], SIGCONT);
    if (tfd >= 0) { ioctl(tfd, EVIOCGRAB, 0); close(tfd); tfd = -1; }
}
static int touched(void) {
    struct input_event v[16]; int n, t = 0;
    while (tfd >= 0 && (n = read(tfd, v, sizeof v)) > 0)
        for (int i = 0; i < n / (int)sizeof v[0]; i++) if ((v[i].type == EV_KEY && v[i].code == BTN_TOUCH && !v[i].value) || (v[i].type == EV_ABS && v[i].code == ABS_MT_TRACKING_ID && v[i].value < 0)) t = 1;   /* палец отпущен */
    return t;
}

/* Границы кадра FFD8..FFD9. Возвращает длину кадра с позиции *a, 0 — кадр ещё не весь. */
static size_t frame(unsigned char *b, size_t n, size_t *a) {
    size_t i = *a;
    while (i + 1 < n && !(b[i] == 0xFF && b[i + 1] == 0xD8)) i++;
    *a = i;
    for (size_t k = i + 2; k + 1 < n; k++) { unsigned char *q = memchr(b + k, 0xFF, n - 1 - k); if (!q) break; k = q - b; if (b[k + 1] == 0xD9) return k + 2 - i; }
    return 0;
}

static void play(int in, int net, int fps) {
    size_t n = 0; long t0 = now(), last = t0; int shown = 0, bad = 0, skipped = 0, taken = 0, eof = 0; long next = t0;
    while (!quit) {
        if (taken && touched()) { puts("касание — выход"); break; }
        if (!eof && n < BUF) {
            struct pollfd p = { in, POLLIN, 0 };
            int ready = net ? poll(&p, 1, 100) : 1;
            if (ready > 0) {
                ssize_t r = read(in, buf + n, BUF - n);
                if (r < 0 && errno == EINTR) continue;
                if (r <= 0) eof = 1; else { n += r; last = now(); }
            }
        }
        if (net && !eof && now() - last > IDLE_MS) { puts("поток замолчал"); break; }
        size_t a = 0, len = frame(buf, n, &a);
        if (!len) { if (eof) break; if (a) { memmove(buf, buf + a, n - a); n -= a; } if (n == BUF) n = 0; continue; }
        if (net) for (;;) { size_t a2 = a + len, l2 = frame(buf, n, &a2); if (!l2) break; a = a2; len = l2; skipped++; }   /* отстали — берём свежий */
        if (!taken) { take(); taken = 1; }
        if (show(buf + a, len)) shown++; else bad++;
        n -= a + len; memmove(buf, buf + a + len, n);
        if (!net) { next += 1000 / fps; long w = next - now(); if (w > 0) usleep(w * 1000); else next = now(); }
    }
    long dt = now() - t0; if (dt < 1) dt = 1;
    printf("кадров %d, пропущено %d, битых %d, %ld.%ld к/с\n", shown, skipped, bad, shown * 1000L / dt, shown * 10000L / dt % 10); fflush(stdout);
    if (taken) give();
}

int main(int c, char **v) {
    int o, port = 0, fps = 15; const char *file = 0;
    while ((o = getopt(c, v, "l:f:r:d:t:")) > 0) switch (o) {
        case 'l': port = atoi(optarg); break; case 'f': file = optarg; break; case 'r': fps = atoi(optarg); break;
        case 'd': fbdev = optarg; break; case 't': touchdev = optarg; break; default: return 2; }
    if ((!port && !file) || fps < 1 || fps > 60) { fputs("c5-tv -l порт | -f файл.mjpeg [-r кадров]\n", stderr); return 2; }
    setpriority(PRIO_PROCESS, 0, 19);                          /* печать важнее */
    struct sigaction sa; memset(&sa, 0, sizeof sa); sa.sa_handler = onsig;
    sigaction(SIGTERM, &sa, 0); sigaction(SIGINT, &sa, 0); sigaction(SIGHUP, &sa, 0); signal(SIGPIPE, SIG_IGN);
    int f = open(fbdev, O_RDWR); if (f < 0) { perror(fbdev); return 1; }
    fb = mmap(0, FBSZ, PROT_READ | PROT_WRITE, MAP_SHARED, f, 0); if (fb == MAP_FAILED) { perror("mmap"); return 1; }
    saved = malloc(FBSZ); buf = malloc(BUF); if (!saved || !buf) return 1;
    if (file) { int in = open(file, O_RDONLY); if (in < 0) { perror(file); return 1; } play(in, 0, fps); return 0; }
    int s = socket(AF_INET, SOCK_STREAM, 0), one = 1; setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    struct sockaddr_in a; memset(&a, 0, sizeof a); a.sin_family = AF_INET; a.sin_port = htons(port);
    if (bind(s, (struct sockaddr *)&a, sizeof a) || listen(s, 1)) { perror("порт"); return 1; }
    while (!quit) { int in = accept(s, 0, 0); if (in < 0) continue; play(in, 1, fps); close(in); }
    return 0;
}
