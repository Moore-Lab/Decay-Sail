"""Draws lab_utils/rcg/govern_simulink_edit.png: y1rds OUTS from the model file (grey) with the GOV edit (blue).
Usage: python3 draw_govern_edit.py <y1rds.mdl> <out.png>   (model: models/y1rds.mdl on main, bca687a)"""
import re, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch

MDL, OUT = sys.argv[1], sys.argv[2]
L = open(MDL).read().splitlines()
# ---- parse the OUTS system (lines 'System {' with Name "OUTS" .. its close)
i0 = next(i for i, s in enumerate(L) if s.strip() == 'Name\t\t\t"OUTS"' or re.match(r'\s*Name\s+"OUTS"$', s) and L[i-1].strip() == 'System {')
depth, i = 0, i0 - 1
blocks, lines = {}, []
stack = []
cur = None
for j in range(i0 - 1, len(L)):
    s = L[j].strip()
    if s.endswith('{'):
        stack.append((s[:-1].strip(), {}))
        continue
    if s == '}':
        kind, d = stack.pop()
        if kind == 'Block' and len(stack) == 1:
            blocks[d['Name']] = d
        elif kind == 'Line' and len(stack) == 1:
            lines.append(d)
        elif kind == 'Branch':
            stack[-1][1].setdefault('branches', []).append(d)
        if not stack:
            break
        continue
    m = re.match(r'(\w+)\s+(.*)$', s)
    if m and stack:
        k, v = m.groups()
        v = v.strip().strip('"')
        stack[-1][1][k] = v

def pos(b): return [float(x) for x in re.findall(r'-?\d+\.?\d*', blocks[b]['Position'])]
def nports(b):
    p = blocks[b].get('Ports')
    if p:
        n = [int(x) for x in re.findall(r'\d+', p)]
        return (n + [0, 0])[:2]
    t = blocks[b]['BlockType']
    return {'Inport': (0, 1), 'Outport': (1, 0), 'Ground': (0, 1), 'Constant': (0, 1), 'Switch': (3, 1)}.get(t, (1, 1))
def outp(b, k):
    x1, y1, x2, y2 = pos(b); n = nports(b)[1]
    return (x2, y1 + (k - 0.5) * (y2 - y1) / n)
def inp(b, k):
    x1, y1, x2, y2 = pos(b)
    if blocks[b]['BlockType'] == 'Sum':
        return ((x1, (y1 + y2) / 2) if k == 1 else ((x1 + x2) / 2, y2))
    n = nports(b)[0]
    return (x1, y1 + (k - 0.5) * (y2 - y1) / n)

GREY, NEW, TXT = '#8a8f94', '#0072bd', '#222'
fig, ax = plt.subplots(figsize=(13, 13.5))
ax.set_xlim(-640, 400); ax.set_ylim(1060, -110); ax.set_aspect('equal'); ax.axis('off')

def path(pts, c, lw=1.0, arrow=True):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=c, lw=lw, solid_capstyle='butt')
    if arrow:
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        ax.annotate('', xy=(xb, yb), xytext=(xa, ya), arrowprops=dict(arrowstyle='-|>', color=c, lw=lw, mutation_scale=9, shrinkA=0, shrinkB=0))

def route(src, pts_rel, dst):
    p = [src]
    for dx, dy in pts_rel:
        p.append((p[-1][0] + dx, p[-1][1] + dy))
    last = p[-1]
    if abs(last[0] - dst[0]) > 0.5 and abs(last[1] - dst[1]) > 0.5:
        p.append((dst[0], last[1]))
    p.append(dst)
    return p

def rel(s):
    return [tuple(float(x) for x in pair.split(',')) for pair in s.strip('[]').split(';')] if s else []

