#!/usr/bin/env python3
"""Analysis of an axisymmetric run: python3 axi_analyze.py <name>  (reads $RUNS_DIR/axi-<name>, default runs/axi-<name>)
Outputs deleted_elements.csv, force_vs_displacement.csv (full-revolution force), analysis.txt on stdout."""
import re, os, sys, math
name = sys.argv[1]
D = os.environ.get('RUNS_DIR', 'runs') + '/axi-' + name
STROKE = 3.0
PERIOD = 0.1
for a in open(D + '/axi.inp'):
    if a.startswith('*AMPLITUDE'):
        pass
# read inp: node coords, element conn, period/stroke from the file
nodes = {}; elems = {}; cur = None; curset = None
period = None; stroke = None
lines = open(D + '/axi.inp').read().split('\n')
for i, line in enumerate(lines):
    s = line.strip()
    if not s: continue
    if s.startswith('*'):
        cur = s.split(',')[0].upper(); curset = None
        if cur == '*ELEMENT':
            for p in s.split(','):
                if p.strip().upper().startswith('ELSET='): curset = p.split('=')[1].strip()
        if cur == '*AMPLITUDE':
            t = lines[i + 1].split(','); period = float(t[2])
        continue
    if cur == '*NODE':
        t = s.split(','); nodes[int(t[0])] = (float(t[1]), float(t[2]))
    elif cur == '*ELEMENT' and curset == 'ELSET_SAMPLE':
        t = [int(x) for x in s.split(',') if x.strip()]; elems[t[0]] = t[1:9]
    elif cur == '*BOUNDARY' and s.startswith('NSET_PUNCH, 2, 2,'):
        stroke = -float(s.split(',')[3])
m = re.search(r'gap=([0-9.]+)', open(D + '/gen.txt').read()) if os.path.exists(D + '/gen.txt') else None
period = period or PERIOD; stroke = stroke or STROKE
gap = 0.9584
print('period %g stroke %g' % (period, stroke))

# 1) deletions
t = None; inc = None; dele = []; lastsum = None
with open(D + '/run.log', errors='replace') as f:
    for line in f:
        mm = re.match(r'\s*increment (\d+) attempt', line)
        if mm: inc = int(mm.group(1))
        mm = re.match(r'\s*actual step time=([0-9.eE+-]+)', line)
        if mm: t = float(mm.group(1))
        if 'DBG_ELEMENT_DELETED' in line or 'element deleted: elem=' in line:     # v1.0.0 / v1.1.0 messages
            e = int(re.search(r'elem=\s*(\d+)', line).group(1))
            dm = float(re.search(r'dam=\s*([0-9.eE+-]+)', line).group(1))
            dele.append((inc, t, e, dm))
        if 'DBG_DAMAGE_SUMMARY' in line: lastsum = line.strip()
uniq = {}
for inc_, t_, e_, d_ in dele:
    uniq.setdefault(e_, (inc_, t_, d_))   # first time deleted (repeats are re-attempts)
print('elements deleted (unique ids, incl. cut-back attempts): %d' % len(uniq))
with open(D + '/deleted_elements.csv', 'w') as fo:
    fo.write('increment,step_time,displacement_fraction,element,r_mm,y_mm,damage\n')
    for e_, (inc_, t_, d_) in sorted(uniq.items(), key=lambda kv: kv[1][1] or 0):
        c = [nodes[n] for n in elems[e_][:4]]
        r = sum(p[0] for p in c) / 4; y = sum(p[1] for p in c) / 4
        fo.write('%s,%.6f,%.4f,%d,%.3f,%.3f,%.4f\n' % (inc_, t_ or 0, (t_ or 0) / period, e_, r, y, d_))
        print('  inc %5s t %.5f frac %.4f elem %5d  r=%.3f y=%.3f dam %.3f' % (inc_, t_ or 0, (t_ or 0) / period, e_, r, y, d_))
print('last damage summary:', lastsum)

