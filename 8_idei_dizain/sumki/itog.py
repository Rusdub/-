"""Коротко о проверках: python3 itog.py папка_логов"""
import sys, re, os
d = sys.argv[1]; R = lambda n: open(d + '/' + n + '.log').read() if os.path.exists(d + '/' + n + '.log') else '—'
print('общая:', R('proverka')[:300].strip()); print('воздух:', R('vozduh')[-160:].strip()); print('опора:', R('opora').strip()[-160:]); print('давит:', ' | '.join(R('davit').split('\n')[:4])); print('головки:', R('golovki')[:420].strip()); print('куски:', ' | '.join(R('kuski').split('\n')[:4])); print('щели:', ' | '.join(R('shcheli').split('\n')[:5]))
r = sorted((int(m[3]), int(m[1]), float(m[2]), m[4]) for m in re.finditer(r'слой (\d+) z ([\d.]+): (\d+) мм² \{(.*?)\}', R('skleika'))); print('слабые слои:', r[:7]); s = R('spaika').split('\n'); print('спайка:', s[0], '|', s[1][:260] if len(s) > 1 else ''); print('\n'.join(q[:150] for q in s[2:12])); print('прилёт:', ' | '.join(R('prilet').split('\n')[:4]))