# ---- existing lines
for ln in lines:
    src = outp(ln['SrcBlock'], int(ln['SrcPort']))
    base = rel(ln.get('Points', ''))
    if 'DstBlock' in ln:
        path(route(src, base, inp(ln['DstBlock'], int(ln['DstPort']))), GREY)
    p0 = src
    for dx, dy in base:
        p0 = (p0[0] + dx, p0[1] + dy)
    for br in ln.get('branches', []):
        path(route(p0, rel(br.get('Points', '')), inp(br['DstBlock'], int(br['DstPort']))), GREY)

# ---- existing blocks
LABEL = {'V1': 'V1 (centre)', 'V2': 'V2  (A)', 'V3': 'V3  (C)', 'V4': 'V4  (B)'}
for n, b in blocks.items():
    x1, y1, x2, y2 = pos(n); t = b['BlockType']
    hi = n in ('Sum1', 'Sum2', 'Sum3')
    c = NEW if hi else GREY
    if t == 'Sum':
        ax.add_patch(Circle(((x1 + x2) / 2, (y1 + y2) / 2), (x2 - x1) / 2, fc='white', ec=c, lw=2 if hi else 1, zorder=3))
        ax.text((x1 + x2) / 2, (y1 + y2) / 2, '+', ha='center', va='center', fontsize=8, color=c, zorder=4)
        ax.text((x1 + x2) / 2, y1 - 5, n, ha='center', va='bottom', fontsize=8, color=c, fontweight='bold' if hi else 'normal')
    elif t in ('Mux', 'Demux'):
        ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fc=GREY, ec=GREY, zorder=3))
        ax.text((x1 + x2) / 2, y2 + 4, n, ha='center', va='top', fontsize=7, color=GREY)
    else:
        ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fc='white', ec=GREY, lw=1, zorder=3))
        ax.text((x1 + x2) / 2, (y1 + y2) / 2, LABEL.get(n, n), ha='center', va='center', fontsize=7 if (x2-x1)>40 else 5, color=GREY, zorder=4)

ax.text(70, 117, 'signs |++  →  |+++', fontsize=8.5, color=NEW, fontweight='bold')
ax.text(70, 227, 'signs |++  →  |+++', fontsize=8.5, color=NEW, fontweight='bold')
ax.text(70, 337, 'signs |++  →  |+++', fontsize=8.5, color=NEW, fontweight='bold')

# ---- new blocks
NAMES = ['THETA', 'OMEGA', 'SEQ', 'TFRAME', 'ENABLE', 'DIR', 'FTARGET', 'LEVEL', 'PBAND', 'LEADP', 'LEADN', 'WDOG_S',
         'FMIN', 'WCAP', 'MINPUSH', 'MAP_K0', 'MAP_C8', 'MAP_S8', 'MAP_C16', 'MAP_S16', 'SHIFT_A', 'SHIFT_B', 'SHIFT_C']
y0, dy = 470, 22
mx1, mx2 = -420, -415
my1, my2 = y0 - 8, y0 + 22 * dy + 8
for k, nm in enumerate(NAMES):
    y = y0 + k * dy
    ax.add_patch(Rectangle((-600, y - 7), 120, 14, fc='#eaf3fb', ec=NEW, lw=1, zorder=3))
    ax.text(-540, y, f'GOV_{nm}', ha='center', va='center', fontsize=6.8, color=NEW, zorder=4)
    ax.text(-606, y, str(k + 1), ha='right', va='center', fontsize=6, color=NEW)
    py = my1 + (k + 0.5) * (my2 - my1) / 23
    path([(-480, y), (mx1, py)], NEW, 0.8)
ax.add_patch(Rectangle((mx1, my1), mx2 - mx1, my2 - my1, fc=NEW, ec=NEW, zorder=3))
ax.text(mx1 + 2, my2 + 6, 'GOV_MUX\nNumber of inputs = 23', ha='center', va='top', fontsize=7.5, color=NEW)
ax.text(-540, y0 - 22, '23 × cdsEpicsIn, in this order\n(→ Y1:RDS-OUTS_GOV_…)', ha='center', va='bottom', fontsize=8, color=NEW, fontweight='bold')

