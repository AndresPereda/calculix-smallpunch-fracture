#!/usr/bin/env python3
"""Punch force curve from a CalculiX .dat of the P91 models.
usage: force_from_dat.py job.dat out.csv factor      (factor 180 for the 2D 2-degree sector, 4 for the 3D quarter)
The punch travels 2.1 mm over a step time of 1."""
import sys

dat, out, factor = sys.argv[1], sys.argv[2], float(sys.argv[3])
rows, t = [(0.0, 0.0)], None
for line in open(dat):
    if 'total force' in line:
        t = float(line.split('time')[1])
        continue
    p = line.split()
    if t is not None and len(p) == 3:
        rows.append((2.1 * t, factor * abs(float(p[1])) / 1000))
        t = None
with open(out, 'w') as f:
    f.write('punch_displacement_mm,force_kN\n')
    for row in rows:
        f.write('%.5f,%.5f\n' % row)
