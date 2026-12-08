#!/usr/bin/env python3
"""Picture of the broken 3D quarter model of the P91 small punch test (deleted elements removed).
usage: plot_3d_broken.py job3d.inp job3d.frd job3d.log out.png [punch_travel_mm]
The quarter is mirrored by symmetry. Colour: equivalent plastic strain. Needs numpy and matplotlib."""
import re
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

inp, frd, log, out = sys.argv[1:5]
travel = float(sys.argv[5]) if len(sys.argv) > 5 else 1.88
target = travel / 2.1                                   # the punch travels 2.1 mm over a step time of 1

# mesh of the sample
nodes, elems = {}, {}
mode, buf = None, []
for line in open(inp):
    if line.startswith('**'):
        continue
    if line.startswith('*'):
        u = line.upper().replace(' ', '')
        mode, buf = None, []
        if u.startswith('*NODE,NSET=NALL'):
            mode = 'node'
        elif u.startswith('*ELEMENT') and 'ELSET=ESAMPLE' in u:
            mode = 20 if 'C3D20' in u else 15
        continue
    p = [x for x in line.strip().split(',') if x.strip()]
    if mode == 'node' and p:
        nodes[int(p[0])] = np.array([float(x) for x in p[1:4]])
    elif mode in (15, 20):
        buf += [int(x) for x in p]
        if len(buf) == mode + 1:
            elems[buf[0]] = buf[1:]
            buf = []

# deleted elements up to the chosen instant (the log is in time order)
deleted, time = {}, 0.0
for line in open(log, errors='ignore'):
    if 'actual total time=' in line:
        time = float(line.split('=')[1])
    m = re.search(r'element deleted: elem=\s*(\d+)', line)
    if m:
        deleted.setdefault(int(m.group(1)), time)

# result frame closest to the chosen instant
times = []
for line in open(frd, errors='ignore'):
    if line.startswith('  100CL'):
        t = float(line[12:24])
        if not times or t != times[-1]:
            times.append(t)
tf = min(times, key=lambda t: abs(t - target))
disp, peeq, field, t = {}, {}, None, None
for line in open(frd, errors='ignore'):
    if line.startswith('  100CL'):
        t, field = float(line[12:24]), None
    elif t == tf and line.startswith(' -4'):
        field = line.split()[1]
    elif line.startswith(' -3'):
        field = None
    elif t == tf and field in ('DISP', 'PE') and line.startswith(' -1'):
        n = int(line[3:13])
        if field == 'DISP':
            disp[n] = np.array([float(line[13 + 12 * i:25 + 12 * i]) for i in range(3)])
        else:
            peeq[n] = float(line[13:25])
gone = {e for e, when in deleted.items() if when <= tf + 1e-9}
print('frame at step time %.5f (punch %.3f mm), deleted sample elements %d' % (tf, 2.1 * tf, len(gone & set(elems))))

# outer faces of the remaining elements: (corner nodes, mid nodes)
F20 = [((0, 1, 2, 3), (8, 9, 10, 11)), ((4, 5, 6, 7), (12, 13, 14, 15)), ((0, 1, 5, 4), (8, 17, 12, 16)),
       ((1, 2, 6, 5), (9, 18, 13, 17)), ((2, 3, 7, 6), (10, 19, 14, 18)), ((3, 0, 4, 7), (11, 16, 15, 19))]
F15 = [((0, 1, 2), (6, 7, 8)), ((3, 4, 5), (9, 10, 11)), ((0, 1, 4, 3), (6, 13, 9, 12)),
       ((1, 2, 5, 4), (7, 14, 10, 13)), ((2, 0, 3, 5), (8, 12, 11, 14))]
faces = {}
for e, c in elems.items():
    if e in gone:
        continue
    for corners, mids in (F20 if len(c) == 20 else F15):
        a, b = [c[i] for i in corners], [c[i] for i in mids]
        key = frozenset(a)
        faces[key] = None if key in faces else (a, b)
faces = [f for f in faces.values() if f]
TURN = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])   # side away from the punch upwards


def surface(mirrors, drop_planes):
    """triangles (xyz, strain) and element edges of the mirrored model"""
    tris, edges = [], []
    for a, b in faces:
        ref = np.array([nodes[n] for n in a])
        if any(np.all(np.abs(ref[:, k]) < 1e-7) for k in drop_planes):
            continue                                    # symmetry plane that ends up inside the body
        ring = [n for pair in zip(a, b) for n in pair]
        p = np.array([TURN @ (nodes[n] + disp.get(n, 0.0)) for n in ring])
        s = np.array([peeq.get(n, 0.0) for n in ring])
        if len(a) == 4:
            split = [(7, 0, 1), (1, 2, 3), (3, 4, 5), (5, 6, 7), (7, 1, 3), (7, 3, 5)]
        else:
            split = [(5, 0, 1), (1, 2, 3), (3, 4, 5), (1, 3, 5)]
        for sx, sy in mirrors:
            q = p * np.array([sx, sy, 1.0])
            tris += [(q[list(i)], s[list(i)]) for i in split]
            edges += [(q[i], q[(i + 1) % len(q)]) for i in range(len(q))]
    return tris, edges


