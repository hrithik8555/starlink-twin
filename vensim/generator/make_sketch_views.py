"""Add a three-view Vensim sketch to the generated equations.

One view per part of the model (satellites and capacity, demand and service quality, finance and funding).
A variable defined in another view appears as a grey shadow variable, so no arrow crosses between views.
Usage: python make_sketch_views.py <equations.mdl> <out.mdl> [preview.png]
"""
import re, sys, json, numpy as np
from equations import VIEWS

ALL = {e[0]: (vi, e) for vi, (_, ents) in enumerate(VIEWS) for e in ents}
KIND = {n: e[1] for n, (vi, e) in ALL.items()}
HOME = {n: vi for n, (vi, e) in ALL.items()}
names_sorted = sorted(ALL, key=len, reverse=True)
W_VIEW, H_VIEW = 1800, 1120


def refs(expr):
    found, s = [], ' ' + expr + ' '
    for n in names_sorted:
        pat = rf"(?<=[^A-Za-z0-9]){re.escape(n)}(?=[^A-Za-z0-9])"
        if re.search(pat, s):
            found.append(n); s = re.sub(pat, '#', s)
    return found


# flows as pipes between stocks, and stocks that integrate auxiliaries
pipes, stock_arrows = {}, []
for n, (vi, e) in ALL.items():
    if e[1] != 'stock': continue
    sign = '+'
    for tok in re.split(r"(\s[+-]\s)", ' + ' + e[2][0].strip()):
        t = tok.strip()
        if t in ('+', '-'): sign = t; continue
        if not t: continue
        if KIND.get(t) == 'flow':
            pipes.setdefault(t, dict(src=None, dst=None))['dst' if sign == '+' else 'src'] = n
        else:
            stock_arrows.append((t, n))
# running totals integrate cash flows but are not where satellites or capital come from
for f, d in pipes.items():
    if d['src'] in ('Cumulative free cash flow', 'Cumulative operating income'):
        stock_arrows.append((f, d['src'])); d['src'] = None

edges = []
for n, (vi, e) in ALL.items():
    if e[1] == 'lookup': continue
    expr = e[2][1] if e[1] == 'stock' else e[2]
    edges += [(r, n) for r in refs(expr) if r != n]
edges = list(dict.fromkeys(edges + stock_arrows))

# --- hand-placed stock and flow structure, in each view's own coordinates ---
STOCK = [
    {'Satellites in production': (330, 190), 'Satellites awaiting launch': (330, 430), 'Satellites in orbit': (1140, 330),
     'Constellation capacity': (1140, 820)},
    {'Subscribers': (820, 420), 'Churned subscribers': (1300, 420)},
    {'Capital in service': (900, 380), 'Cumulative free cash flow': (420, 820), 'Cumulative operating income': (900, 820)},
]
# half height of each stock box; tall boxes let several flows enter level
STOCK_H = {'Satellites in orbit': 120, 'Constellation capacity': 60, 'Capital in service': 60}
VALVE = [
    {'Production': (150, 190), 'Ready to launch': (520, 190), 'To backlog': (150, 430), 'Backlog release': (520, 430),
     'First flight': (920, 230), 'Falcon launches': (920, 330), 'Starship deliveries': (920, 430),
     'Retirement': (1370, 280), 'Fleet loss': (1370, 390), 'Capacity added': (920, 820), 'Capacity retired': (1370, 790),
     'Capacity loss': (1370, 860)},
    {'Adoption': (600, 420), 'Churn': (1060, 420)},
    {'Capex': (680, 380), 'Capital retired': (1120, 350), 'Capital loss': (1120, 420)},
]
# the five density archetypes as a neat grid in the demand view
GRID = {1: {}}
for k in range(5):
    GRID[1][f'Density {k + 1}'] = (1080, 640 + 70 * k)
    GRID[1][f'Local quality {k + 1}'] = (1290, 640 + 70 * k)
    GRID[1][f'Churn excess {k + 1}'] = (1500, 640 + 70 * k)