# 2) frd: classify nodes, sector angle, force & axis deflection
frd = D + '/axi.frd'
print('frd size MB: %.1f' % (os.path.getsize(frd) / 1e6))
coord = {}
with open(frd, errors='replace') as f:
    inn = False
    for line in f:
        if line.startswith('    2C'): inn = True; continue
        if inn and line.startswith(' -1'):
            coord[int(line[3:13])] = (float(line[13:25]), float(line[25:37]), float(line[37:49])); continue
        if inn and line.startswith(' -3'): break
ymin_punch = 1.0
punch3d = {n for n, c in coord.items() if c[1] > ymin_punch}
# The frd FORC of CAX models is already the full-revolution force (checked with flat_test.py/flat_frd.py:
# frd sum = 180 x the 2-degree-sector total printed in the .dat); the frd holds mid-plane nodes only.
scale = 1.0
print('punch nodes: %d ; frd FORC is already the full-revolution force' % len(punch3d))
axis_bottom = min((n for n, c in coord.items() if abs(c[0]) < 1e-9 and abs(c[1]) < 1e-9 and abs(c[2]) < 1e-9), default=1)

res = []; tcur = None; mode = None; fy = 0.0; uy = None
with open(frd, errors='replace') as f:
    for line in f:
        if line.startswith('  100CL'):
            try: tcur = float(line[12:24]) - 1.0     # step 2 time (step 1 lasts 1.0)
            except: tcur = None
            if tcur is not None and tcur < -1e-9: tcur = None
            continue
        if line.startswith(' -4  FORC'):
            mode = 'F'; fy = 0.0; continue
        if line.startswith(' -4  DISP'):
            mode = 'U'; uy = None; continue
        if line.startswith(' -4  '):
            mode = None; continue
        if mode == 'F' and line.startswith(' -1'):
            n = int(line[3:13])
            if n in punch3d: fy += float(line[13 + 12:13 + 24])
        elif mode == 'U' and line.startswith(' -1'):
            if int(line[3:13]) == axis_bottom: uy = float(line[13 + 12:13 + 24])
        elif line.startswith(' -3') and mode:
            if mode == 'F': res.append([tcur, fy * scale, None])
            elif mode == 'U' and res and res[-1][0] == tcur: res[-1][2] = uy
            else: res.append([tcur, None, uy])
            mode = None
# merge by time
byt = {}
for tt, ff, uu in res:
    d = byt.setdefault(tt, [None, None])
    if ff is not None: d[0] = ff
    if uu is not None: d[1] = uu
rows = sorted(byt.items(), key=lambda kv: kv[0] if kv[0] is not None else -1)
with open(D + '/force_vs_displacement.csv', 'w') as fo:
    fo.write('time,punch_travel_mm,punch_F_N,center_bottom_uy_mm\n')
    for tt, (ff, uu) in rows:
        if tt is None: continue
        travel = tt / period * stroke
        fo.write('%.6f,%.4f,%s,%s\n' % (tt, travel, '' if ff is None else '%.4f' % ff, '' if uu is None else '%.4f' % uu))
print('records:', len(rows))
step = max(1, len(rows) // 30)
print('  time   travel   deflection(travel-gap)   F[N]   centre_bottom_uy')
for i in range(0, len(rows), step):
    tt, (ff, uu) = rows[i]
    if tt is None: continue
    tr = tt / period * stroke
    print('  %.5f  %.3f  %.3f  %s  %s' % (tt, tr, tr - gap, ff if ff is None else '%.3f' % ff, uu if uu is None else '%.3f' % uu))
good = [(tt, ff) for tt, (ff, uu) in rows if tt is not None and ff is not None]
if good:
    pk = max(good, key=lambda r: abs(r[1]))
    print('peak |F| = %.3f N at travel %.3f mm (time %.5f)' % (abs(pk[1]), pk[0] / period * stroke, pk[0]))
    print('last: time %.5f travel %.3f F %.3f' % (good[-1][0], good[-1][0] / period * stroke, good[-1][1]))