gy = (my1 + my2) / 2
ax.add_patch(Rectangle((-360, gy - 35), 120, 70, fc='#eaf3fb', ec=NEW, lw=2, zorder=3))
ax.text(-300, gy - 10, 'GOV', ha='center', va='center', fontsize=12, color=NEW, fontweight='bold', zorder=4)
ax.text(-300, gy + 14, 'cdsFunctionCall', ha='center', va='center', fontsize=7.5, color=NEW, zorder=4)
ax.text(-300, gy + 48, 'Description:\ninline GOVERN\n/opt/rtcds/userapps/mastqg/src/govern.c', ha='center', va='top', fontsize=7, color=NEW)
path([(mx2, gy), (-360, gy)], NEW, 1.2)

dx1, dx2, dy1, dy2 = -190, -185, gy - 100, gy + 100
ax.add_patch(Rectangle((dx1, dy1), dx2 - dx1, dy2 - dy1, fc=NEW, ec=NEW, zorder=3))
ax.text(dx1 + 2, dy2 + 6, 'GOV_DEMUX\nNumber of outputs = 9', ha='center', va='top', fontsize=7.5, color=NEW)
path([(-240, gy), (dx1, gy)], NEW, 1.2)
def dport(k): return dy1 + (k - 0.5) * (dy2 - dy1) / 9

# levels 1..3 to the sums: Demux 1 -> Sum1 (V2), 2 -> Sum3 (V4), 3 -> Sum2 (V3)
targets = [(1, 'Sum1', -12, 'LVL_A'), (2, 'Sum3', 0, 'LVL_B'), (3, 'Sum2', 12, 'LVL_C')]
for k, s, xv, lab in targets:
    x1, y1, x2, y2 = pos(s); cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    yk = dport(k)
    path([(dx2, yk), (xv, yk), (xv, cy + 14), (cx - 8, cy + 14), (cx - 7.5, cy + 7)], NEW, 1.6)
    ax.text(dx2 + 6, yk - 3, f'{k}  {lab}', fontsize=7.5, color=NEW, va='bottom')
ax.text(60, 440, 'new 3rd input on each sum\n(Simulink chooses where it sits on the circle)', fontsize=7.5, color=NEW, ha='left', va='bottom')

MON = ['THP', 'FMEAN', 'STATE', 'GAIN', 'NACC', 'AGE']
for i, nm in enumerate(MON):
    k = i + 4; yk = dport(k)
    path([(dx2, yk), (60, yk)], NEW, 0.8)
    ax.add_patch(Rectangle((60, yk - 7), 120, 14, fc='#eaf3fb', ec=NEW, lw=1, zorder=3))
    ax.text(120, yk, f'GOV_{nm}', ha='center', va='center', fontsize=6.8, color=NEW, zorder=4)
    ax.text(dx2 + 6, yk - 2, str(k), fontsize=7, color=NEW, va='bottom')
ax.text(186, dport(6.5), '6 × cdsEpicsOutput\n(monitors)', fontsize=8, color=NEW, va='center')

ax.text(-640, -100, 'y1rds  ›  OUTS:  the GOV block edit', fontsize=15, fontweight='bold', color=TXT, va='top')
ax.text(-640, -72, 'Grey: unchanged, drawn at the positions in models/y1rds.mdl (bca687a).   Blue: what you add or change.\n'
        'New block positions are only a suggestion (free space below the drive chain).',
        fontsize=9, color=TXT, va='top')
ax.text(-640, 1050, 'Crossed on purpose: A, B, C = V2, V4, V3, so LVL_B → Sum3 (V4) and LVL_C → Sum2 (V3).  '
        'Sum (V1, centre) stays |++.  DRV, DRVON, DRVMTRX, LES/MON inputs unchanged.',
        fontsize=8.5, color=TXT, va='bottom')
fig.savefig(OUT, dpi=150, bbox_inches='tight', facecolor='white')
print('blocks', len(blocks), 'lines', len(lines))
