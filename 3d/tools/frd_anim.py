#!/usr/bin/env python3
"""Small PrePoMax-friendly .frd files from a huge CalculiX .frd (sample + punch only, dies dropped).

  frd_anim.py <run_dir> <out_dir> --anim T0 T1 N [--single t1 t2 ...]

--anim   : ONE multi-frame file with N frames between step times T0..T1 (full mesh, no deletions applied:
           use only for times before the first element deletion, otherwise deleted elements would
           appear as stretched 'ghost' elements).
--single : one file per time, with the elements deleted before that time removed.
"""
import re, sys, os

args = sys.argv[1:]
rundir, outdir = args[0], args[1]
anim = []; singles = []
i = 2
while i < len(args):
    if args[i] == '--anim':
        t0, t1, n = float(args[i + 1]), float(args[i + 2]), int(args[i + 3])
        anim = [t0 + (t1 - t0) * k / (n - 1) for k in range(n)]; i += 4
    elif args[i] == '--animlist':
        i += 1
        while i < len(args) and not args[i].startswith('--'):
            anim.append(float(args[i])); i += 1
    elif args[i] == '--single':
        i += 1
        while i < len(args) and not args[i].startswith('--'):
            singles.append(float(args[i])); i += 1
    else:
        raise SystemExit('bad arg ' + args[i])
singles.sort(); anim.sort()
os.makedirs(outdir, exist_ok=True)
STEP1 = 1.0
KEEP = ('DISP', 'STRESS', 'PE', 'DUCT')

# ---- elements of sample and punch from the input deck ----
keep_ids = set(); cur = None; inel = False
for line in open(os.path.join(rundir, 'single.inp'), errors='replace'):
    s = line.strip()
    if s.startswith('*'):
        inel = False
        if s.upper().startswith('*ELEMENT'):
            m = re.search(r'ELSET=([A-Za-z_0-9]+)', s, re.I)
            inel = bool(m) and m.group(1).upper() in ('ELSET_SAMPLE', 'ELSET_PUNCH')
        continue
    if inel and s:
        keep_ids.add(int(s.split(',')[0]))
print('sample+punch elements:', len(keep_ids))

# ---- deletion events ----
events = []; t = 0.0
for line in open(os.path.join(rundir, 'run.log'), errors='replace'):
    if 'actual step time=' in line:
        m = re.search(r'actual step time=\s*([0-9.eE+-]+)', line)
        if m: t = float(m.group(1))
    elif 'DBG_ELEMENT_DELETED' in line:
        events.append((t, int(re.search(r'elem=\s*(\d+)', line.replace('\x00', '')).group(1))))

# ---- mesh ----
frd = open(os.path.join(rundir, 'single.frd'), errors='replace')
head = []; nodelines = {}; elements = []; mode = 'head'; elhead = None
for line in frd:
    if mode == 'head':
        if line.startswith('    2C'):
            nhead = line; mode = 'nodes'
        else:
            head.append(line)
    elif mode == 'nodes':
        if line.startswith(' -1'): nodelines[int(line[3:13])] = line
        elif line.startswith(' -3'): mode = 'pre_el'
    elif mode == 'pre_el':
        if line.startswith('    3C'): elhead = line; mode = 'el'
    elif mode == 'el':
        if line.startswith(' -1'):
            cur = [int(line[3:13]), [line]]; elements.append(cur)
        elif line.startswith(' -2'): cur[1].append(line)
        elif line.startswith(' -3'): break
elements = [e for e in elements if e[0] in keep_ids]
print('kept elements:', len(elements))
elnodes = {}
for eid, lines in elements:
    ns = []
    for l in lines[1:]:
        ns += [int(x) for x in l.split()[1:]]
    elnodes[eid] = ns

def fmt_count(line, start, n):
    m = re.search(r'\d+', line[start:])
    a, b = start + m.start(), start + m.end()
    return line[:a] + str(n).rjust(b - a) + line[b:]

