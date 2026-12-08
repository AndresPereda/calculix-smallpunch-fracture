#!/usr/bin/env python3
"""Revolve the axisymmetric P91 small punch input (CAX8R) into a quarter 3D model (C3D20R, C3D15 on the axis).
Same mesh in the r-y section, same materials, damage zone, contact and step.  x = r cos(t), y = axis,
z = -r sin(t), t = 0..90 deg.  usage: rev3d.py in2d.inp out3d.inp sectors freq"""
import math
import os
import re
import sys

src, out, NS, FREQ = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
text = open(src).read()
lines = text.split('\n')

nodes2, elems2, nsets, surfs = {}, {}, {}, {}
elset_of = {}
mode = None
for line in lines:
    if line.startswith('**'):
        continue
    if line.startswith('*'):
        u = line.upper().replace(' ', '')
        mode = None
        if u.startswith('*NODE,NSET=NALL'):
            mode = ('node',)
        elif u.startswith('*ELEMENT'):
            mode = ('elem', re.search(r'ELSET=(\w+)', u).group(1))
        elif u.startswith('*NSET'):
            name = re.search(r'NSET=(\w+)', u).group(1)
            nsets[name] = []
            mode = ('nset', name)
        elif u.startswith('*SURFACE,'):
            name = re.search(r'NAME=(\w+)', u).group(1)
            surfs[name] = []
            mode = ('surf', name)
        continue
    if not mode:
        continue
    p = [x.strip() for x in line.split(',') if x.strip()]
    if not p:
        continue
    if mode[0] == 'node':
        nodes2[int(p[0])] = (float(p[1]), float(p[2]))
    elif mode[0] == 'elem':
        elems2[int(p[0])] = [int(x) for x in p[1:]]
        elset_of[int(p[0])] = mode[1]
    elif mode[0] == 'nset':
        nsets[mode[1]] += [int(x) for x in p]
    elif mode[0] == 'surf':
        surfs[mode[1]].append((int(p[0]), p[1]))

nodes3, coords3 = {}, []
DT = 0.5 * math.pi / (2 * NS)          # half sector


def nid(n, k):
    r, y = nodes2[n]
    if abs(r) < 1e-9:
        k = 0
    key = (n, k)
    if key not in nodes3:
        nodes3[key] = len(coords3) + 1
        t = k * DT
        x, z = r * math.cos(t), -r * math.sin(t)
        coords3.append((x if abs(x) > 1e-12 else 0.0, y, z if abs(z) > 1e-12 else 0.0))
    return nodes3[key]


hexes, wedges, kind = {}, {}, {}
for e, q in elems2.items():
    on = [abs(nodes2[n][0]) < 1e-9 for n in q[:4]]
    q1, q2, q3, q4, q5, q6, q7, q8 = q
    for j in range(NS):
        a, m, b = 2 * j, 2 * j + 1, 2 * j + 2          # t0, mid, t1
        e3 = (e - 1) * NS + j + 1
        if not any(on):
            kind[e] = 'hex'
            hexes[e3] = (e, [nid(n, b) for n in (q1, q2, q3, q4)] + [nid(n, a) for n in (q1, q2, q3, q4)]
                         + [nid(n, b) for n in (q5, q6, q7, q8)] + [nid(n, a) for n in (q5, q6, q7, q8)]
                         + [nid(n, m) for n in (q1, q2, q3, q4)])
        elif on == [True, False, False, True]:         # sample element on the axis
            kind[e] = 'axis'
            wedges[e3] = (e, [nid(q1, 0), nid(q2, a), nid(q2, b), nid(q4, 0), nid(q3, a), nid(q3, b),
                              nid(q5, a), nid(q2, m), nid(q5, b), nid(q7, a), nid(q3, m), nid(q7, b),
                              nid(q8, 0), nid(q6, a), nid(q6, b)])
        elif on == [True, True, False, False]:         # punch tip element on the axis
            kind[e] = 'tip'
            wedges[e3] = (e, [nid(q2, 0), nid(q3, a), nid(q3, b), nid(q1, 0), nid(q4, a), nid(q4, b),
                              nid(q6, a), nid(q3, m), nid(q6, b), nid(q8, a), nid(q4, m), nid(q8, b),
                              nid(q5, 0), nid(q7, a), nid(q7, b)])
        else:
            sys.exit('element %d touches the axis in an unexpected way' % e)

FACE = {'hex': {'S1': 'S3', 'S2': 'S4', 'S3': 'S5', 'S4': 'S6'}, 'axis': {'S1': 'S1', 'S3': 'S2'}, 'tip': {'S2': 'S1'}}


def expand_e(e):
    return [(e - 1) * NS + j + 1 for j in range(NS)]


keys_of = {}
for (n, k), i in nodes3.items():
    keys_of.setdefault(n, []).append((k, i))
