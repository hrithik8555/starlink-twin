"""Add a Vensim sketch (diagram) to the generated equations: stocks, valves, clouds, flow pipes and every causal arrow."""
import re, sys, numpy as np
from equations import VIEWS
ALL = {e[0]: (vi, e) for vi, (_, ents) in enumerate(VIEWS) for e in ents}
KIND = {n: e[1] for n, (vi, e) in ALL.items()}
REGION = {n: vi for n, (vi, e) in ALL.items()}
BUILTIN = {'Time', 'TIME STEP', 'FINAL TIME'}
names_sorted = sorted(ALL, key=len, reverse=True)

def refs(expr):
    found, s = [], ' ' + expr + ' '
    for n in names_sorted:
        pat = rf"(?<=[^A-Za-z0-9]){re.escape(n)}(?=[^A-Za-z0-9])"
        if re.search(pat, s):
            found.append(n); s = re.sub(pat, '#', s)
    return found

# stock net flows -> which flows are pipes (+ in, - out)
pipes = {}            # flow -> dict(src=stock or None, dst=stock or None)
stock_arrows = []     # (aux -> stock) when a stock integrates a non-flow
for n, (vi, e) in ALL.items():
    if e[1] != 'stock': continue
    net, init = e[2]
    sign = '+'
    for tok in re.split(r"(\s[+-]\s)", ' + ' + net.strip()):
        t = tok.strip()
        if t in ('+', '-'): sign = t; continue
        if not t: continue
        if KIND.get(t) == 'flow':
            d = pipes.setdefault(t, dict(src=None, dst=None))
            d['dst' if sign == '+' else 'src'] = n
        else:
            stock_arrows.append((t, n))

# --- fixed positions: stocks, valves, clouds (Vensim pixel coordinates) ---
STOCK = {'Satellites in production': (330, 140), 'Satellites awaiting launch': (330, 290), 'Satellites in orbit': (860, 250),
         'Constellation capacity': (860, 640), 'Subscribers': (1990, 330), 'Churned subscribers': (2330, 330),
         'Capital in service': (1000, 1330), 'Cumulative free cash flow': (700, 1330), 'Cumulative operating income': (700, 1560)}
VALVE = {'Production': (200, 140), 'Ready to launch': (460, 140), 'To backlog': (200, 290), 'Backlog release': (460, 290),
         'First flight': (720, 150), 'Falcon launches': (720, 250), 'Starship deliveries': (720, 350),
         'Retirement': (1000, 250), 'Fleet loss': (1000, 350), 'Capacity added': (720, 640), 'Capacity retired': (1000, 640),
         'Capacity loss': (1000, 740), 'Adoption': (1850, 330), 'Churn': (2160, 330), 'Capex': (850, 1330),
         'Capital retired': (1150, 1330), 'Capital loss': (1150, 1430)}
BOX = {0: (40, 40, 1340, 980), 1: (1440, 40, 2740, 980), 2: (40, 1080, 2740, 1760)}
pos, size = {}, {}
for n, p in STOCK.items(): pos[n] = np.array(p, float); size[n] = (48, 24)
clouds = {}
for f, d in pipes.items():
    vx, vy = VALVE[f]
    for end, dx in (('src', -110), ('dst', 110)):
        if d[end] is None:
            clouds[(f, end)] = (vx + dx, vy)
free = [n for n in ALL if n not in STOCK and n not in VALVE]
for n in ALL:
    if n not in STOCK:
        size[n] = (max(22, len(n) * 3.1), 11)

# edges (cause -> effect) from every equation, including stock initial values
edges = []
for n, (vi, e) in ALL.items():
    kind = e[1]
    if kind == 'lookup': continue
    expr = e[2][1] if kind == 'stock' else e[2]
    for r in refs(expr):
        if r != n: edges.append((r, n))
edges += stock_arrows
edges = list(dict.fromkeys(edges))

