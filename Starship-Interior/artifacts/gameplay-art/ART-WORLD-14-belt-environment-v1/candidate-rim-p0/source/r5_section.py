# ART-WORLD-14 candidate-rim-p0 (Claude, MAIN619): backup item, one section through the upper-right rim (a design drawing, annotated).
# Plane: site y = const through the middle of the right-hand rock beds (the beds face the approach side, +X), seen from the south (-Y side
# looking north, so +X runs to the right... see the axis note on the drawing). Rock of the candidate filled grey, the installed surface as a red
# dashed line, the undercut notches marked with their set-back depth, the bed thickness between notches, and the route-side boundary: the
# keep-clear boxes of Environment571/protection.json (approach lane, pad) projected onto the plane with their lateral offset.
# Usage: python r5_section.py <old fbx> <new fbx> <build-report.json> <out png> <out json>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
from q1_common import *
OLD, NEW, REPP, PNG, OUTJ = sys.argv[1:6]; R0, R1 = Rock(OLD), Rock(NEW); rep = jl(REPP); PRO = jl(os.path.join(EV, 'Environment571', 'protection.json'))
BV = {v['id']: v for v in rep['beds']['vertices']}; RIGHT = [b['index'] for b in rep['beds']['blocks'] if b['name'].startswith('R-')]
Y0 = float(np.median([R1.V[v][1] for v, b in BV.items() if b['block'] == 1]))        # through the middle bed (block R-under-64)
def section(R, y0):
    d = R.P[..., 1] - y0; segs = []
    for f in np.where((d.min(1) < 0) & (d.max(1) > 0))[0]:
        P = R.P[f]; dd = d[f]; pts = []
        for i in range(3):
            j = (i + 1) % 3
            if (dd[i] < 0) != (dd[j] < 0): t = dd[i] / (dd[i] - dd[j]); pts.append(P[i] + t * (P[j] - P[i]))
        if len(pts) == 2: segs.append((pts[0][[0, 2]], pts[1][[0, 2]], int(f)))
    return segs
S0, S1 = section(R0, Y0), section(R1, Y0)
X0, X1, Z0, Z1, K = 120.0, 430.0, -30.0, 175.0, 4.0                                  # window in site metres, pixels per metre
W, H = int((X1 - X0) * K), int((Z1 - Z0) * K); ML, MT, MR, MB = 70, 70, 330, 60; img = Image.new('RGB', (W + ML + MR, H + MT + MB), (250, 250, 248)); dr = ImageDraw.Draw(img)
px = lambda x, z: (ML + (x - X0) * K, MT + (Z1 - z) * K)
# fill: inside the candidate = odd number of section segments crossed by a horizontal ray to +x (per pixel row)
A = np.array([[s[0][0], s[0][1], s[1][0], s[1][1]] for s in S1]); fill = np.zeros((H, W), bool); xs = X0 + (np.arange(W) + 0.5) / K
for r in range(H):
    z = Z1 - (r + 0.5) / K; m = (A[:, 1] > z) != (A[:, 3] > z)
    if not m.any(): continue
    xc = A[m, 0] + (z - A[m, 1]) * (A[m, 2] - A[m, 0]) / (A[m, 3] - A[m, 1]); fill[r] = (xc[None, :] > xs[:, None]).sum(1) % 2 == 1