views = []
for vi, (vname, ents) in enumerate(VIEWS):
    own = [e[0] for e in ents]
    ownset = set(own)
    # shadow variables: anything from another view that this view uses
    ghosts = []
    for a, b in edges:
        if b in ownset and a not in ownset and a not in ghosts: ghosts.append(a)
    for f, d in pipes.items():
        if f in ownset:
            for end in ('src', 'dst'):
                if d[end] and d[end] not in ownset: raise SystemExit(f'pipe {f} crosses views')
    vedges = [(a, b) for a, b in edges if b in ownset]
    items = own + ghosts
    fixed = {**{n: p for n, p in STOCK[vi].items()}, **{f: (x, y + 24) for f, (x, y) in VALVE[vi].items()},
             **GRID.get(vi, {})}
    size = {n: ((48, STOCK_H.get(n, 24)) if KIND[n] == 'stock' and n in ownset else (max(24, len(n) * 3.3), 11)) for n in items}
    # starting positions near the fixed things each item is tied to
    rng = np.random.default_rng(7 + vi)
    nbr = {n: [] for n in items}
    for a, b in vedges: nbr[a].append(b); nbr[b].append(a)
    pos = {}
    for n in items:
        if n in fixed: pos[n] = np.array(fixed[n], float); continue
        near = [np.array(fixed[m], float) for m in nbr[n] if m in fixed]
        c = np.mean(near, 0) if near else np.array([W_VIEW / 2, H_VIEW / 2])
        pos[n] = c + rng.normal(0, 80, 2)
    idx = {n: i for i, n in enumerate(items)}
    P = np.array([pos[n] for n in items]); isfixed = np.array([n in fixed for n in items])
    E = np.array([(idx[a], idx[b]) for a, b in vedges])
    leaf = np.array([KIND[n] in ('const', 'input', 'lookup') or n in ghosts for n in items])
    lo, hi = np.array([90.0, 70.0]), np.array([W_VIEW - 90.0, H_VIEW - 50.0])
    obst = []
    for f, (vx, vy) in VALVE[vi].items():
        for end, dx in (('src', -130), ('dst', 130)):
            tgt = pipes[f][end]
            ex = (fixed[tgt][0] - (48 if end == 'dst' else -48)) if tgt else vx + dx
            for x in np.linspace(vx, ex, max(2, int(abs(ex - vx) / 30))): obst.append((x, vy))
    for n, (x, y) in STOCK[vi].items():
        hh = STOCK_H.get(n, 24)
        for yy in np.linspace(y - hh, y + hh, max(2, int(2 * hh / 30))):
            for xx in (x - 40, x, x + 40): obst.append((xx, yy))
    O = np.array(obst)
    for it in range(900):
        F = np.zeros_like(P)
        do = P[:, None, :] - O[None, :, :]; dso = np.sqrt((do ** 2).sum(-1)) + 1e-6
        F += ((2500.0 / dso ** 2)[:, :, None] * do / dso[:, :, None]).sum(1)
        d = P[:, None, :] - P[None, :, :]; dist = np.sqrt((d ** 2).sum(-1)) + 1e-6
        rep = 14000.0 / dist ** 2; np.fill_diagonal(rep, 0)
        F += (rep[:, :, None] * d / dist[:, :, None]).sum(1)
        v = P[E[:, 1]] - P[E[:, 0]]; L = np.sqrt((v ** 2).sum(1)) + 1e-6
        rest = np.where(leaf[E[:, 0]], 85.0, 140.0)       # constants sit close to what they feed
        fs = (0.07 * (L - rest))[:, None] * v / L[:, None]
        np.add.at(F, E[:, 0], fs); np.add.at(F, E[:, 1], -fs)
        step = 1.0 * (1 - it / 900) + 0.05
        P[~isfixed] += np.clip(F[~isfixed] * step, -25, 25)
        P = np.clip(P, lo, hi)
    # remove overlapping labels
    Wd = np.array([size[n][0] * 2 + 16 for n in items]); Hd = np.array([size[n][1] * 2 + 18 for n in items])
    for _ in range(400):
        moved = False
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                ox = (Wd[i] + Wd[j]) / 2 - abs(P[i, 0] - P[j, 0]); oy = (Hd[i] + Hd[j]) / 2 - abs(P[i, 1] - P[j, 1])
                if ox > 0 and oy > 0:
                    moved = True
                    k = 0 if ox < oy else 1; sgn = 1 if P[i, k] >= P[j, k] else -1; push = (ox if k == 0 else oy) / 2 + 1
                    if isfixed[i] and isfixed[j]: continue
                    if isfixed[i]: P[j, k] -= sgn * push * 2
                    elif isfixed[j]: P[i, k] += sgn * push * 2
                    else: P[i, k] += sgn * push; P[j, k] -= sgn * push
        P = np.clip(P, lo, hi)
        if not moved: break
    pos = {n: P[idx[n]] for n in items}
    clouds = {}
    for f, d in pipes.items():
        if f not in ownset: continue
        vx, vy = VALVE[vi][f]
        for end, dx in (('src', -130), ('dst', 130)):
            if d[end] is None: clouds[(f, end)] = (vx + dx, vy)
    views.append(dict(name=vname, own=own, ghosts=ghosts, edges=vedges, pos=pos, size=size, clouds=clouds))

