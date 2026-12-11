import sys, zipfile, re
# заправка принтера: 1 жёлтый/золото, 2 белый, 3 зелёный, 4 красный
MAP = {'4': '8', '8': '4', '0C': '1C', '1C': '0C'}
src, dst = sys.argv[1], sys.argv[2]
zi = zipfile.ZipFile(src); zo = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
for it in zi.infolist():
    b = zi.read(it.filename)
    if it.filename.endswith('qoshqar.model'):
        b = re.sub(rb'paint_color="([0-9A-F]+)"', lambda m: b'paint_color="' + MAP[m.group(1).decode()].encode() + b'"', b)
    if it.filename.endswith('project_settings.config'):
        b = b.replace(b'["#F4F1EA", "#E8B020", "#C62828", "#1F7A43"]', b'["#E8B020", "#F4F1EA", "#1F7A43", "#C62828"]')
    zo.writestr(it, b)
zo.close()
