"""6 вариантов дизайна главного экрана «Печать C5» — HTML-макеты → PNG (Playwright)."""
import math, os
HERE = os.path.dirname(os.path.abspath(__file__))
P = 0.47
D = dict(file="Бәйтерек.gcode", pct="47", layer="212 / 496", left="1 ч 12 мин", eta="18:05", speed="100%")

def ring(size, stroke, c1, c2, track, glow=False, cap="round", inner=""):
    r = (size - stroke) / 2
    L = 2 * math.pi * r
    g = f'<filter id="gl"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>' if glow else ""
    return f'''<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}"><defs><linearGradient id="rg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>{g}</defs>
<circle cx="{size/2}" cy="{size/2}" r="{r}" fill="none" stroke="{track}" stroke-width="{stroke}"/>
<circle cx="{size/2}" cy="{size/2}" r="{r}" fill="none" stroke="url(#rg)" stroke-width="{stroke}" stroke-linecap="{cap}"
 stroke-dasharray="{L*P:.1f} {L:.1f}" transform="rotate(-90 {size/2} {size/2})" {'filter="url(#gl)"' if glow else ''}/>{inner}</svg>'''

ICONS = {  # простые линейные иконки 24×24
 "printer": '<path d="M6 9V3h12v6M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2M6 14h12v7H6z"/>',
 "play": '<path d="M7 4l13 8-13 8z"/>',
 "flame": '<path d="M12 22c4 0 7-3 7-7 0-4-3-6-4-10-2 2-2 4-3 5-1-2-1-3-2-4-2 3-5 6-5 9 0 4 3 7 7 7z"/>',
 "more": '<circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/>',
 "pause": '<path d="M8 5v14M16 5v14"/>',
 "stop": '<rect x="6" y="6" width="12" height="12" rx="2"/>',
 "cam": '<path d="M3 7h4l2-3h6l2 3h4v13H3z"/><circle cx="12" cy="13" r="4"/>',
 "light": '<path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.7V17h8v-2.3A7 7 0 0 0 12 2z"/>',
 "bell": '<path d="M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9M10 21h4"/>',
 "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
}
def ic(n, size=22, color="currentColor", sw=2, fill="none"):
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="{fill}" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{ICONS[n]}</svg>'

def nav(active_bg, fg, dim, bg, radius=18, pill=True):
    items = [("printer", "Принтер"), ("play", "Печать"), ("flame", "Нагрев"), ("more", "Ещё")]
    out = []
    for i, (k, t) in enumerate(items):
        on = i == 0
        out.append(f'<div class="nv {"on" if on else ""}">{ic(k, 22, fg if on else dim)}<span>{t}</span></div>')
    return f'''<div class="nav" style="background:{bg}">{''.join(out)}</div>
<style>.nav{{position:absolute;left:0;right:0;bottom:0;height:78px;display:flex;padding:8px 10px 14px;gap:6px}}
.nv{{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font-size:11.5px;color:{dim};border-radius:{radius}px}}
.nv.on{{color:{fg};{('background:' + active_bg) if pill else ''}}}</style>'''

STATUS = '''<div class="sb"><span>16:42</span><span>Wi-Fi ▾ ▮▮▮ 82%</span></div>'''