# --- write the sketch ---
lines = []
for vi, V in enumerate(views):
    # every view needs its own sketch header, or Vensim merges the views
    lines += ["\\\\\\---/// Sketch information - do not modify anything except names",
              "V300  Do not put anything below this section - it will be ignored",
              f"*{V['name']}",
              "$192-192-192,0,Times New Roman|12||0-0-0|0-0-0|0-0-255|-1--1--1|-1--1--1|96,96,100,0"]
    oid, nid = {}, [0]
    def new():
        nid[0] += 1; return nid[0]
    pos = V['pos']
    for n in STOCK[vi]:
        oid[n] = new(); x, y = pos[n]; lines.append(f"10,{oid[n]},{n},{x:.0f},{y:.0f},48,{STOCK_H.get(n, 24)},3,3,0,0,0,0,0,0")
    cid = {}
    for key, (x, y) in V['clouds'].items():
        cid[key] = new(); lines.append(f"12,{cid[key]},48,{x:.0f},{y:.0f},10,8,0,3,0,0,-1,0,0,0")
    vid = {}
    for f, (vx, vy) in VALVE[vi].items():
        vid[f] = new(); lines.append(f"11,{vid[f]},48,{vx:.0f},{vy:.0f},6,8,34,3,0,0,1,0,0,0")
        oid[f] = new(); w = V['size'][f][0]; lines.append(f"10,{oid[f]},{f},{vx:.0f},{vy + 24:.0f},{w:.0f},11,40,3,0,0,-1,0,0,0")
    for n in V['own']:
        if n in oid: continue
        oid[n] = new(); x, y = pos[n]; w, h = V['size'][n]; lines.append(f"10,{oid[n]},{n},{x:.0f},{y:.0f},{w:.0f},{h:.0f},8,3,0,0,0,0,0,0")
    for n in V['ghosts']:
        oid[n] = new(); x, y = pos[n]; w, h = V['size'][n]
        lines.append(f"10,{oid[n]},{n},{x:.0f},{y:.0f},{w:.0f},{h:.0f},8,2,0,3,-1,0,0,0,128-128-128,0-0-0,|12||128-128-128")
    for f, d in pipes.items():
        if f not in vid: continue
        vx, vy = VALVE[vi][f]
        for end, shape in (('dst', 4), ('src', 100)):
            if d[end]:
                target = oid[d[end]]; tx, ty = pos[d[end]]; px = tx - 48 if end == 'dst' else tx + 48
                py = vy
            else:
                target = cid[(f, end)]; tx, ty = V['clouds'][(f, end)]; px, py = tx, ty
            lines.append(f"1,{new()},{vid[f]},{target},{shape},0,0,22,0,0,0,-1--1--1,,1|({px:.0f},{py:.0f})|")
    for a, b in V['edges']:
        (ax, ay), (bx, by) = pos[a], pos[b]
        lines.append(f"1,{new()},{oid[a]},{oid[b]},0,0,0,0,0,128,0,-1--1--1,,1|({(ax + bx) / 2:.0f},{(ay + by) / 2:.0f})|")
lines.append("///---\\\\\\")
eqs = open(sys.argv[1]).read()
open(sys.argv[2], 'w').write(eqs.rstrip('\n') + "\n\n" + "\n".join(lines) + "\n")
print(" | ".join(f"{V['name']}: {len(V['own'])} variables, {len(V['ghosts'])} shadows, {len(V['edges'])} arrows" for V in views))

# --- optional preview, to check the layout without Vensim ---
if len(sys.argv) > 3:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(3, 1, figsize=(18, 33))
    for ax, (vi, V) in zip(axs, enumerate(views)):
        pos = V['pos']
        for a, b in V['edges']:
            ax.annotate('', xy=pos[b], xytext=pos[a], arrowprops=dict(arrowstyle='->', color='#5577cc', lw=0.7, shrinkA=8, shrinkB=10))
        for f, (vx, vy) in VALVE[vi].items():
            d = pipes[f]
            for end in ('src', 'dst'):
                tx, ty = (pos[d[end]] if d[end] else V['clouds'][(f, end)])
                ax.plot([vx, tx - (48 if (d[end] and end == 'dst') else -48 if d[end] else 0)], [vy, vy if d[end] else ty], color='#333', lw=3, zorder=1)
            ax.plot(vx, vy, 'v', color='#333', ms=9)
        for key, (x, y) in V['clouds'].items(): ax.plot(x, y, 'o', ms=14, mfc='white', mec='#333')
        for n in V['own'] + V['ghosts']:
            x, y = pos[n]
            if n in STOCK[vi]:
                hh = STOCK_H.get(n, 24); ax.add_patch(plt.Rectangle((x - 48, y - hh), 96, 2 * hh, fc='white', ec='black', lw=1.5, zorder=3)); ax.text(x, y, n.replace(' ', chr(10), 1), ha='center', va='center', fontsize=7.5, zorder=4)
            else:
                ax.text(x, y, n, ha='center', va='center', fontsize=7.5, color='#888' if n in V['ghosts'] else 'black',
                        bbox=dict(fc='white', ec='none', pad=0.5))
        ax.set_xlim(0, W_VIEW); ax.set_ylim(H_VIEW, 0); ax.set_title(V['name']); ax.set_aspect('equal')
    fig.tight_layout(); fig.savefig(sys.argv[3], dpi=70)