def render(tris, edges, az, el, vmax, width=1600):
    az, el = np.radians(az), np.radians(el)
    d = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    right = np.array([-np.sin(az), np.cos(az), 0.0])
    view = np.array([right, np.cross(d, right), d])
    allp = np.concatenate([t[0] for t in tris]) @ view.T
    lo, hi = allp[:, :2].min(0), allp[:, :2].max(0)
    k = (width - 20) / (hi[0] - lo[0])
    height = int((hi[1] - lo[1]) * k) + 20
    img = np.ones((height, width, 3))
    zbuf = np.full((height, width), -np.inf)
    cmap = plt.get_cmap('turbo')
    light = view.T @ np.array([-0.35, 0.5, 0.8])
    light /= np.linalg.norm(light)

    def screen(p):
        v = p @ view.T
        return np.column_stack(((v[:, 0] - lo[0]) * k + 10, height - 10 - (v[:, 1] - lo[1]) * k)), v[:, 2]

    for p, s in tris:
        xy, z = screen(p)
        x0, y0 = np.floor(xy.min(0)).astype(int)
        x1, y1 = np.ceil(xy.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, width - 1), min(y1, height - 1)
        (ax, ay), (bx, by), (cx, cy) = xy
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9 or x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        w2 = 1.0 - w0 - w1
        depth = w0 * z[0] + w1 * z[1] + w2 * z[2]
        win = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6) & (depth > zbuf[gy, gx])
        if not win.any():
            continue
        normal = np.cross(p[1] - p[0], p[2] - p[0])
        shade = 0.45 + 0.55 * abs(normal @ light) / (np.linalg.norm(normal) + 1e-30)
        val = (w0 * s[0] + w1 * s[1] + w2 * s[2])[win] / vmax
        img[gy[win], gx[win]] = cmap(np.clip(val, 0, 1))[:, :3] * shade
        zbuf[gy[win], gx[win]] = depth[win]
    for p0, p1 in edges:
        xy, z = screen(np.array([p0, p1]))
        n = int(np.abs(xy[1] - xy[0]).max()) + 2
        f = np.linspace(0, 1, n)[:, None]
        pt = np.rint(xy[0] + f * (xy[1] - xy[0])).astype(int)
        depth = z[0] + f[:, 0] * (z[1] - z[0])
        ok = (pt[:, 0] >= 0) & (pt[:, 0] < width) & (pt[:, 1] >= 0) & (pt[:, 1] < height)
        pt, depth = pt[ok], depth[ok]
        seen = depth >= zbuf[pt[:, 1], pt[:, 0]] - 0.012
        img[pt[seen, 1], pt[seen, 0]] *= 0.6
    return img


full = surface([(1, 1), (-1, 1), (1, -1), (-1, -1)], drop_planes=(0, 2))
half = surface([(1, 1), (-1, 1)], drop_planes=(0,))
vmax = np.ceil(10 * np.percentile([v for _, s in full[0] for v in s], 99.5)) / 10
a = render(*full, az=62, el=38, vmax=vmax)
b = render(*half, az=90, el=8, vmax=vmax)

ha, hb = a.shape[0] / a.shape[1], b.shape[0] / b.shape[1]
fig = plt.figure(figsize=(11, 11 * (ha + hb) + 2.0))
H = fig.get_figheight()
for img, h, bottom, title in ((a, ha, 11 * hb + 1.35, 'Whole disc, seen from the side away from the punch'),
                              (b, hb, 1.05, 'Cut through the axis')):
    ax = fig.add_axes([0.02, bottom / H, 0.96, 11 * 0.96 * h / H])
    ax.imshow(img, interpolation='antialiased')
    ax.set_title(title, fontsize=12)
    ax.axis('off')
bar = fig.colorbar(matplotlib.cm.ScalarMappable(matplotlib.colors.Normalize(0, vmax), 'turbo'),
                   cax=fig.add_axes([0.25, 0.55 / H, 0.5, 0.16 / H]), orientation='horizontal')
bar.set_label('equivalent plastic strain')
fig.suptitle('P91 small punch, 0.5 mm disc, 3D model after fracture (punch travel %.2f mm)\n'
             'Quarter model mirrored by symmetry; the crack is the set of deleted elements' % (2.1 * tf),
             fontsize=13, y=1 - 0.1 / H)
fig.savefig(out, dpi=140)
print('saved', out)
