"""Узор сумки «Щелкунчик», снятый побусинно с видео оригинала (1000496651.mp4: перед кадр 5,0 с, спинка 2,6 с).
Сетка как в плетении: бусина стоит там, где (c + r) нечётно; r сверху вниз -10..39, c от середины -14..14.
R красный, W белый, K чёрный, G золото, S телесный, B синий, P розовый. python3 uzor_video.py -> uzor_video.json"""
import json
def rng(a, b): return range(a, b + 1)
def build(front):
    U = {}
    def put(r, q, *cs):
        for c in cs:
            assert (c + r) % 2, (r, c); U[r, c] = q
    def sym(r, q, *cs):
        for c in cs: put(r, q, c, -c)
    def fill(r, q, m): put(r, q, *[c for c in rng(-m, m) if (c + r) % 2])
    for r, m in ((-10, 3), (-9, 4), (-8, 5)): fill(r, 'G', m)
    for r in rng(-7, 1): fill(r, 'R', 12 + r); sym(r, 'G', 13 + r)          # шапка с золотым краем
    fill(2, 'R', 13); fill(3, 'R', 12); sym(3, 'W', 14); fill(4, 'R', 11); sym(4, 'W', 13)
    if front:
        put(-7, 'G', -4); put(-6, 'G', -5); put(-5, 'G', -4, -6); put(-4, 'G', -5, -7); put(-3, 'G', -4)   # место под бант
        fill(0, 'W', 5); fill(1, 'W', 6); put(1, 'S', 0); fill(2, 'S', 7)
        fill(3, 'S', 8); sym(3, 'K', 4, 6); fill(4, 'S', 9); sym(4, 'K', 3, 5, 7)          # брови
        for r in rng(5, 10): fill(r, 'W', 14 - (r % 2 == 0)); fill(r, 'S', 10 - (r % 2 == 0))
        sym(6, 'W', 3, 7); sym(6, 'K', 5); sym(7, 'K', 4, 6); sym(8, 'W', 3, 7); sym(8, 'K', 5); sym(9, 'W', 4, 6)   # глаза
        fill(11, 'W', 12); fill(11, 'S', 10); sym(11, 'P', 6, 8); fill(12, 'W', 11); fill(12, 'S', 9); sym(12, 'P', 7)
        fill(13, 'R', 10); fill(13, 'W', 6); fill(14, 'G', 13); fill(14, 'R', 9); fill(14, 'W', 7)
        fill(15, 'G', 14); fill(15, 'R', 10); fill(15, 'W', 6); fill(16, 'G', 13); fill(16, 'W', 7)
        for r in rng(17, 24):
            fill(r, 'R', 14 - (r % 2 == 0)); fill(r, 'K' if r < 21 else 'W', 6 + (r % 2 == 0))
            if r in (18, 20, 24): sym(r, 'G', 9)
        fill(25, 'R', 14); fill(25, 'G', 10); sym(25, 'K', 4); fill(26, 'B', 13); fill(26, 'G', 9); sym(26, 'K', 5)
        for r, m in ((27, 2), (28, 3), (29, 4)): fill(r, 'W' if r == 29 else 'B', 14 - (r % 2 == 0)); fill(r, 'R', 10 - (r % 2 == 0)); fill(r, 'B', m)
        put(29, 'W', 0)
    else:
        for r in rng(5, 17): fill(r, 'W', min(14 - (r % 2 == 0), 23 - r))
        fill(18, 'W', 3); fill(19, 'W', 2)
        sym(14, 'G', 11, 13); sym(15, 'G', 10, 12, 14); sym(16, 'G', 11, 13); sym(16, 'R', 9)
        for r in rng(17, 25):
            for c in rng(7, 14):
                if (c + r) % 2: sym(r, 'R', c)
        for r in rng(18, 24):
            for c in rng(0, 6):
                if (c + r) % 2 and (r, c) not in U: sym(r, 'K', c)
        for r, m in ((23, 2), (24, 3), (25, 2)): fill(r, 'W', m)
        sym(24, 'G', 7, 9); sym(25, 'G', 4, 6, 8, 10)
        fill(26, 'B', 13); fill(26, 'G', 9); fill(26, 'W', 1); fill(27, 'B', 14); fill(27, 'R', 10); put(27, 'W', 0)
        fill(28, 'B', 13); fill(28, 'R', 9); fill(29, 'W', 14); fill(29, 'R', 10)
    fill(30, 'W', 9); sym(30, 'W', 13); fill(31, 'W', 8); fill(32, 'W', 7)
    for r in rng(33, 39):
        for c in rng(2, 8):
            if (c + r) % 2: sym(r, 'K', c)
    if front: sym(34, 'G', 5); sym(35, 'G', 4, 6)
    return U
P = {'pered': build(True), 'zad': build(False)}
if __name__ == '__main__':
    J = {k: [''.join(U.get((r, c), '.') for c in rng(-14, 14)) for r in rng(-10, 39)] for k, U in P.items()}
    json.dump(J, open('uzor_video.json', 'w'), indent=0)
    for a, b in zip(*J.values()): print(a.replace('.', ' '), '|', b.replace('.', ' '))
    print({k: len(U) for k, U in P.items()})
