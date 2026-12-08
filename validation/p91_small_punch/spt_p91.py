#!/usr/bin/env python3
"""Small punch test of P91 steel, axisymmetric model (CalculiX input generator).

Data: B. Gulcimen Cakan, C. Soyarslan, S. Bargmann, P. Haehner, "Experimental and Computational Study of
Ductile Fracture in Small Punch Tests", Materials 10 (2017) 1185, doi:10.3390/ma10101185 (open access).
Disc diameter 8 mm, hemispherical punch diameter 2.5 mm, die aperture 4 mm with 0.2 mm chamfer,
friction coefficient 0.25, E and nu from K = 175000 MPa and G = 80769 MPa, flow curve of their Table 1.
Not given in the paper and assumed here: 45 degree chamfer; the upper holder fixes the top face for
r >= rclamp.

Without rt= there is no damage (runs with unmodified CalculiX, static).  rt=eps0 switches on Rice-Tracey
damage in the elements with r <= rdam.  x = radius, y = axis.  usage: spt_p91.py out.inp [key=value ...]
"""
import math, sys

O = dict(h=0.5, dr=0.05, nz=8, rfine=2.6, rclamp=2.2, mu=0.25, travel=2.1, k=1.0e6, stick=1.0e5,
         contact='s2s', maxinc=0.005, freq=10, rdie=2.0, chamfer=0.2,
         # damage (needs the element deletion build): eps0 of the Rice-Tracey criterion, 0 = no damage
         rt=0.0, dlim=1.0, hz=0.0,
         # damage only for elements inside radius rdam: the fixed top face creates an artificial strain
         # concentration at the clamp edge.  dyn=1: implicit dynamics, density multiplied by mscale
         rdam=1.8, dyn=0, mscale=1.0, elprint=0, full=0, ig=0)
for a in sys.argv[2:]:
    key, val = a.split('=')
    O[key] = val if isinstance(O[key], str) else type(O[key])(float(val))
h, R, Rd, ch = O['h'], 1.25, O['rdie'], O['chamfer']
if O['hz'] > 0:                       # same element height for every thickness (damage depends on element size)
    O['nz'] = max(3, int(round(h / O['hz'])))

K, G = 175000.0, 80769.0
E = 9 * K * G / (3 * K + G)
nu = (3 * K - 2 * G) / (2 * (3 * K + G))


def flow(ep):
    sy0, sy1, syinf, h0, h1, m, n, e0 = 520.0, 376.0, 831.0, 123.31, 75.0, 6.14, 0.541, 0.006
    if ep <= e0:
        return sy0 + h0 * ep
    return h1 * ep + syinf - (syinf - sy1) * math.exp(-m * ep ** n)


nodes, coords = {}, []


def nid(x, y):
    key = (round(x, 8), round(y, 8))
    if key not in nodes:
        nodes[key] = len(coords) + 1
        coords.append((len(coords) + 1, x, y))
    return nodes[key]


def quad(p1, p2, p3, p4):
    """8-node quadrilateral from the corners, counter-clockwise."""
    mid = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return [nid(*p) for p in (p1, p2, p3, p4, mid(p1, p2), mid(p2, p3), mid(p3, p4), mid(p4, p1))]


# ---- specimen ----
rs = [0.0]
while rs[-1] < O['rfine'] - 1e-9:
    rs.append(round(rs[-1] + O['dr'], 8))
step = O['dr']
while rs[-1] < 4.0 - 1e-9:
    step = min(step * 1.25, 0.3)
    rs.append(round(min(rs[-1] + step, 4.0), 8))
if rs[-1] - rs[-2] < 0.4 * O['dr']:
    rs.pop(-2)
nz = O['nz']
zs = [h * j / nz for j in range(nz + 1)]
sample, top_faces, bottom_faces, inner = [], [], [], []
for i in range(len(rs) - 1):
    for j in range(nz):
        sample.append(quad((rs[i], zs[j]), (rs[i + 1], zs[j]), (rs[i + 1], zs[j + 1]), (rs[i], zs[j + 1])))
        e = len(sample)
        if O['rt'] > 0 and rs[i + 1] <= O['rdam'] + 1e-9:
            inner.append(e)
        if j == nz - 1 and rs[i + 1] <= 2.0 + 1e-9:
            top_faces.append(e)
        if j == 0 and 1e-9 < rs[i + 1] and rs[i] >= 1.4 - 1e-9 and rs[i + 1] <= 3.2:
            bottom_faces.append(e)