arr = np.asarray(img).copy(); sub = arr[MT:MT + H, ML:ML + W]; sub[fill] = (178, 176, 170); img = Image.fromarray(arr); dr = ImageDraw.Draw(img)
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', n); F12, F14, F16 = F(12), F(14), F(17)
for gx in range(int(X0 // 20 + 1) * 20, int(X1) + 1, 20): dr.line([px(gx, Z0), px(gx, Z1)], fill=(228, 228, 224)); dr.text((px(gx, Z0)[0] - 10, MT + H + 4), '%d' % gx, font=F12, fill=(90, 90, 90))
for gz in range(int(Z0 // 20 + 1) * 20, int(Z1) + 1, 20): dr.line([px(X0, gz), px(X1, gz)], fill=(228, 228, 224)); dr.text((ML - 34, px(X0, gz)[1] - 8), '%d' % gz, font=F12, fill=(90, 90, 90))
# route-side boundary: keep-clear boxes projected onto the plane, with their lateral offset from it
notes = []
for name, b in PRO['originalKeepClearCm'].items():
    lo, hi = np.array(b['min']) / 100.0, np.array(b['max']) / 100.0; off = 0.0 if lo[1] <= Y0 <= hi[1] else min(abs(Y0 - lo[1]), abs(Y0 - hi[1]))
    xa, xb = max(lo[0], X0), min(hi[0], X1); za, zb = max(lo[2], Z0), min(hi[2], Z1)
    if xa < xb and za < zb:
        col = (40, 110, 200) if name == 'approach' else (60, 150, 90); x_, y_ = px(xa, zb); x2, y2 = px(xb, za)
        for k in range(int(x_), int(x2), 10): dr.line([(k, y_), (min(k + 5, x2), y_)], fill=col, width=2)
        for k in range(int(y_), int(y2), 10): dr.line([(x_, k), (x_, min(k + 5, y2))], fill=col, width=2); dr.line([(x2, k), (x2, min(k + 5, y2))], fill=col, width=2)
    notes.append({'box': name, 'xM': [float(lo[0]), float(hi[0])], 'zM': [float(lo[2]), float(hi[2])], 'yM': [float(lo[1]), float(hi[1])], 'lateralOffsetFromThePlaneM': round(off, 1)})
ap = [n for n in notes if n['box'] == 'approach'][0]; dr.text(px(X0 + 4, ap['zM'][1] + 9), '航路保留区（进港通道）上沿 z = %.0f m —— 投影；该区在本截面以北 %.0f m（y −45…45 m）' % (ap['zM'][1], ap['lateralOffsetFromThePlaneM']), font=F14, fill=(40, 110, 200))
# surfaces
for a, b, f in S0:
    p, q = px(*a), px(*b); n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) // 6))
    for k in range(0, n, 2): t0, t1 = k / n, min((k + 1) / n, 1); dr.line([(p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0), (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)], fill=(205, 60, 50), width=2)
for a, b, f in S1: dr.line([px(*a), px(*b)], fill=(30, 30, 30), width=2)
# notches: the line of undercut vertices of each right-hand block crossing the plane
notch = []
for bi in RIGHT:
    ids = [v for v, b in BV.items() if b['block'] == bi]; ids.sort()
    for u, w in zip(ids[:-1], ids[1:]):
        pu, pw = R1.V[u], R1.V[w]
        if (pu[1] - Y0) * (pw[1] - Y0) <= 0 and pu[1] != pw[1]:
            t = (Y0 - pu[1]) / (pw[1] - pu[1]); p = pu + t * (pw - pu); dep = BV[u]['depthM'] + t * (BV[w]['depthM'] - BV[u]['depthM']); und = BV[u]['undercutM'] + t * (BV[w]['undercutM'] - BV[u]['undercutM'])
            notch.append({'block': [b['name'] for b in rep['beds']['blocks'] if b['index'] == bi][0], 'xM': round(float(p[0]), 1), 'zM': round(float(p[2]), 1), 'setBackM': round(float(dep), 1), 'undercutHeightM': round(float(und), 1)})
notch = list({(n['block'], n['xM'], n['zM']): n for n in notch}.values()); notch.sort(key=lambda n: -n['zM'])
for n in notch:
    x, y = px(n['xM'], n['zM']); dr.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(200, 120, 0), width=2); dr.line([(x + 6, y), (W + ML + 8, y)], fill=(200, 120, 0)); dr.text((W + ML + 12, y - 10), '%s 下切：内退 %.1f m，口高 %.1f m' % (n['block'][8:], n['setBackM'], n['undercutHeightM']), font=F14, fill=(160, 90, 0))
for a, b in zip(notch[:-1], notch[1:]):
    t = a['zM'] - b['zM']; xm = max(a['xM'], b['xM']) + 18; p, q = px(xm, a['zM']), px(xm, b['zM']); dr.line([p, q], fill=(30, 30, 30), width=1); dr.line([(p[0] - 5, p[1]), (p[0] + 5, p[1])], fill=(30, 30, 30)); dr.line([(q[0] - 5, q[1]), (q[0] + 5, q[1])], fill=(30, 30, 30))
    dr.text((p[0] + 6, (p[1] + q[1]) / 2 - 9), '岩层厚 %.0f m' % t, font=F14, fill=(30, 30, 30))
dr.text((ML, 12), 'MAIN619 备用截面：穿过右上岩沿（工地坐标 y = %.1f m 的竖直面，单位 m）' % Y0, font=F16, fill=(20, 20, 20))
dr.text((ML, 38), '灰＝候选岩体　黑线＝候选表面　红虚线＝已装母岩表面　橙圈＝岩层下切口　蓝虚线＝航路保留区投影　横轴 x（进港侧在右），竖轴 z', font=F12, fill=(60, 60, 60))
img.save(PNG, optimize=True)
gap = None
for n in notes:
    if n['box'] == 'approach':
        P = R1.P[[f for _, _, f in S1]].reshape(-1, 3); lo = np.array([n['xM'][0], n['yM'][0], n['zM'][0]]); hi = np.array([n['xM'][1], n['yM'][1], n['zM'][1]]); gap = round(float(np.linalg.norm(np.maximum(np.maximum(lo - P, P - hi), 0), axis=1).min()), 1)
json.dump({'plane': {'siteY_M': round(Y0, 2), 'through': 'the middle of block R-under-64'}, 'notches': notch, 'bedThicknessM': [round(a['zM'] - b['zM'], 1) for a, b in zip(notch[:-1], notch[1:])], 'keepClearBoxes': notes,
           'nearestDistanceOfTheSectionToTheApproachBoxM': gap, 'segments': {'installed': len(S0), 'candidate': len(S1)}}, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('R5_SECTION y0', round(Y0, 1), 'notches', notch, 'gap to approach box', gap)