# --- force layout for auxiliaries and constants, anchored on stocks and valves ---
rng = np.random.default_rng(1)
anchor = {**{n: np.array(p, float) for n, p in STOCK.items()}, **{f: np.array(VALVE[f], float) + [0, 22] for f in VALVE}}
nbr = {n: [] for n in ALL}
for a, b in edges: nbr[a].append(b); nbr[b].append(a)
for n in free:
    bx = BOX[REGION[n]]
    near = [anchor[m] for m in nbr[n] if m in anchor and REGION[m] == REGION[n]]
    c = np.mean(near, 0) if near else np.array([(bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2])
    pos[n] = c + rng.normal(0, 60, 2)
for f in VALVE: pos[f] = np.array(VALVE[f], float) + [0, 22]
names = list(ALL); idx = {n: i for i, n in enumerate(names)}
P = np.array([pos[n] for n in names]); fixed = np.array([n not in free for n in names])
reg = np.array([REGION[n] for n in names]); E = np.array([(idx[a], idx[b]) for a, b in edges])
lo = np.array([[BOX[r][0], BOX[r][1]] for r in reg]); hi = np.array([[BOX[r][2], BOX[r][3]] for r in reg])
for it in range(700):
    F = np.zeros_like(P)
    d = P[:, None, :] - P[None, :, :]; dist = np.sqrt((d ** 2).sum(-1)) + 1e-6
    same = reg[:, None] == reg[None, :]
    rep = np.where(same, 9000.0 / dist ** 2, 0.0); np.fill_diagonal(rep, 0)
    F += (rep[:, :, None] * d / dist[:, :, None]).sum(1)
    v = P[E[:, 1]] - P[E[:, 0]]; L = np.sqrt((v ** 2).sum(1)) + 1e-6
    w = np.where(reg[E[:, 0]] == reg[E[:, 1]], 0.06, 0.004)
    fs = (w * (L - 120))[:, None] * v / L[:, None]
    np.add.at(F, E[:, 0], fs); np.add.at(F, E[:, 1], -fs)
    step = 1.0 * (1 - it / 700) + 0.05
    P[~fixed] += np.clip(F[~fixed] * step, -25, 25)
    P = np.clip(P, lo, hi)
# remove overlaps between labels
W = np.array([size[n][0] * 2 + 14 for n in names]); H = np.array([size[n][1] * 2 + 14 for n in names])
for _ in range(300):
    moved = False
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            if reg[i] != reg[j]: continue
            ox = (W[i] + W[j]) / 2 - abs(P[i, 0] - P[j, 0]); oy = (H[i] + H[j]) / 2 - abs(P[i, 1] - P[j, 1])
            if ox > 0 and oy > 0:
                moved = True
                k = 0 if ox < oy else 1; sgn = 1 if P[i, k] >= P[j, k] else -1; push = (ox if k == 0 else oy) / 2 + 1
                if not fixed[i]: P[i, k] += sgn * push
                if not fixed[j]: P[j, k] -= sgn * push
        P = np.clip(P, lo, hi)
    if not moved: break
pos = {n: P[idx[n]] for n in names}

# --- write the sketch ---
lines = ["\\\\\\---/// Sketch information - do not modify anything except names",
         "V300  Do not put anything below this section - it will be ignored", "*View 1",
         "$192-192-192,0,Times New Roman|12||0-0-0|0-0-0|0-0-255|-1--1--1|-1--1--1|96,96,100,0"]
oid = {}; nid = 0
def new():
    global nid; nid += 1; return nid
for n in STOCK:
    oid[n] = new(); x, y = pos[n]; lines.append(f"10,{oid[n]},{n},{x:.0f},{y:.0f},48,24,3,3,0,0,0,0,0,0")
cid = {}
for key, (x, y) in clouds.items():
    cid[key] = new(); lines.append(f"12,{cid[key]},48,{x:.0f},{y:.0f},10,8,0,3,0,0,-1,0,0,0")
vid = {}
for f, (vx, vy) in VALVE.items():
    vid[f] = new(); lines.append(f"11,{vid[f]},48,{vx:.0f},{vy:.0f},6,8,34,3,0,0,1,0,0,0")
    oid[f] = new(); w = size[f][0]; lines.append(f"10,{oid[f]},{f},{vx:.0f},{vy + 19:.0f},{w:.0f},11,40,3,0,0,-1,0,0,0")
for n in free:
    oid[n] = new(); x, y = pos[n]; w, h = size[n]; lines.append(f"10,{oid[n]},{n},{x:.0f},{y:.0f},{w:.0f},{h:.0f},8,3,0,0,0,0,0,0")
for f, d in pipes.items():
    vx, vy = VALVE[f]
    for end, shape in (('dst', 4), ('src', 100)):
        target = oid[d[end]] if d[end] else cid[(f, end)]
        tx, ty = (pos[d[end]] if d[end] else clouds[(f, end)])
        px = tx - 48 if (end == 'dst' and d[end]) else (tx + 48 if d[end] else tx)
        lines.append(f"1,{new()},{vid[f]},{target},{shape},0,0,22,0,0,0,-1--1--1,,1|({px:.0f},{ty:.0f})|")
for a, b in edges:
    (ax, ay), (bx, by) = pos[a], pos[b]
    lines.append(f"1,{new()},{oid[a]},{oid[b]},0,0,0,0,0,128,0,-1--1--1,,1|({(ax + bx) / 2:.0f},{(ay + by) / 2:.0f})|")
lines.append("///---\\\\\\")
sketch = "\n".join(lines) + "\n"
eqs = open(sys.argv[1]).read()
open(sys.argv[2], 'w').write(eqs.rstrip('\n') + "\n\n" + sketch)
import json; json.dump({n: [float(pos[n][0]), float(pos[n][1])] for n in names}, open('layout.json', 'w'))
print(f"objects: {len(STOCK)} stocks, {len(VALVE)} flows, {len(clouds)} clouds, {len(free)} auxiliaries/constants, {len(edges)} arrows, {sum(2 for _ in pipes)} pipe ends")
