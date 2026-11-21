# 砾环 721W2 -> rear mouth lintel thickening. The single 'rear ridge break' plane (49 deg, z 18 at the rear face) cut the rear mouth's top
# lintel to 0-6 m. Replace it by two panels (south y <= 20, north y >= 20) that pivot on the ridge at x -250 and are as steep as possible
# while keeping >= 25 m (+3 m margin) of rock over every tunnel column of the base 721 rock (roof underside = first rock above z 40 from
# tunnel air, x -432..-250, |y| <= 110). The lower panel's seam bound leans 50 deg. All other blocks of the 721W2 params stay verbatim.
# Usage: python r32_rearbreak.py <q11 json> <base721 npz> <out json>
import sys, json
import numpy as np
Q = json.load(open(sys.argv[1])); BV = np.load(sys.argv[2]); T = BV['V'][BV['F']]
def zh(x, y):
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); ok = np.abs(d) > 1e-9; d = np.where(ok, d, 1)
    l1 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d; l2 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
    m = ok & (l1 >= 0) & (l2 >= 0) & (1 - l1 - l2 >= 0); return np.sort((l1 * a[:, 2] + l2 * b[:, 2] + (1 - l1 - l2) * c[:, 2])[m])
COL = []
for x in np.arange(-432, -249, 4.0) + 0.37:
    for y in np.arange(-110, 111, 5.0) + 0.53:
        h = zh(x, y)
        if (h < 40).sum() % 2 == 1: continue                   # z 40 inside rock: not a tunnel column
        up = h[h > 40]
        if len(up): COL.append((x, y, up[0]))
COL = np.array(COL); print('tunnel columns with a roof', len(COL), 'roof underside z range', COL[:, 2].min().round(1), COL[:, 2].max().round(1))
PAN = {'S': dict(y=(-160, 20), y0=-40.0, z0=226.0, by=0.12), 'N': dict(y=(20, 340), y0=60.0, z0=232.0, by=-0.10)}
for k, p in PAN.items():
    m = (COL[:, 1] >= p['y'][0] - 10) & (COL[:, 1] <= p['y'][1] + 10); C = COL[m]; req = C[:, 2] + 28.0
    s = np.min((p['z0'] + p['by'] * (C[:, 1] - p['y0']) - req) / (-(C[:, 0] + 250.0))); p['s'] = float(s)
    zf = p['z0'] + s * (-430 + 250) + p['by'] * (0 - p['y0']); print(k, 'slope dz/dx %.3f (%.1f deg)' % (s, np.degrees(np.arctan(s))), 'plane z at rear face x -430, y 0: %.1f' % zf, 'columns', len(C))
def pl(p):   # z = z0 + s (x + 250) + by (y - y0); removal above -> n = (-s, -by, 1)/|.|, n.x <= d is the removed side? flip to the removal side
    n = np.array([-p['s'], -p['by'], 1.0]); n /= np.linalg.norm(n); P0 = np.array([-250.0, p['y0'], p['z0']]); d = float(n @ P0)
    return [*(-n).tolist(), -d]                                  # inside (removed) = above the plane: n.x >= d  <=>  -n.x <= -d
def zat(p, x, y): return p['z0'] + p['s'] * (x + 250) + p['by'] * (y - p['y0'])
K = 1.2; zS, zN = zat(PAN['S'], -350, 20), zat(PAN['N'], -350, 20); low = 'S' if zS < zN else 'N'; zl = min(zS, zN); print('seam y 20 at x -350: S %.1f N %.1f, lower %s' % (zS, zN, low))
def lean_ymax(y1, zl): v = np.array([0, 1.0, -K]); return [*(v / np.linalg.norm(v)).tolist(), float((y1 - K * zl) / np.linalg.norm(v))]
def lean_ymin(y0, zl): v = np.array([0, -1.0, -K]); return [*(v / np.linalg.norm(v)).tolist(), float(-(y0 + K * zl) / np.linalg.norm(v))]
bx = lambda x0, x1: [[-1, 0, 0, -x0], [1, 0, 0, x1]]; bz = [[0, 0, -1, 400], [0, 0, 1, 400]]
S = [pl(PAN['S'])] + bx(-500, -200) + [[0, -1, 0, 160], lean_ymax(20, zl) if low == 'S' else [0, 1, 0, 30]] + bz
N = [pl(PAN['N'])] + bx(-500, -200) + [lean_ymin(20, zl) if low == 'N' else [0, -1, 0, -10], [0, 1, 0, 340]] + bz
B = []
for b in Q['blocks']:
    if b['name'] == 'rear ridge break':
        B.append(dict(name='rear ridge break south', kind='cut', planes=S)); B.append(dict(name='rear ridge break north', kind='cut', planes=N))
    else: B.append(b)
assert len(B) == len(Q['blocks']) + 1
json.dump(dict(note='721W3: 721W2 params verbatim except the rear ridge break (two raised panels keeping the rear mouth lintel >= 25 m)', blocks=B), open(sys.argv[3], 'w'), indent=1)
print('blocks', len(B))