def mesh_lines(dead):
    els = [e for e in elements if e[0] not in dead]
    nodes = sorted({n for e in els for n in elnodes[e[0]]})
    out = list(head)
    out.append(fmt_count(nhead, 6, len(nodes)))
    out += [nodelines[n] for n in nodes]
    out.append(' -3\n')
    out.append(fmt_count(elhead, 6, len(els)))
    for e in els: out += e[1]
    out.append(' -3\n')
    return out, set(nodes), len(els)

# ---- stream results ----
pending_anim = list(anim); pending_single = list(singles)
anim_fo = None; anim_nodes = None
written = []
frame_t = None; buf = None; dests = None; pstep = None; hdr = None; blk_keep = False

def flush_frame():
    global buf, dests
    if buf is None: return
    T, lines_by_dest = frame_t, buf
    if 'anim' in dests:
        global anim_fo, anim_nodes
        if anim_fo is None:
            ml, anim_nodes, ne = mesh_lines(set())
            anim_fo = open(os.path.join(outdir, 'animation.frd'), 'w')
            anim_fo.writelines(ml)
        # like CalculiX itself: results only for nodes that still belong to live elements, so that PrePoMax
        # hides the deleted elements (it does not draw elements with missing nodal results)
        dead_a = {e for (te, e) in events if te < T - 1e-12}
        live_nodes = {n for e in elements if e[0] not in dead_a for n in elnodes[e[0]]}
        anim_fo.writelines(frame_lines(buf_raw, live_nodes))
    if 'single' in dests:
        dead = {e for (te, e) in events if te < T - 1e-12}
        ml, nset, ne = mesh_lines(dead)
        path = os.path.join(outdir, 'frame_t%.5f.frd' % T)
        with open(path, 'w') as fo:
            fo.writelines(ml); fo.writelines(frame_lines(buf_raw, nset)); fo.write(' 9999\n')
        written.append((path, T, len(dead), ne))
        print('wrote', path, 'deleted', len(dead), 'elements', ne, flush=True)
    buf = None

def frame_lines(raw, nset):
    """raw = list of (pstep, hdr, [lines]) per block -> filtered lines with updated node counts."""
    out = []
    for ps, h, lines in raw:
        if ps and not out: out.append(ps)
        cnt = 0; body = []
        for l in lines:
            if l.startswith(' -1'):
                if int(l[3:13]) in nset:
                    body.append(l); cnt += 1
            else:
                body.append(l)
        out.append(fmt_count(h, 24, cnt))
        out += body
    return out

buf_raw = None
for line in frd:
    if '1PSTEP' in line[:12]:
        pstep = line; continue
    if line.startswith('  100CL'):
        hdr = line; blk_keep = False
        try: T = float(line[12:24]) - STEP1
        except ValueError: continue
        if T < 0: continue
        if frame_t is None or abs(T - frame_t) > 1e-14:
            # previous frame ends
            if buf is not None:
                flush_frame()
            frame_t = T
            dests = set()
            if pending_anim and T >= pending_anim[0] - 1e-12:
                dests.add('anim')
                while pending_anim and T >= pending_anim[0] - 1e-12: pending_anim.pop(0)
            if pending_single and T >= pending_single[0] - 1e-12:
                dests.add('single')
                while pending_single and T >= pending_single[0] - 1e-12: pending_single.pop(0)
            if dests:
                buf = True; buf_raw = []; first_block = True
            else:
                buf = None
                if not pending_anim and not pending_single: break
        continue
    if buf is None: continue
    if line.startswith(' -4  '):
        blk_keep = line[5:13].strip() in KEEP
        if blk_keep:
            buf_raw.append((pstep if first_block else None, hdr, [line]))
            first_block = False
        continue
    if blk_keep:
        buf_raw[-1][2].append(line)
if buf is not None: flush_frame()
if anim_fo:
    anim_fo.write(' 9999\n'); anim_fo.close()
print('done. singles:', len(written), 'anim frames requested:', len(anim))
