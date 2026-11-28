"""Cross-section preview (plane y~0) of reduced frd frames: usage frd_section.py out.png frame1.frd frame2.frd ..."""
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def load(path):
    nodes = {}; els = []; disp = {}
    mode = None; blk = None
    with open(path, errors='replace') as f:
        for line in f:
            if line.startswith('    2C'): mode = 'n'; continue
            if line.startswith('    3C'): mode = 'e'; continue
            if mode == 'n':
                if line.startswith(' -1'):
                    nodes[int(line[3:13])] = (float(line[13:25]), float(line[25:37]), float(line[37:49]))
                elif line.startswith(' -3'): mode = None
                continue
            if mode == 'e':
                if line.startswith(' -1'):
                    t = line.split(); cur = [int(t[1]), int(t[4])]; els.append(cur)
                elif line.startswith(' -2'):
                    cur.extend(int(x) for x in line.split()[1:])
                elif line.startswith(' -3'): mode = None
                continue
            if line.startswith(' -4  '):
                blk = line[5:13].strip(); continue
            if blk == 'DISP' and line.startswith(' -1'):
                disp[int(line[3:13])] = (float(line[13:25]), float(line[25:37]), float(line[37:49]))
            elif line.startswith(' -3'): blk = None
    return nodes, els, disp

frames = sys.argv[2:]
fig, axs = plt.subplots(1, len(frames), figsize=(4.2 * len(frames), 4.2), squeeze=False)
for ax, p in zip(axs[0], frames):
    nodes, els, disp = load(p)
    for mat, col, sz in ((2, 'tab:blue', 3), (1, 'lightgray', 1)):
        X = []; Z = []
        for e in els:
            if e[1] != mat: continue
            ns = e[2:6]            # 4 corner nodes
            c = [(nodes[n][0] + disp.get(n, (0, 0, 0))[0], nodes[n][1] + disp.get(n, (0, 0, 0))[1], nodes[n][2] + disp.get(n, (0, 0, 0))[2]) for n in ns]
            cx = sum(a[0] for a in c) / 4; cy = sum(a[1] for a in c) / 4; cz = sum(a[2] for a in c) / 4
            if abs(cy) < (0.15 if mat == 2 else 0.25):
                X.append(cx); Z.append(cz)
        ax.scatter(X, Z, s=sz, c=col, linewidths=0)
    ax.set_aspect('equal'); ax.set_xlim(-6, 6); ax.set_ylim(24.5, 33.5)
    ax.set_title(p.split('/')[-1].replace('.frd', ''), fontsize=8); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=120); print('saved', sys.argv[1])
