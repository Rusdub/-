#!/usr/bin/env python3
"""Обёртка движка для шлёпанца: приложение вызывает её вместо CuraEngine, она дописывает настройки только этих файлов.
TPU: подача не больше 3,5 мм³/с, обдув 30 %, мосты выключены (6 мм/с, обдув 100 % и очень долгий расчёт), шов на пятке, опоры — отдельные детали.
NABOR=c2,c3,c4,o1,o2,o3 — какие детали и в каком порядке отдал Shlep.java."""
import os, sys
ENG = '/home/user/slicer_src/build_linux/CuraEngine'; E = os.environ.get; LH = float(E('LH', .24)); KOR = float(E('KORPUS', 7)); GUS = float(E('GUSTO', 10)); Q = float(E('PODACHA', 3.45)); N = E('NABOR', 'c1').split(',')
v = lambda w: round(Q / (w * LH), 1); pl = lambda p, w=.45: dict(infill_sparse_density=p, infill_line_distance=round(w * 100 / p, 3))
B = dict(layer_height=LH, layer_height_0=.25, infill_sparse_thickness=LH, bridge_settings_enabled='false', wall_line_count=2, wall_line_width=.42, wall_line_width_0=.42, wall_line_width_x=.42, top_layers=3, bottom_layers=2, initial_bottom_layers=4, top_thickness=3 * LH, bottom_thickness=2 * LH,
         infill_pattern='gyroid', infill_line_width=.45, zig_zaggify_infill='true', infill_wall_line_count=0, extra_infill_lines_to_support_skins='none', meshfix_maximum_resolution=.35, meshfix_maximum_deviation=.04, **pl(KOR),
         speed_print=v(.45), speed_infill=v(.45), speed_wall=30, speed_wall_0=28, speed_wall_x=v(.45), speed_wall_0_roofing=28, speed_wall_x_roofing=30, speed_wall_0_flooring=28, speed_wall_x_flooring=30, speed_topbottom=v(.42), speed_roofing=30, speed_flooring=30, speed_prime_tower=v(.42),
         speed_layer_0=20, speed_print_layer_0=20, speed_slowdown_layers=2,
         cool_fan_enabled='true', cool_fan_speed=30, cool_fan_speed_min=30, cool_fan_speed_max=45, cool_fan_speed_0=0, cool_fan_full_layer=4, cool_min_layer_time=10, cool_min_layer_time_fan_speed_max=14,
         z_seam_type='back', z_seam_relative='false', z_seam_x=float(E('SHOVX', 250)), z_seam_y=float(E('SHOVY', 6)), prime_tower_min_volume=18)
OP = dict(wall_line_count=1, top_layers=0, bottom_layers=0, initial_bottom_layers=0, top_thickness=0, bottom_thickness=0, speed_wall=v(.45), speed_wall_0=v(.45))
PO = {'c1': dict(initial_bottom_layers=1, **pl(GUS)), 'den': dict(infill_mesh='true', infill_mesh_order=1, wall_line_count=0, top_layers=0, bottom_layers=0, initial_bottom_layers=0, infill_pattern='gyroid', **pl(10)), 'o1': dict(OP, **pl(11)), 'o2': dict(OP, **pl(6)), 'o3': dict(OP, **pl(9))}
s = lambda d: [x for k, q in d.items() for x in ('-s', '%s=%s' % (k, q))]
a = sys.argv[1:]; o = []; i = 0
while i < len(a):
    if a[i] == '-j': o += a[i:i + 2] + s(B); i += 2
    elif a[i] == '-l': o += a[i:i + 2] + s(PO.get(N[int(os.path.basename(a[i + 1])[4:-4])], {})); i += 2
    else: o.append(a[i]); i += 1
os.execv(ENG, [ENG] + o)
