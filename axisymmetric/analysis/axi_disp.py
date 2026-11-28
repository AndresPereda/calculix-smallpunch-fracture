import sys, os
D = os.environ.get('RUNS_DIR', 'runs') + '/axi-' + sys.argv[1]
tsel = float(sys.argv[2]); ysel = float(sys.argv[3])
coord = {}; tcur = None; mode = None; out = []
with open(D + '/axi.frd', errors='replace') as f:
    inn = False
    for line in f:
        if line.startswith('    2C'): inn = True; continue
        if inn and line.startswith(' -1'):
            coord[int(line[3:13])] = (float(line[13:25]), float(line[25:37])); continue
        if inn and line.startswith(' -3'): inn = False; continue
        if line.startswith('  100CL'):
            tcur = float(line[12:24]) - 1.0; mode = None; continue
        if line.startswith(' -4  '):
            nm = line[5:13].strip()
            mode = nm if (tcur is not None and abs(tcur - tsel) < 2e-4) else None
            continue
        if mode == 'DISP' and line.startswith(' -1'):
            n = int(line[3:13]); c = coord[n]
            if abs(c[1] - ysel) < 1e-6 and c[0] < 3.01:
                v = [float(line[13 + 12 * k:25 + 12 * k]) for k in range(3)]
                out.append((c[0], v[0], v[1]))
for k, (r, ux, uy) in enumerate(sorted(out)):
    if k % 4 == 0 or 1.85 < r < 2.05:
        print('r=%.3f ux=%.4g uy=%.4g' % (r, ux, uy))
