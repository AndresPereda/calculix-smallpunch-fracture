#!/usr/bin/env python3
"""Axisymmetric (CAX8R) small-punch model for CalculiX.
x = radius, y = axial direction (CalculiX axis of revolution is y).
Sample: r in [0,3], y in [0,0.46]; clamp ring r>=1.95.  Punch: hemispherical tip R=1.19 as a thin
rigid-like strip with prescribed displacement.  Usage: axi2d.py out.inp [options as key=value]."""
import math, sys

opts = dict(dr=0.03, nz=12, rfine=2.1, hmax=0.15, grow=1.12, tclamp=1.95, thick=0.46, gap=0.9584,
            R=1.19, rslave=1.3, cstiff=1000.0, period=0.1, stroke=3.0, nthe=60, strip=0.15,
            ncyl=30, cyl_len=1.0, beta=0.0, alpha=0.05, minc=1e-12, maxinc=0.00047, field=True,
            dens_gdl=1.906e-7, dens_steel=7.93e-9, freq=2, face=2, nostatic=False, static2=False, hht=-0.05, slaveface=False, egdl=100.0, ig=0, full=False)
for a in sys.argv[2:]:
    k, v = a.split('=')
    opts[k] = type(opts[k])(float(v)) if not isinstance(opts[k], bool) else v.lower() in ('1', 'true', 'yes')
out = sys.argv[1]
O = opts

# ---------------- sample grid ----------------
rs = [0.0]
while rs[-1] < O['rfine'] - 1e-9:
    rs.append(round(rs[-1] + O['dr'], 10))
h = O['dr']
while rs[-1] < 3.0 - 1e-9:
    h = min(h * O['grow'], O['hmax'])
    rs.append(round(min(rs[-1] + h, 3.0), 10))
# merge a too small last interval
if rs[-1] - rs[-2] < 0.4 * O['dr']:
    rs.pop(-2)
nr = len(rs) - 1
nz = O['nz']
zs = [O['thick'] * j / nz for j in range(nz + 1)]

nodes = {}      # key (x,y) rounded -> id
coords = []     # list of (id,x,y)


def nid(x, y):
    key = (round(x, 9), round(y, 9))
    if key not in nodes:
        nodes[key] = len(coords) + 1
        coords.append((len(coords) + 1, x, y))
    return nodes[key]


samp_elems = []
for i in range(nr):
    for j in range(nz):
        x0, x1 = rs[i], rs[i + 1]
        y0, y1 = zs[j], zs[j + 1]
        xm, ym = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        n = [nid(x0, y0), nid(x1, y0), nid(x1, y1), nid(x0, y1),
             nid(xm, y0), nid(x1, ym), nid(xm, y1), nid(x0, ym)]
        samp_elems.append(n)
n_sample_nodes = len(coords)
sample_ids = set(range(1, n_sample_nodes + 1))

# ---------------- punch strip ----------------
R = O['R']; t = O['strip']
yc = O['thick'] + O['gap'] + R           # sphere centre height (tip at thick+gap)
punch_elems = []
nth = O['nthe']
for k in range(nth):
    th0 = 0.5 * math.pi * k / nth
    th1 = 0.5 * math.pi * (k + 1) / nth
    thm = 0.5 * (th0 + th1)
    def P(rho, th):
        return rho * math.sin(th), yc - rho * math.cos(th)
    A = nid(*P(R - t, th0)); B = nid(*P(R, th0)); C = nid(*P(R, th1)); D = nid(*P(R - t, th1))
    m5 = nid(*P(R - 0.5 * t, th0))
    m6 = nid(*P(R, thm))
    m7 = nid(*P(R - 0.5 * t, th1))
    m8 = nid(*P(R - t, thm))
    punch_elems.append([A, B, C, D, m5, m6, m7, m8])