ns = len(coords)

# ---- punch: thin rigid shell, spherical tip plus a short cylinder ----
t, yc = 0.2, h + R
punch = []
nth = 60
for k in range(nth):
    a0, a1 = 0.5 * math.pi * k / nth, 0.5 * math.pi * (k + 1) / nth
    P = lambda rho, a: (rho * math.sin(a), yc - rho * math.cos(a))
    am = (a0 + a1) / 2
    n = [nid(*P(R - t, a0)), nid(*P(R, a0)), nid(*P(R, a1)), nid(*P(R - t, a1)),
         nid(*P(R - t / 2, a0)), nid(*P(R, am)), nid(*P(R - t / 2, a1)), nid(*P(R - t, am))]
    punch.append(n)
npunch_last = len(coords)

# ---- lower die: thin rigid shell along the profile hole wall - chamfer - flat face ----
poly = [(Rd, -1.0), (Rd, -ch), (Rd + ch, 0.0), (4.2, 0.0)]
pts = []
for (a, b) in zip(poly, poly[1:]):
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    n = max(2, int(math.ceil(length / 0.05)))
    for k in range(n):
        pts.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n))
pts.append(poly[-1])
off = []
for i, p in enumerate(pts):
    a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    off.append((p[0] + 0.02 * dy / L, p[1] - 0.02 * dx / L))  # thin: avoids inverted elements at the corners
die = [quad(off[i], off[i + 1], pts[i + 1], pts[i]) for i in range(len(pts) - 1)]

allel = sample + punch + die
sample_nodes = set(range(1, ns + 1))
punch_nodes = sorted({n for e in punch for n in e})
die_nodes = sorted({n for e in die for n in e})
axis = [i for i, x, y in coords if i in sample_nodes and abs(x) < 1e-9]
clamp = [i for i, x, y in coords if i in sample_nodes
         and ((abs(y - h) < 1e-8 and x >= O['rclamp'] - 1e-8) or x >= 4.0 - 1e-8)]


def ids(f, name, lst):
    f.write('*NSET, NSET=%s\n' % name)
    for k in range(0, len(lst), 10):
        f.write(', '.join(map(str, lst[k:k + 10])) + ',\n')