def page(body, css, bg):
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}} body{{width:390px;height:844px;overflow:hidden;font-family:Inter,"Noto Color Emoji",sans-serif;background:{bg};position:relative}}
.sb{{height:44px;display:flex;justify-content:space-between;align-items:center;padding:0 22px;font-size:13px;font-weight:600;opacity:.85}}
{css}</style></head><body>{body}</body></html>'''

V = {}

# 1. Графит — спокойный тёмный минимализм
V["1_grafit"] = ("Графит", "спокойный тёмный минимализм", page(f'''
<div style="color:#E8EAED">{STATUS}
<div class="hd"><div><div class="t">Creator 5 Pro</div><div class="s">192.168.0.148 · прошивка 2.0</div></div><div class="pill"><i></i>Печатает</div></div>
<div class="card hero">{ring(220, 14, "#4C8DFF", "#9B6BFF", "#262A31", inner=f'<text x="110" y="112" text-anchor="middle" font-size="54" font-weight="700" fill="#F1F3F5">{D["pct"]}%</text><text x="110" y="140" text-anchor="middle" font-size="13" fill="#9AA0A6">осталось {D["left"]}</text>')}
<div class="fn">{D["file"]}</div><div class="mt">Слой {D["layer"]} · закончит в {D["eta"]}</div>
<div class="btns"><div class="b g">{ic("pause",20,"#E8EAED")} Пауза</div><div class="b r">{ic("stop",20,"#fff")} Стоп</div></div></div>
<div class="row3"><div class="tc"><b>255°</b><span>Сопло 1 · PETG</span></div><div class="tc"><b>85°</b><span>Стол</span></div><div class="tc"><b>32°</b><span>Камера</span></div></div>
<div class="card seg"><div>Тихий</div><div class="on">Средний</div><div>Быстрый</div><div>Авто</div></div>
</div>{nav("#232937", "#FFFFFF", "#7E858F", "#0B0D10")}''', '''
.hd{display:flex;justify-content:space-between;align-items:center;padding:6px 20px 14px}.t{font-size:26px;font-weight:700}.s{font-size:12.5px;color:#8A9099;margin-top:2px}
.pill{background:#13261C;color:#7FD6A0;font-size:13px;font-weight:600;padding:7px 12px;border-radius:14px;display:flex;align-items:center;gap:7px}.pill i{width:8px;height:8px;border-radius:4px;background:#46B36A}
.card{background:#171A20;margin:0 14px 12px;border-radius:24px;padding:18px}.hero{display:flex;flex-direction:column;align-items:center}
.fn{font-size:19px;font-weight:650;margin-top:10px}.mt{font-size:13.5px;color:#9AA0A6;margin-top:4px}
.btns{display:flex;gap:10px;width:100%;margin-top:16px}.b{flex:1;height:52px;border-radius:16px;display:flex;align-items:center;justify-content:center;gap:8px;font-weight:600;font-size:15px}
.g{background:#262B34}.r{background:#C64545;color:#fff}
.row3{display:flex;gap:10px;margin:0 14px 12px}.tc{flex:1;background:#171A20;border-radius:20px;padding:14px}.tc b{font-size:22px;display:block}.tc span{font-size:12px;color:#8A9099}
.seg{display:flex;padding:5px;gap:4px}.seg div{flex:1;text-align:center;padding:11px 0;border-radius:14px;font-size:13.5px;color:#9AA0A6}.seg .on{background:#4C8DFF;color:#fff;font-weight:600}
''', "#0E1014"))

# 2. Неон — стекло и свечение
V["2_neon"] = ("Неон", "стекло и свечение, цифры моноширинным", page(f'''
<div style="color:#EAF2FF">{STATUS}
<div class="hd"><div class="t">CREATOR&nbsp;5&nbsp;PRO</div><div class="pill">● ONLINE</div></div>
<div class="glass hero">{ring(236, 10, "#00E5FF", "#FF3DCB", "rgba(255,255,255,.08)", glow=True, inner=f'<text x="118" y="122" text-anchor="middle" font-family="JetBrains Mono" font-size="56" font-weight="700" fill="#fff">{D["pct"]}<tspan font-size="26">%</tspan></text><text x="118" y="150" text-anchor="middle" font-family="JetBrains Mono" font-size="12.5" fill="#8FB8FF">ETA {D["eta"]} · −{D["left"]}</text>')}
<div class="fn">{D["file"]}</div><div class="mt">LAYER {D["layer"]} · SPEED {D["speed"]}</div></div>
<div class="grid"><div class="glass st"><span>NOZZLE&nbsp;1</span><b>255°</b><i style="--w:100%"></i></div><div class="glass st"><span>BED</span><b>85°</b><i style="--w:100%"></i></div><div class="glass st"><span>CHAMBER</span><b>32°</b><i style="--w:40%"></i></div></div>
<div class="act"><div class="nb">{ic("pause",22,"#00E5FF")}</div><div class="nb">{ic("cam",22,"#00E5FF")}</div><div class="nb">{ic("light",22,"#00E5FF")}</div><div class="nb red">{ic("stop",22,"#FF5C8A")}</div></div>
</div>{nav("rgba(0,229,255,.12)", "#00E5FF", "#6F7FA8", "rgba(8,10,25,.85)")}''', '''
body{background:radial-gradient(120% 80% at 20% 0%,#2A1B5E 0%,#0B0C1F 55%,#05060E 100%)}
.hd{display:flex;justify-content:space-between;align-items:center;padding:8px 20px 16px}.t{font-family:"JetBrains Mono";font-size:20px;font-weight:700;letter-spacing:2px}
.pill{font-family:"JetBrains Mono";font-size:12px;color:#3DFFB2;border:1px solid rgba(61,255,178,.4);padding:6px 10px;border-radius:10px}
.glass{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.10);backdrop-filter:blur(14px);border-radius:26px}
.hero{margin:0 14px 12px;padding:16px;display:flex;flex-direction:column;align-items:center}
.fn{font-size:19px;font-weight:650;margin-top:6px}.mt{font-family:"JetBrains Mono";font-size:12px;color:#8FB8FF;margin-top:5px;letter-spacing:.5px}
.grid{display:flex;gap:10px;margin:0 14px 12px}.st{flex:1;padding:14px;border-radius:20px}.st span{font-family:"JetBrains Mono";font-size:10.5px;color:#8FB8FF;letter-spacing:1px}
.st b{display:block;font-family:"JetBrains Mono";font-size:24px;margin:4px 0 8px}.st i{display:block;height:4px;border-radius:2px;background:linear-gradient(90deg,#00E5FF,#FF3DCB);width:var(--w);box-shadow:0 0 10px #00E5FF}
.act{display:flex;gap:12px;margin:4px 14px;justify-content:space-between}.nb{flex:1;height:62px;border-radius:20px;border:1px solid rgba(0,229,255,.35);display:flex;align-items:center;justify-content:center;background:rgba(0,229,255,.06);box-shadow:0 0 18px rgba(0,229,255,.15) inset}
.nb.red{border-color:rgba(255,92,138,.45);background:rgba(255,92,138,.08)}
''', "#05060E"))

# 3. Светлый — воздух и мягкие тени
V["3_light"] = ("Светлый", "белые карточки, мягкие тени", page(f'''
<div style="color:#1B1F27">{STATUS}
<div class="hd"><div><div class="s">Добрый день</div><div class="t">Creator 5 Pro</div></div><div class="av">{ic("bell",20,"#1B1F27")}</div></div>
<div class="card cam"><img src="cam.jpg"><div class="live">● LIVE</div></div>
<div class="card"><div class="r1"><div><div class="fn">{D["file"]}</div><div class="mt">Слой {D["layer"]}</div></div><div class="big">{D["pct"]}%</div></div>
<div class="bar"><i></i></div><div class="r2"><span>Осталось {D["left"]}</span><span>Готово в {D["eta"]}</span></div>
<div class="btns"><div class="b">{ic("pause",20,"#2F6BFF")} Пауза</div><div class="b red">{ic("stop",20,"#E5484D")} Стоп</div></div></div>
<div class="row3"><div class="tc"><span>Сопло 1</span><b>255°</b></div><div class="tc"><span>Стол</span><b>85°</b></div><div class="tc"><span>Скорость</span><b>100%</b></div></div>
</div>{nav("#E8EEFF", "#2F6BFF", "#8A93A5", "#FFFFFF")}''', '''
.hd{display:flex;justify-content:space-between;align-items:center;padding:6px 20px 14px}.t{font-size:27px;font-weight:750}.s{font-size:13px;color:#8A93A5}
.av{width:44px;height:44px;border-radius:22px;background:#fff;box-shadow:0 4px 14px rgba(20,30,60,.08);display:flex;align-items:center;justify-content:center}
.card{background:#fff;margin:0 14px 12px;border-radius:24px;padding:16px;box-shadow:0 8px 24px rgba(20,30,60,.07)}
.cam{padding:0;overflow:hidden;position:relative;height:190px}.cam img{width:100%;height:100%;object-fit:cover}.live{position:absolute;top:12px;left:12px;background:rgba(229,72,77,.92);color:#fff;font-size:11px;font-weight:700;padding:4px 9px;border-radius:9px}
.r1{display:flex;justify-content:space-between;align-items:flex-end}.fn{font-size:18px;font-weight:700}.mt{font-size:13px;color:#8A93A5;margin-top:3px}.big{font-size:40px;font-weight:800;color:#2F6BFF}
.bar{height:10px;background:#EEF1F6;border-radius:5px;margin:12px 0 8px}.bar i{display:block;height:100%;width:47%;border-radius:5px;background:linear-gradient(90deg,#2F6BFF,#7C5CFF)}
.r2{display:flex;justify-content:space-between;font-size:13px;color:#5D6575}
.btns{display:flex;gap:10px;margin-top:14px}.b{flex:1;height:48px;border-radius:15px;background:#EEF3FF;color:#2F6BFF;font-weight:650;display:flex;align-items:center;justify-content:center;gap:8px}.b.red{background:#FDEEEE;color:#E5484D}
.row3{display:flex;gap:10px;margin:0 14px}.tc{flex:1;background:#fff;border-radius:20px;padding:13px 14px;box-shadow:0 8px 24px rgba(20,30,60,.06)}.tc span{font-size:12px;color:#8A93A5}.tc b{display:block;font-size:22px;margin-top:2px}
''', "#F3F5F9"))

# 4. Ою — синий с золотом, казахский орнамент
def horn(x, y, s, flip=False):
    t = f'translate({x},{y}) scale({s}{",-" + str(s) if flip else ""})'
    return f'<path transform="{t}" d="M0 0V-6 M0 -6C0 -12 7 -14 9 -9C11 -4 6 -2 5 -5 M0 -6C0 -12 -7 -14 -9 -9C-11 -4 -6 -2 -5 -5" fill="none" stroke="#D4A84A" stroke-width="1.6" stroke-linecap="round"/>'
band = '<svg width="390" height="26" viewBox="0 0 390 26">' + "".join(horn(15 + i * 26, 22 if i % 2 == 0 else 4, 1.0, i % 2 == 1) for i in range(15)) + '<path d="M0 1H390M0 25H390" stroke="#D4A84A" stroke-width="1"/></svg>'
spokes = "".join(f'<line x1="{110+52*math.cos(a):.1f}" y1="{110+52*math.sin(a):.1f}" x2="{110+70*math.cos(a):.1f}" y2="{110+70*math.sin(a):.1f}" stroke="#D4A84A" stroke-opacity=".35" stroke-width="1.5"/>' for a in [k*math.pi/8 for k in range(16)])
V["4_oyu"] = ("Ою", "синий с золотом, казахский орнамент, кольцо-шаңырақ", page(f'''
<div style="color:#F4EBD6">{STATUS}
<div class="hd"><div class="t">Creator 5 Pro</div><div class="s">Шеберхана · печать идёт</div></div>
{band}
<div class="card hero">{ring(220, 12, "#F0CC74", "#B8862E", "rgba(212,168,74,.15)", inner=spokes + f'<text x="110" y="116" text-anchor="middle" font-family="DejaVu Serif" font-size="46" font-weight="700" fill="#F4EBD6">{D["pct"]}%</text><text x="110" y="140" text-anchor="middle" font-size="12.5" fill="#C9B88F">осталось {D["left"]}</text>')}
<div class="fn">«{D["file"].replace('.gcode','')}»</div><div class="mt">Слой {D["layer"]} · закончит в {D["eta"]}</div>
<div class="btns"><div class="b">{ic("pause",20,"#F4EBD6")} Пауза</div><div class="b gold">{ic("stop",20,"#0B1E3F")} Стоп</div></div></div>
<div class="row3"><div class="tc"><b>255°</b><span>сопло · PETG</span></div><div class="tc"><b>85°</b><span>стол</span></div><div class="tc"><b>32°</b><span>камера</span></div></div>
</div>{nav("rgba(212,168,74,.16)", "#F0CC74", "#7F8BA6", "#081633")}''', '''
body{background:linear-gradient(180deg,#0E2752 0%,#0A1B3B 60%,#081633 100%)}
.hd{padding:4px 20px 10px}.t{font-family:"DejaVu Serif";font-size:27px;font-weight:700;color:#F4EBD6}.s{font-size:13px;color:#C9B88F;margin-top:3px}
.card{background:rgba(255,255,255,.04);border:1px solid rgba(212,168,74,.28);margin:12px 14px 12px;border-radius:24px;padding:16px}.hero{display:flex;flex-direction:column;align-items:center}
.fn{font-family:"DejaVu Serif";font-size:20px;margin-top:8px}.mt{font-size:13px;color:#C9B88F;margin-top:4px}
.btns{display:flex;gap:10px;width:100%;margin-top:14px}.b{flex:1;height:50px;border-radius:16px;border:1px solid rgba(212,168,74,.45);display:flex;align-items:center;justify-content:center;gap:8px;font-weight:600}
.b.gold{background:linear-gradient(180deg,#F0CC74,#C9973B);color:#0B1E3F;border:none}
.row3{display:flex;gap:10px;margin:0 14px}.tc{flex:1;border:1px solid rgba(212,168,74,.22);border-radius:18px;padding:12px 14px;background:rgba(255,255,255,.03)}.tc b{display:block;font-size:22px;color:#F0CC74}.tc span{font-size:12px;color:#AFA184}
''', "#0A1B3B"))

# 5. Плитки (bento) — панель приборов
V["5_bento"] = ("Плитки", "панель из плиток разного размера, оранжевый акцент", page(f'''
<div style="color:#F2F2F2">{STATUS}
<div class="hd"><div class="t">Creator 5 Pro</div><div class="dot"></div></div>
<div class="g">
<div class="tile p2">{ring(150, 12, "#FF8A2A", "#FFC24A", "#2A2622", inner=f'<text x="75" y="84" text-anchor="middle" font-size="36" font-weight="800" fill="#fff">{D["pct"]}%</text>')}<div class="lbl">{D["file"]}</div><div class="sm">−{D["left"]} · до {D["eta"]}</div></div>
<div class="tile cam"><img src="cam.jpg"><span>КАМЕРА</span></div>
<div class="tile"><span class="k">СОПЛО 1</span><b>255°</b><span class="u">PETG</span></div>
<div class="tile"><span class="k">СТОЛ</span><b>85°</b><span class="u">PEI</span></div>
<div class="tile btn">{ic("pause",26,"#fff")}<span>Пауза</span></div>
<div class="tile btn red">{ic("stop",26,"#fff")}<span>Стоп</span></div>
<div class="tile w2"><span class="k">СЛОЙ</span><b>{D["layer"]}</b><div class="mini"><i></i></div></div>
<div class="tile w2"><span class="k">СКОРОСТЬ</span><div class="sp"><i>Тихо</i><i class="on">Норма</i><i>Быстро</i><i>Авто</i></div></div>
</div></div>{nav("#2A2622", "#FF9A3D", "#7C766F", "#121110")}''', '''
.hd{display:flex;justify-content:space-between;align-items:center;padding:6px 18px 12px}.t{font-size:26px;font-weight:800}.dot{width:12px;height:12px;border-radius:6px;background:#46B36A;box-shadow:0 0 0 5px rgba(70,179,106,.18)}
.g{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:0 14px}
.tile{background:#1C1A18;border-radius:22px;padding:14px;position:relative;overflow:hidden}
.p2{grid-row:span 2;display:flex;flex-direction:column;align-items:center;justify-content:center}.lbl{font-size:14.5px;font-weight:700;margin-top:6px;text-align:center}.sm{font-size:12px;color:#A39C94;margin-top:2px}
.cam{padding:0;height:120px}.cam img{width:100%;height:100%;object-fit:cover}.cam span{position:absolute;left:12px;bottom:10px;font-size:11px;font-weight:700;letter-spacing:1px}
.k{font-size:10.5px;letter-spacing:1px;color:#A39C94;font-weight:700}.tile b{display:block;font-size:26px;font-weight:800;margin:4px 0 2px}.u{font-size:12px;color:#FF9A3D}
.btn{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;background:#2A2622;font-weight:700;height:92px}.btn.red{background:#5A2420}
.w2{grid-column:span 2}.mini{height:8px;background:#2A2622;border-radius:4px;margin-top:6px}.mini i{display:block;height:100%;width:43%;border-radius:4px;background:linear-gradient(90deg,#FF8A2A,#FFC24A)}
.sp{display:flex;gap:6px;margin-top:8px}.sp i{flex:1;font-style:normal;text-align:center;padding:9px 0;border-radius:12px;background:#2A2622;font-size:12.5px;color:#C9C2BA}.sp .on{background:#FF8A2A;color:#1C1A18;font-weight:800}
''', "#0F0E0D"))

# 6. Камера на весь экран
V["6_camera"] = ("Камера", "живая картинка на весь экран, управление в нижней шторке", page(f'''
<img class="bgimg" src="cam.jpg"><div class="shade"></div>
<div style="color:#fff;position:relative">{STATUS}
<div class="top"><div class="chip">● Печатает · {D["file"]}</div></div>
<div class="center"><div class="pc">{D["pct"]}<small>%</small></div><div class="sub">осталось {D["left"]} · до {D["eta"]}</div></div>
</div>
<div class="sheet"><div class="grab"></div>
<div class="bar"><i></i></div><div class="r2"><span>Слой {D["layer"]}</span><span>Скорость {D["speed"]}</span></div>
<div class="row3"><div class="tc"><b>255°</b><span>Сопло 1</span></div><div class="tc"><b>85°</b><span>Стол</span></div><div class="tc"><b>32°</b><span>Камера</span></div></div>
<div class="acts"><div class="a">{ic("light",22,"#1B1F27")}</div><div class="a main">{ic("pause",24,"#fff")} Пауза</div><div class="a red">{ic("stop",22,"#E5484D")}</div></div>
</div>{nav("#EEF1F6", "#1B1F27", "#9097A3", "#FFFFFF")}''', '''
.bgimg{position:absolute;top:0;left:0;width:390px;height:520px;object-fit:cover;transform:scale(1.35);transform-origin:50% 55%}
.shade{position:absolute;top:0;left:0;width:390px;height:520px;background:linear-gradient(180deg,rgba(0,0,0,.55) 0%,rgba(0,0,0,0) 30%,rgba(0,0,0,0) 60%,rgba(0,0,0,.45) 100%)}
.top{padding:6px 16px}.chip{display:inline-block;background:rgba(0,0,0,.45);backdrop-filter:blur(8px);padding:8px 13px;border-radius:14px;font-size:13px;font-weight:600}
.center{position:absolute;top:300px;left:0;right:0;text-align:center}.pc{font-size:76px;font-weight:800;letter-spacing:-2px;text-shadow:0 4px 24px rgba(0,0,0,.5)}.pc small{font-size:34px}.sub{font-size:14px;opacity:.9;margin-top:-4px}
.sheet{position:absolute;left:0;right:0;top:470px;bottom:78px;background:#fff;border-radius:28px 28px 0 0;padding:10px 18px;color:#1B1F27}
.grab{width:40px;height:5px;border-radius:3px;background:#D7DBE2;margin:0 auto 14px}
.bar{height:8px;background:#EEF1F6;border-radius:4px}.bar i{display:block;height:100%;width:47%;border-radius:4px;background:#1B1F27}
.r2{display:flex;justify-content:space-between;font-size:12.5px;color:#6B7280;margin:8px 0 12px}
.row3{display:flex;gap:10px}.tc{flex:1;background:#F4F6F9;border-radius:16px;padding:10px 12px}.tc b{display:block;font-size:20px}.tc span{font-size:11.5px;color:#6B7280}
.acts{display:flex;gap:10px;margin-top:14px}.a{width:56px;height:52px;border-radius:16px;background:#F4F6F9;display:flex;align-items:center;justify-content:center}.a.main{flex:1;background:#1B1F27;color:#fff;gap:8px;font-weight:700}.a.red{background:#FDEEEE}
''', "#000"))

for k, (name, sub, html) in V.items():
    open(os.path.join(HERE, k + ".html"), "w").write(html)
open(os.path.join(HERE, "list.txt"), "w").write("\n".join(f"{k}|{n}|{s}" for k, (n, s, _) in V.items()))
print(len(V), "макетов")