ncy = O['ncyl']; L = O['cyl_len']
for k in range(ncy):
    y0 = yc + L * k / ncy
    y1 = yc + L * (k + 1) / ncy
    ym = 0.5 * (y0 + y1)
    A = nid(R - t, y0); B = nid(R, y0); C = nid(R, y1); D = nid(R - t, y1)
    m5 = nid(R - 0.5 * t, y0); m6 = nid(R, ym); m7 = nid(R - 0.5 * t, y1); m8 = nid(R - t, ym)
    punch_elems.append([A, B, C, D, m5, m6, m7, m8])
punch_ids = set(range(n_sample_nodes + 1, len(coords) + 1))

# ---------------- sets ----------------
axis_nodes = [i for i, x, y in coords if abs(x) < 1e-12]
clamp_nodes = [i for i, x, y in coords if i in sample_ids and x >= O['tclamp'] - 1e-9]
top_slave = [i for i, x, y in coords if i in sample_ids and abs(y - O['thick']) < 1e-9 and x <= O['rslave'] + 1e-9]
punch_nodes = sorted(punch_ids)


def wr_ids(f, ids, per=10):
    ids = list(ids)
    for k in range(0, len(ids), per):
        f.write(', '.join(str(x) for x in ids[k:k + per]) + (',' if k + per < len(ids) else '') + '\n')


