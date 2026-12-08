#!/usr/bin/env python3
"""Rebuild the two figures and the u90 table from the CSV files in data/."""
import csv
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

here = os.path.dirname(os.path.abspath(__file__))


def load(name):
    with open(os.path.join(here, 'data', name)) as f:
        return [(float(a), float(b)) for a, b in list(csv.reader(f))[1:]]


def u90(c, sustained=False):
    """Displacement where the force has fallen to 90 % of the maximum: first time, or for good."""
    k = max(range(len(c)), key=lambda i: c[i][1])
    lim = 0.9 * c[k][1]
    idx = None
    if sustained:
        idx = max(i for i in range(len(c)) if c[i][1] > lim)
    else:
        idx = next((i for i in range(k, len(c) - 1) if c[i + 1][1] <= lim), None)
    if idx is None or idx + 1 >= len(c):
        (a, fa), (b, fb) = c[-2], c[-1]          # data end just above 90 %: extrapolate
        return b + (b - a) * (fb - lim) / (fa - fb)
    (a, fa), (b, fb) = c[idx], c[idx + 1]
    return a + (b - a) * (fa - lim) / (fa - fb)


fig, ax = plt.subplots(2, 3, figsize=(13, 7.5))
for a, h in zip(ax.flat, (0.2, 0.3, 0.5, 0.7, 0.8, 1.0)):
    e, m = load('experiment_h%.1f.csv' % h), load('model2d_h%.1f.csv' % h)
    a.plot(*zip(*m), color='tab:blue', lw=1.4, label='model')
    a.plot(*zip(*e), 'o', color='black', ms=3.2, label='experiment')
    a.set_title('%.1f mm (%s)' % (h, 'calibration' if h == 0.5 else 'prediction'))
    a.set_xlim(0, 2.1)
    a.set_ylim(0, 1.25 * max(f for _, f in e))
    a.grid(alpha=.3)
    print('h=%.1f  u90 experiment %.3f | model first %.3f (%+.1f %%) | model for good %.3f (%+.1f %%)'
          % (h, u90(e), u90(m), 100 * (u90(m) / u90(e) - 1), u90(m, True), 100 * (u90(m, True) / u90(e) - 1)))
for a in ax[1]:
    a.set_xlabel('punch displacement (mm)')
for a in ax[:, 0]:
    a.set_ylabel('force (kN)')
ax[0, 0].legend(loc='upper left')
fig.suptitle('P91 small punch test: experiment (Gulcimen Cakan et al. 2017) vs CalculiX with element deletion')
plt.tight_layout()
plt.savefig(os.path.join(here, 'p91_six_thicknesses.png'), dpi=115)

e, m2, m3 = load('experiment_h0.5.csv'), load('model2d_h0.5.csv'), load('model3d_h0.5.csv')
fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
for a, lim in zip(ax, ((0, 2.1, 0, 2.2), (1.5, 2.1, 0.4, 2.1))):
    a.plot(*zip(*m2), color='tab:blue', lw=1.4, label='2D model')
    a.plot(*zip(*m3), color='tab:red', lw=1.4, ls='--', label='3D model (quarter)')
    a.plot(*zip(*e), 'o', color='black', ms=4, label='experiment')
    a.set_xlim(*lim[:2])
    a.set_ylim(*lim[2:])
    a.set_xlabel('punch displacement (mm)')
    a.grid(alpha=.3)
ax[0].set_ylabel('force (kN)')
ax[0].legend(loc='upper left')
fig.suptitle('P91, 0.5 mm disc: experiment, 2D and 3D with the same fracture constant')
plt.tight_layout()
plt.savefig(os.path.join(here, 'p91_3d_vs_2d.png'), dpi=115)
