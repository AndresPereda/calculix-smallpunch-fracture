import os
import subprocess, sys
import os
subprocess.run(['python3', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flat_test.py'), 'node', '1000.'], stdout=subprocess.DEVNULL)
D = os.environ.get('WORK_DIR', 'work') + '/flattest'
coord = {}; tot = 0.0; mode = None; last = None
with open(D + '/f.frd', errors='replace') as f:
    inn = False
    for line in f:
        if line.startswith('    2C'): inn = True; continue
        if inn and line.startswith(' -1'):
            coord[int(line[3:13])] = (float(line[13:25]), float(line[25:37])); continue
        if inn and line.startswith(' -3'): inn = False; continue
        if line.startswith(' -4  '):
            mode = line[5:13].strip(); tot = 0.0; continue
        if mode == 'FORC' and line.startswith(' -1'):
            n = int(line[3:13])
            if coord[n][1] > 0.5: tot += float(line[13 + 12:13 + 24])
        if line.startswith(' -3') and mode == 'FORC': last = tot; mode = None
print('frd FORC sum over punch nodes (last increment): %.6g ; .dat total was 1.5625e-2' % last)
