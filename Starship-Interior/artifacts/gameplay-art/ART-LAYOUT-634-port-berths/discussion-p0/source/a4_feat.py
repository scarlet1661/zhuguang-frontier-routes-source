import sys, os, math, numpy as np
G, SRC = np.load(sys.argv[1] + r'\geom.npy', allow_pickle=True)
def groups(n, key):
    g = G[n]; out = []
    for k, poly in enumerate(g['polys']):
        mn = g['mats'][g['mat'][k] if len(g['mat']) > 1 else g['mat'][0]]
        if key in mn: out.append(g['V'][poly])
    # merge polys sharing vertices (connected by distance)
    comps = []
    for P in out:
        for c in comps:
            if min(np.linalg.norm(a[:2] - b[:2]) for a in P for b in np.vstack(c)) < 0.05: c.append(P); break
        else: comps.append([P])
    return [np.vstack(c) for c in comps]
ch = sorted(groups('CargoGuide', 'White'), key=lambda c: c[:, 1].mean())
for c in ch: print('cargo white', c[:, :2].mean(0).round(2), 'apex(min y)', c[np.argmin(c[:, 1])][:2].round(2), 'span x', c[:, 0].min().round(2), c[:, 0].max().round(2), 'y', c[:, 1].min().round(2), c[:, 1].max().round(2))
for key in ('White', 'Teal'):
    for c in groups('WalkGuide', key): print('walk', key, c[:, :2].mean(0).round(2), 'x', c[:, 0].min().round(2), c[:, 0].max().round(2), 'y', c[:, 1].min().round(2), c[:, 1].max().round(2))
for c in groups('PadMarkings', 'White'): print('pad white', c[:, :2].mean(0).round(2), 'x', c[:, 0].min().round(2), c[:, 0].max().round(2), 'y', c[:, 1].min().round(2), c[:, 1].max().round(2))
yl = groups('PadMarkings', 'Yellow'); print('pad yellow comps', len(yl)); [print('  ', c[:, 0].min().round(2), c[:, 0].max().round(2), c[:, 1].min().round(2), c[:, 1].max().round(2)) for c in yl]
