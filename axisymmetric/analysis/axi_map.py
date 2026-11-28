import sys, csv, os
# Summary map of deleted elements per layer from deleted_elements.csv ; usage axi_map.py name [rmax]
# also draws an ASCII map using the real element layers (read from axi.inp).
D = os.environ.get('RUNS_DIR', 'runs') + '/axi-' + sys.argv[1]
rmax = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
nodes = {}; elems = {}; cur = None; curset = None
for line in open(D + '/axi.inp'):
    s = line.strip()
    if not s: continue
    if s.startswith('*'):
        cur = s.split(',')[0].upper(); curset = None
        if cur == '*ELEMENT':
            for p in s.split(','):
                if p.strip().upper().startswith('ELSET='): curset = p.split('=')[1].strip()
        continue
    if cur == '*NODE':
        t = s.split(','); nodes[int(t[0])] = (float(t[1]), float(t[2]))
    elif cur == '*ELEMENT' and curset == 'ELSET_SAMPLE':
        t = [int(x) for x in s.split(',') if x.strip()]; elems[t[0]] = t[1:5]
cent = {}
for e, n in elems.items():
    c = [nodes[k] for k in n]
    cent[e] = (round(sum(p[0] for p in c) / 4, 4), round(sum(p[1] for p in c) / 4, 4), c[1][0] - c[0][0], c[3][1] - c[0][1])
ys = sorted({v[1] for v in cent.values()})
rows = list(csv.DictReader(open(D + '/deleted_elements.csv')))
dele = {int(r['element']) for r in rows}
print('deleted elements:', len(dele), 'of', len(elems))
# per layer: list r ranges of deleted elements
for y in reversed(ys):
    rr = sorted(cent[e][0] for e in dele if e in cent and cent[e][1] == y)
    if not rr: continue
    # compress into contiguous runs (element size ~ width)
    print('y=%.3f : %d deleted, r from %.3f to %.3f' % (y, len(rr), rr[0], rr[-1]))
# ASCII map, one char per element column up to rmax, columns = distinct r centroids
rcols = sorted({v[0] for v in cent.values() if v[0] <= rmax})
print('ASCII (columns = element columns r=%.3f..%.3f, %d cols; rows top=punch side):' % (rcols[0], rcols[-1], len(rcols)))
col = {r: i for i, r in enumerate(rcols)}
for y in reversed(ys):
    line = ['.'] * len(rcols)
    for e in dele:
        if e in cent and cent[e][1] == y and cent[e][0] in col: line[col[cent[e][0]]] = '#'
    print(''.join(line))