with open(out, 'w') as f:
    f.write('*NODE\n')
    for i, x, y in coords:
        f.write('%d, %.9g, %.9g, 0.\n' % (i, x, y))
    f.write('*ELEMENT, TYPE=%s, ELSET=ELSET_SAMPLE\n' % ('CAX8' if O['full'] else 'CAX8R'))
    for e, n in enumerate(samp_elems, 1):
        f.write('%d, %s\n' % (e, ', '.join(str(x) for x in n)))
    base = len(samp_elems)
    f.write('*ELEMENT, TYPE=CAX8R, ELSET=ELSET_PUNCH\n')
    for e, n in enumerate(punch_elems, base + 1):
        f.write('%d, %s\n' % (e, ', '.join(str(x) for x in n)))
    f.write('*NSET, NSET=NSET_AXIS\n'); wr_ids(f, axis_nodes)
    f.write('*NSET, NSET=NSET_CLAMP\n'); wr_ids(f, clamp_nodes)
    f.write('*NSET, NSET=NSET_TOPSLAVE\n'); wr_ids(f, top_slave)
    f.write('*NSET, NSET=NSET_PUNCH\n'); wr_ids(f, punch_nodes)
    f.write('*SURFACE, NAME=SURF_PUNCH_MASTER, TYPE=ELEMENT\n')
    for e in range(base + 1, base + len(punch_elems) + 1):
        f.write('%d, S%d\n' % (e, O['face']))
    if O['slaveface']:
        f.write('*SURFACE, NAME=SURF_SAMPLE_TOP, TYPE=ELEMENT\n')
        for i in range(nr):
            if rs[i + 1] <= O['rslave'] + 1e-9:
                f.write('%d, S3\n' % (i * nz + nz))
    else:
        f.write('*SURFACE, NAME=SURF_SAMPLE_TOP, TYPE=NODE\nNSET_TOPSLAVE\n')
    f.write('**\n** Materials\n**\n')
    f.write('*MATERIAL, NAME=AceroinoxidableAISI304\n*DENSITY\n%.3E\n*ELASTIC\n193000, 0.3\n' % O['dens_steel'])
    f.write('*MATERIAL, NAME=GDLELATLT1200W\n*DEPVAR\n15\n*DENSITY\n%.3E\n*ELASTIC\n%g, 0.3\n*PLASTIC\n'
            '10, 0\n14, 0.05\n18, 0.15\n22, 0.3\n26, 0.6\n30, 1\n*DAMAGE INITIATION, CRITERION=RICETRACEY\n0.30, 1.0\n'
            % (O['dens_gdl'], O['egdl']))
    f.write('*SOLID SECTION, ELSET=ELSET_PUNCH, MATERIAL=AceroinoxidableAISI304\n')
    f.write('*SOLID SECTION, ELSET=ELSET_SAMPLE, MATERIAL=GDLELATLT1200W\n')
    f.write('**\n** Contact\n**\n*SURFACE INTERACTION, NAME=SURFACE_INTERACTION-1\n')
    f.write('*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR\n%g.,0.\n' % O['cstiff'] if float(O['cstiff']).is_integer()
            else '*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR\n%g,0.\n' % O['cstiff'])
    f.write('*CONTACT PAIR, INTERACTION=SURFACE_INTERACTION-1, TYPE=NODE TO SURFACE\n')
    f.write('SURF_SAMPLE_TOP, SURF_PUNCH_MASTER\n')
    # step 1: static, everything held
    fq = O['freq']
    if not O['nostatic']:
        f.write('**\n** Step 1\n**\n*STEP, NLGEOM, INC=200\n*STATIC, SOLVER=SPOOLES\n0.02, 1, 1E-06, 0.25\n')
        f.write('*CONTROLS, PARAMETERS=TIMEINCREMENTATION\n,20,,100,30,,,100\n')
        f.write('*BOUNDARY, OP=NEW\nNSET_AXIS, 1, 1, 0\nNSET_CLAMP, 1, 2, 0\nNSET_PUNCH, 1, 2, 0\n')
        f.write('*NODE FILE, FREQUENCY=%d\nRF, U\n*EL FILE, FREQUENCY=%d\nS, E, PEEQ, NOE, DUCT, ENER\n'
                '*CONTACT FILE, FREQUENCY=%d\nCDIS, CSTR\n*END STEP\n' % (fq, fq, fq))
    # step 2: dynamic punch descent
    if O['static2']:
        f.write('*STEP, NLGEOM, INC=100000\n*STATIC, SOLVER=SPOOLES\n%g, %g, %g, %g\n'
                % (0.002, O['period'], O['minc'], O['maxinc']))
    else:
        f.write('*STEP, NLGEOM, INC=100000\n*DYNAMIC, SOLVER=SPOOLES, ALPHA=%g\n%g, %g, %g, %g\n'
                % (O['hht'], O['maxinc'] / 10.0, O['period'], O['minc'], O['maxinc']))
    f.write('*CONTROLS, PARAMETERS=TIMEINCREMENTATION\n,,,20,30,%s,,100\n' % ('' if O['ig'] <= 0 else str(O['ig'])))
    if O['field']:
        f.write('*CONTROLS, PARAMETERS=FIELD\n0.02, 0.05\n')
    if not O['static2']:
        f.write('*DAMPING, ALPHA=%g, BETA=%g\n' % (O['alpha'], O['beta']))
    f.write('*AMPLITUDE, NAME=RAMP1\n0., 0., %g, 1.\n' % O['period'])
    f.write('*BOUNDARY, OP=NEW, AMPLITUDE=RAMP1\nNSET_AXIS, 1, 1, 0\nNSET_CLAMP, 1, 2, 0\nNSET_PUNCH, 1, 1, 0\n'
            'NSET_PUNCH, 2, 2, %g\n' % (-O['stroke']))
    f.write('*NODE FILE, FREQUENCY=%d\nRF, U\n*EL FILE, FREQUENCY=%d\nS, E, PEEQ, NOE, DUCT, ENER\n'
            '*CONTACT FILE, FREQUENCY=%d\nCDIS, CSTR\n*END STEP\n' % (fq, fq, fq))

print('sample: nr=%d nz=%d elements=%d nodes=%d ; punch elements=%d ; slave nodes=%d ; clamp nodes=%d ; axis nodes=%d'
      % (nr, nz, len(samp_elems), n_sample_nodes, len(punch_elems), len(top_slave), len(clamp_nodes), len(axis_nodes)))
print('r grid: first %s ... last %s ; clamp radius index %s' % (rs[:3], rs[-3:], [r for r in rs if abs(r - O['tclamp']) < 1e-6]))
print('punch tip y = %.4f ; sphere centre yc = %.4f ; sample top y = %.4f' % (O['thick'] + O['gap'], yc, O['thick']))