with open(sys.argv[1], 'w') as f:
    f.write('** P91 small punch test, h = %g mm, axisymmetric CAX8R, units mm, N, MPa\n*NODE, NSET=NALL\n' % h)
    for i, x, y in coords:
        f.write('%d, %.9g, %.9g, 0.\n' % (i, x, y))
    first = 1
    for name, block in (('SAMPLE', sample), ('PUNCH', punch), ('DIE', die)):
        f.write('*ELEMENT, TYPE=%s, ELSET=E%s\n' % ('CAX8' if O['full'] and name == 'SAMPLE' else 'CAX8R', name))
        for k, e in enumerate(block):
            f.write('%d, %s\n' % (first + k, ', '.join(map(str, e))))
        first += len(block)
    ids(f, 'NAXIS', axis)
    ids(f, 'NCLAMP', clamp)
    ids(f, 'NPUNCH', punch_nodes)
    ids(f, 'NDIE', die_nodes)
    n_s, n_p = len(sample), len(punch)
    for name, lst, face in (('S_TOP', top_faces, 'S3'), ('S_BOTTOM', bottom_faces, 'S1'),
                            ('M_PUNCH', list(range(n_s + 1, n_s + n_p + 1)), 'S2'),
                            ('M_DIE', list(range(n_s + n_p + 1, len(allel) + 1)), 'S3')):
        f.write('*SURFACE, NAME=%s, TYPE=ELEMENT\n' % name)
        for e in lst:
            f.write('%d, %s\n' % (e, face))
    f.write('*MATERIAL, NAME=P91\n*ELASTIC\n%.1f, %.4f\n*PLASTIC\n' % (E, nu))
    table = [0, 0.003, 0.006, 0.008, 0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.07, 0.1, 0.13, 0.17, 0.2, 0.25,
             0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0]
    for ep in table:
        f.write('%.3f, %g\n' % (flow(ep), ep))
    rho = 7.8e-9 * O['mscale']
    if O['dyn']:
        f.write('*DENSITY\n%g\n' % rho)
    if O['rt'] > 0:
        f.write('*MATERIAL, NAME=P91D\n*ELASTIC\n%.1f, %.4f\n*PLASTIC\n' % (E, nu))
        for ep in table:
            f.write('%.3f, %g\n' % (flow(ep), ep))
        if O['dyn']:
            f.write('*DENSITY\n%g\n' % rho)
        f.write('*DAMAGE INITIATION, CRITERION=RICETRACEY\n%g, %g\n' % (O['rt'], O['dlim']))
    f.write('*MATERIAL, NAME=TOOL\n*ELASTIC\n210000, 0.3\n')
    if O['dyn']:
        f.write('*DENSITY\n%g\n' % rho)
    if inner:
        for name, lst in (('EINNER', inner), ('EOUTER', [e for e in range(1, len(sample) + 1) if e not in set(inner)])):
            f.write('*ELSET, ELSET=%s\n' % name)
            for k in range(0, len(lst), 10):
                f.write(', '.join(map(str, lst[k:k + 10])) + ',\n')
        f.write('*SOLID SECTION, ELSET=EINNER, MATERIAL=P91D\n*SOLID SECTION, ELSET=EOUTER, MATERIAL=P91\n')
    else:
        f.write('*SOLID SECTION, ELSET=ESAMPLE, MATERIAL=P91\n')
    f.write('*SOLID SECTION, ELSET=EPUNCH, MATERIAL=TOOL\n*SOLID SECTION, ELSET=EDIE, MATERIAL=TOOL\n')
    kind = 'SURFACE TO SURFACE' if O['contact'] == 's2s' else 'NODE TO SURFACE'
    f.write('*SURFACE INTERACTION, NAME=SI\n*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR\n%g, 0.\n' % O['k'])
    if O['mu'] > 0:
        f.write('*FRICTION\n%g, %g\n' % (O['mu'], O['stick']))
    for slave, master in (('S_TOP', 'M_PUNCH'), ('S_BOTTOM', 'M_DIE')):
        f.write('*CONTACT PAIR, INTERACTION=SI, TYPE=%s\n%s, %s\n' % (kind, slave, master))
    if O['dyn']:
        f.write('*AMPLITUDE, NAME=RAMP\n0., 0., 1., 1.\n*STEP, NLGEOM, INC=100000\n*DYNAMIC, SOLVER=SPOOLES, ALPHA=-0.3\n0.002, 1.0, 1e-9, %g\n' % O['maxinc'])
    else:
        f.write('*STEP, NLGEOM, INC=100000\n*STATIC, SOLVER=SPOOLES\n0.002, 1.0, 1e-9, %g\n' % O['maxinc'])
    if O['ig']:      # same increment controls as the GDL runs
        f.write('*CONTROLS, PARAMETERS=TIMEINCREMENTATION\n,,,20,30,%d,,100\n' % O['ig'])
        f.write('*CONTROLS, PARAMETERS=FIELD\n0.02, 0.05\n')
    f.write('*BOUNDARY\nNAXIS, 1, 1, 0.\nNCLAMP, 1, 2, 0.\nNDIE, 1, 2, 0.\nNPUNCH, 1, 1, 0.\n')
    f.write('*BOUNDARY%s\nNPUNCH, 2, 2, %g\n' % (', AMPLITUDE=RAMP' if O['dyn'] else '', -O['travel']))
    f.write('*NODE PRINT, NSET=NPUNCH, TOTALS=ONLY, FREQUENCY=1\nRF\n')
    if O['elprint'] and inner:
        f.write('*EL PRINT, ELSET=EINNER\nS, PEEQ\n')
    # CalculiX uses one output frequency for all cards: freq=0 gives only the force, at every increment
    if O['freq'] > 0:
        f.write('*NODE FILE, FREQUENCY=%d\nU, RF\n*EL FILE, FREQUENCY=%d\nS, PEEQ\n' % (O['freq'], O['freq']))
    f.write('*END STEP\n')
print('h=%g: specimen %d elements, punch %d, die %d, nodes %d, E=%.0f nu=%.4f' % (h, len(sample), len(punch), len(die), len(coords), E, nu))
