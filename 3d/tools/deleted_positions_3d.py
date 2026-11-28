import math, csv, collections
V = 'v3d-b'
src = 'single.inp'
nodes = {}; cur = None; curset = None; el = {}
for line in open(src):
    s = line.strip()
    if not s or s.startswith('**'): continue
    if s.startswith('*'):
        cur = s.split(',')[0].upper(); curset = None
        if cur == '*ELEMENT':
            for p in s.split(','):
                if p.strip().upper().startswith('ELSET='): curset = p.split('=')[1].strip()
        continue
    if cur == '*NODE':
        t = s.split(','); nodes[int(t[0])] = (float(t[1]), float(t[2]), float(t[3]))
    elif cur == '*ELEMENT' and curset == 'ELSET_SAMPLE':
        t = [int(x) for x in s.split(',') if x.strip()]; el[t[0]] = t[1:5]
rows = []
for row in csv.DictReader(open('%s/deleted_elements.csv' % V)):
    e = int(row['element_compact_id'])
    if e in el:
        c = [sum(nodes[n][i] for n in el[e]) / 4 for i in range(3)]
        rows.append((float(row['displacement_fraction']), math.hypot(c[0], c[1]), c[2] - 28.3916, int(row['increment']), math.degrees(math.atan2(c[1], c[0])), e))
print('deleted sample elements:', len(rows), 'of', len(el))
with open('%s/deleted_positions.csv' % V, 'w') as f:
    f.write('displacement_fraction,r_mm,height_above_bottom_mm,increment,angle_deg,element\n')
    for r in rows: f.write('%.4f,%.3f,%.3f,%d,%.1f,%d\n' % r)
r = [x[1] for x in rows]
print('r range %.2f..%.2f mean %.2f' % (min(r), max(r), sum(r) / len(r)))
b = collections.Counter(int(x / 0.25) for x in r)
print('count by r bin(0.25mm):', {round(k * 0.25, 2): b[k] for k in sorted(b)})
inner = [x for x in rows if x[1] < 1.5]; ring = [x for x in rows if x[1] >= 1.5]
print('inner zone r<1.5:', len(inner), 'first at disp', inner[0][0] if inner else None, 'max r %.2f' % max(x[1] for x in inner))
print('ring zone r>=1.5:', len(ring), 'first at disp', ring[0][0] if ring else None, 'r range', (min(x[1] for x in ring), max(x[1] for x in ring)) if ring else None)
print('first 12 deleted (disp, r, height):', [(round(x[0], 4), round(x[1], 2), round(x[2], 2)) for x in rows[:12]])