set3 = {name: sorted(i for n in set(l) for _, i in keys_of[n]) for name, l in nsets.items()}
sample_nodes2 = {n for e, q in elems2.items() if elset_of[e] == 'ESAMPLE' for n in q}
sym0 = sorted(i for (n, k), i in nodes3.items() if n in sample_nodes2 and k == 0 and abs(nodes2[n][0]) > 1e-9)
sym90 = sorted(i for (n, k), i in nodes3.items() if n in sample_nodes2 and k == 2 * NS)


def ids(f, head, lst, per=10):
    f.write(head + '\n')
    for k in range(0, len(lst), per):
        f.write(', '.join(map(str, lst[k:k + per])) + ',\n')


# materials, element sets, sections, contact: copied from the 2D file with element numbers expanded
body = lines[lines.index(next(l for l in lines if l.startswith('*MATERIAL'))):lines.index(next(l for l in lines if l.startswith('*STEP')))]
amp = next((i for i, l in enumerate(body) if l.startswith('*AMPLITUDE')), None)
step_start = lines.index(next(l for l in lines if l.startswith('*STEP')))
step = lines[step_start:lines.index(next(l for l in lines if l.startswith('*BOUNDARY') and lines.index(l) > step_start))]
travel = None
for i, l in enumerate(lines):
    if l.startswith('NPUNCH, 2, 2,'):
        travel = float(l.split(',')[3])

with open(out, 'w') as f:
    f.write('** quarter 3D version of %s, %d sectors\n*NODE, NSET=NALL\n' % (os.path.basename(os.path.dirname(os.path.abspath(src))), NS))
    for i, (x, y, z) in enumerate(coords3, 1):
        f.write('%d, %.9g, %.9g, %.9g\n' % (i, x, y, z))
    for etype, elems, n1 in (('C3D20R', hexes, 10), ('C3D15', wedges, 10)):
        for name in ('ESAMPLE', 'EPUNCH', 'EDIE'):
            sel = [(e3, c) for e3, (e, c) in sorted(elems.items()) if elset_of[e] == name]
            if not sel:
                continue
            # CalculiX 2.23 only reserves 9 integration points under *DYNAMIC when C3D15 are present, and the
            # C3D20R mass matrix needs 27 (segfault).  The die is fully fixed, so declaring it C3D20 changes
            # nothing in the result and makes the program reserve 27.
            f.write('*ELEMENT, TYPE=%s, ELSET=%s\n' % ('C3D20' if name == 'EDIE' else etype, name))
            for e3, c in sel:
                f.write('%d, %s,\n%s\n' % (e3, ', '.join(map(str, c[:n1])), ', '.join(map(str, c[n1:]))))
    for name, l in set3.items():
        ids(f, '*NSET, NSET=%s' % name, l)
    ids(f, '*NSET, NSET=NSYM0', sym0)
    ids(f, '*NSET, NSET=NSYM90', sym90)
    for name, l in surfs.items():
        f.write('*SURFACE, NAME=%s, TYPE=ELEMENT\n' % name)
        for e, face in l:
            for e3 in expand_e(e):
                f.write('%d, %s\n' % (e3, FACE[kind[e]][face]))
    i = 0
    while i < len(body):
        line = body[i]
        if line.startswith('*ELSET'):
            f.write(line + '\n')
            i += 1
            old = []
            while i < len(body) and not body[i].startswith('*'):
                old += [int(x) for x in body[i].split(',') if x.strip()]
                i += 1
            ids(f, '** expanded', [e3 for e in old for e3 in expand_e(e)])
            continue
        f.write(line + '\n')
        i += 1
    f.write('\n'.join(step) + '\n')
    f.write('*BOUNDARY\nNAXIS, 1, 1, 0.\nNAXIS, 3, 3, 0.\nNSYM0, 3, 3, 0.\nNSYM90, 1, 1, 0.\n'
            'NCLAMP, 1, 3, 0.\nNDIE, 1, 3, 0.\nNPUNCH, 1, 1, 0.\nNPUNCH, 3, 3, 0.\n')
    f.write('*BOUNDARY, AMPLITUDE=RAMP\nNPUNCH, 2, 2, %g\n' % travel)
    f.write('*NODE PRINT, NSET=NPUNCH, TOTALS=ONLY, FREQUENCY=%d\nRF\n' % FREQ)
    f.write('*NODE FILE, FREQUENCY=%d\nU\n*EL FILE, FREQUENCY=%d\nS, PEEQ, DUCT\n*END STEP\n' % (FREQ, FREQ))

print('3D: %d nodes, %d C3D20R, %d C3D15 (sample elements %d)'
      % (len(coords3), len(hexes), len(wedges), NS * sum(1 for e in elems2 if elset_of[e] == 'ESAMPLE')))
