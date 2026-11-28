import os, subprocess, shutil, sys, math
D = os.environ.get('WORK_DIR', 'work') + '/flattest'
os.makedirs(D, exist_ok=True)
NR, NZ = 10, 5
H = 0.5; RR = 1.0; GAP = 0.001; HP = 0.2
mode = sys.argv[1] if len(sys.argv) > 1 else 'node'
nodes = {}; coords = []
def nid(x, y):
    k = (round(x, 9), round(y, 9))
    if k not in nodes:
        nodes[k] = len(coords) + 1; coords.append((len(coords) + 1, x, y))
    return nodes[k]
def quad(x0, x1, y0, y1):
    xm, ym = .5 * (x0 + x1), .5 * (y0 + y1)
    return [nid(x0, y0), nid(x1, y0), nid(x1, y1), nid(x0, y1), nid(xm, y0), nid(x1, ym), nid(xm, y1), nid(x0, ym)]
blk = []
for i in range(NR):
    for j in range(NZ):
        blk.append(quad(RR * i / NR, RR * (i + 1) / NR, H * j / NZ, H * (j + 1) / NZ))
nb = len(coords)
pun = []
for i in range(NR):
    pun.append(quad(RR * i / NR, RR * (i + 1) / NR, H + GAP, H + GAP + HP))
top = [n for n, x, y in coords if n <= nb and abs(y - H) < 1e-9]
axis = [n for n, x, y in coords if abs(x) < 1e-12]
bot = [n for n, x, y in coords if n <= nb and abs(y) < 1e-12]
pn = [n for n, x, y in coords if n > nb]
o = '*NODE\n' + ''.join('%d,%.9g,%.9g,0.\n' % c for c in coords)
o += '*ELEMENT, TYPE=CAX8R, ELSET=EB\n' + ''.join('%d,%s\n' % (k + 1, ','.join(map(str, e))) for k, e in enumerate(blk))
o += '*ELEMENT, TYPE=CAX8R, ELSET=EP\n' + ''.join('%d,%s\n' % (k + 1 + len(blk), ','.join(map(str, e))) for k, e in enumerate(pun))
def ns(name, ids):
    ids = list(ids)
    return '*NSET, NSET=%s\n%s\n' % (name, '\n'.join(','.join(map(str, ids[k:k + 10])) for k in range(0, len(ids), 10)))
o += ns('AX', axis) + ns('BOT', bot) + ns('TOP', top) + ns('PN', pn)
if mode == 'node':
    o += '*SURFACE, NAME=SL, TYPE=NODE\nTOP\n'
else:
    o += '*SURFACE, NAME=SL, TYPE=ELEMENT\n' + ''.join('%d, S3\n' % (i * NZ + NZ) for i in range(NR))
o += '*SURFACE, NAME=MA, TYPE=ELEMENT\n' + ''.join('%d, S1\n' % (len(blk) + 1 + i) for i in range(NR))
o += '*MATERIAL, NAME=B\n*ELASTIC\n100,0.\n*MATERIAL, NAME=P\n*ELASTIC\n193000,0.\n'
o += '*SOLID SECTION, ELSET=EB, MATERIAL=B\n*SOLID SECTION, ELSET=EP, MATERIAL=P\n'
o += '*SURFACE INTERACTION, NAME=SI\n*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR\n%s,0.\n' % (sys.argv[2] if len(sys.argv) > 2 else '1000.')
o += '*CONTACT PAIR, INTERACTION=SI, TYPE=NODE TO SURFACE\nSL, MA\n'
o += '*STEP, NLGEOM\n*STATIC\n0.1,1,1e-8,0.1\n*BOUNDARY\nAX,1,1,0\nBOT,2,2,0\nPN,1,1,0\nPN,2,2,-0.006\n'
o += '*NODE FILE\nRF\n*NODE PRINT, NSET=PN, TOTALS=ONLY\nRF\n*NODE PRINT, NSET=BOT, TOTALS=ONLY\nRF\n*END STEP\n'
open(D + '/f.inp', 'w').write(o)
shutil.copy(os.environ.get('CCX', 'ccx_2.23_WSL'), D + '/ccx')
subprocess.run(['./ccx', 'f'], cwd=D, stdout=open(D + '/f.log', 'w'), stderr=subprocess.STDOUT)
print(open(D + '/f.dat').read())
print('expected full-revolution F ~ 2.6 N (p=0.83 MPa x pi); sector would show F/180 = 0.0145')
