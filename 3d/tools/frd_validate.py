import sys, re
p = sys.argv[1]
nn = ne = 0; mode = None; blocks = []; cur = None; times = []; badhdr = 0
with open(p, errors='replace') as f:
    for line in f:
        if line.startswith('    2C'): nn_decl = int(re.search(r'\d+', line[6:]).group()); mode = 'n'; cnt = 0; continue
        if line.startswith('    3C'): ne_decl = int(re.search(r'\d+', line[6:]).group()); mode = 'e'; cnt_e = 0; continue
        if mode == 'n':
            if line.startswith(' -1'): cnt += 1
            elif line.startswith(' -3'): nn = cnt; mode = None
            continue
        if mode == 'e':
            if line.startswith(' -1'): cnt_e += 1
            elif line.startswith(' -3'): ne = cnt_e; mode = None
            continue
        if line.startswith('  100CL'):
            hdr_n = int(line[24:37]); t = float(line[12:24]); hdr = line; continue
        if line.startswith(' -4  '):
            cur = [line[5:13].strip(), hdr_n, 0, t]; blocks.append(cur); continue
        if line.startswith(' -1') and cur is not None: cur[2] += 1
bad = [b for b in blocks if b[1] != b[2]]
print(p.split('/')[-1], 'nodes decl/actual', nn_decl, nn, 'elements decl/actual', ne_decl, ne, 'blocks', len(blocks),
      'frames', len({b[3] for b in blocks}), 'bad blocks', len(bad), 'ends with 9999:', open(p, 'rb').read()[-8:].strip().endswith(b'9999'))
if bad: print(bad[:3])
