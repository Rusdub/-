import re,sys
r=[]
for l in open(sys.argv[1],errors='ignore'):
    m=re.match(r'слой (\d+) z ([\d.]+): (\d+) мм² (\{.*?\})',l)
    if m: r.append((int(m[3]),int(m[1]),float(m[2]),m[4]))
print(sorted(set(r))[:int(sys.argv[2])])
