# MAIN659 step 1 (user, mid-task): find a transfer point the player can see in the ORIGINAL berth frame before laying any equipment.
# For every 2 m grid point between the face foot and the crusher and several heights above the local floor, cast the sight ray from the berth-wide /
# approach-near eye through the installed scene (scene.npz) and project it with the recorded camera basis (fov 52, 1280 x 720). A point is "seen" if
# it is in frame, outside the HUD boxes measured on the 720p original, and nothing lies between it and the eye.  Usage: python a3_vis.py <scene dir> <out dir>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SC, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'
CAMS = json.load(open(os.path.join(EV, 'Rim621', 'comparison.json'), encoding='utf-8-sig'))['cameras']
Z = np.load(os.path.join(SC, 'scene.npz'), allow_pickle=True); T = Z['tris']; NM = Z['names']; H = np.load(os.path.join(SC, 'heights.npz'), allow_pickle=True)
keep = NM != 'berth'; T = T[keep]; NM = NM[keep]
HUD = {'berth-wide': [(18, 14, 295, 50), (488, 18, 792, 54), (1040, 14, 1262, 50), (414, 614, 866, 694), (530, 313, 770, 407)], 'approach-near': [(18, 14, 295, 50), (955, 14, 1262, 50), (457, 614, 822, 694)]}
def proj(cam, p):
    c = CAMS[cam]; e = np.array(c['eye']); fw, rt, up = [np.array(x, float) for x in c['basis']]; f = 640 / math.tan(math.radians(c['fov'] / 2)); d = p - e; zc = d @ fw
    return np.array([640 + f * (d @ rt) / zc, 360 - f * (d @ up) / zc]), zc
V0 = T[:, 0]; E1 = T[:, 1] - T[:, 0]; E2 = T[:, 2] - T[:, 0]
def blocked(o, p):
    d = p - o; L = np.linalg.norm(d); d = d / L; pv = np.cross(d, E2); det = np.einsum('ij,ij->i', E1, pv); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - V0
    u = np.einsum('ij,ij->i', tv, pv) * inv; q = np.cross(tv, E1); w = (q @ d) * inv; t = np.einsum('ij,ij->i', E2, q) * inv
    m = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0.3) & (t < L - 0.6)
    if not m.any(): return None
    k = np.where(m)[0][np.argmin(t[m])]; return str(NM[k])
xs, ys, FL, OB = H['xs'], H['ys'], H['floor'], H['obj']; G = float(xs[1] - xs[0])
def floor_at(x, y):
    i, j = int((x - xs[0]) / G + 0.5), int((y - ys[0]) / G + 0.5); f = FL[i, j]; o = OB[i, j]; f = float(max(f if f > -1e8 else -4.05, -4.05))
    if -1e8 < o < -1.0: return float(max(f, o)), None                                  # decks / pad bases are floor
    return f, float(o) if o > -1e8 else None
RES = {}
for cam in ('berth-wide', 'approach-near'):
    e = np.array(CAMS[cam]['eye']); rows = []
    for x in np.arange(-178, 12, 2.0):
        for y in np.arange(60, 142, 2.0):
            f, o = floor_at(x, y)
            if o is not None and o > f + 0.5: continue                                   # occupied by an installed object
            for h in (0.0, 8.0, 16.0, 24.0, 32.0, 40.0):
                p = np.array([x, y, f + h]); q, zc = proj(cam, p)
                if zc <= 0 or not (0 <= q[0] < 1280 and 0 <= q[1] < 720) or any(a <= q[0] <= c and b <= q[1] <= dd for a, b, c, dd in HUD[cam]): rows.append((x, y, h, 'out', None)); continue
                b = blocked(e, p); rows.append((x, y, h, 'seen' if b is None else 'hidden', b, round(float(q[0]), 1), round(float(q[1]), 1)))
    RES[cam] = rows; print(cam, {h: sum(1 for r in rows if r[2] == h and r[3] == 'seen') for h in (0.0, 8.0, 16.0, 24.0, 32.0, 40.0)}, flush=True)
json.dump({k: [list(r) for r in v] for k, v in RES.items()}, open(os.path.join(OUT, 'visibility.json'), 'w', encoding='utf-8', newline='\n'))
# plan figure per height (berth-wide): green seen, red hidden (with blocker), grey out of frame; installed objects outlined from heights.npz
f13 = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13); S = 6; X0, Y1 = -180.0, 144.0
panels = []
for h in (0.0, 16.0, 32.0, 40.0):
    im = Image.new('RGB', (int(192 * S), int(86 * S)), (25, 28, 32)); d = ImageDraw.Draw(im); P = lambda x, y: ((x - X0) * S, (Y1 - y) * S)
    obm = (OB > FL + 0.5) & (OB > -1e8)
    for i in range(0, len(xs), 2):
        for j in range(0, len(ys), 2):
            if obm[i, j] and -180 <= xs[i] <= 12 and 58 <= ys[j] <= 144: d.rectangle([P(xs[i] - 0.5, ys[j] + 0.5), P(xs[i] + 0.5, ys[j] - 0.5)], fill=(90, 70, 50))
    for r in RES['berth-wide']:
        if r[2] != h: continue
        c = {'seen': (90, 230, 120), 'hidden': (220, 80, 80), 'out': (70, 70, 80)}[r[3]]; d.rectangle([P(r[0] - 0.8, r[1] + 0.8), P(r[0] + 0.8, r[1] - 0.8)], fill=c)
    for x in range(-180, 13, 20): d.text(P(x + 0.3, 59.5), str(x), font=f13, fill=(220, 220, 220))
    for y in range(60, 145, 20): d.text(P(-179.5, y + 1.5), str(y), font=f13, fill=(220, 220, 220))
    d.text((8, 6), '泊位 berth-wide · 离地 %.0f m：绿 = 看得见，红 = 被挡，暗灰 = 出画/HUD，褐 = 现装物件' % h, font=ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17), fill=(255, 255, 255))
    for nm, (x, y) in {'reuse00 值班舱': (-90, 98), '002 破碎机': (-8, 118), '000 门架': (-30, 72), '001 输送廊': (2, 92), '采面脚': (-168, 104)}.items(): d.text(P(x, y), nm, font=f13, fill=(255, 255, 120))
    panels.append(im)
sheet = Image.new('RGB', (panels[0].width * 2 + 10, panels[0].height * 2 + 10), (15, 15, 15))
for k, im in enumerate(panels): sheet.paste(im, ((k % 2) * (im.width + 10), (k // 2) * (im.height + 10)))
sheet.save(os.path.join(OUT, 'visibility-berth.png')); print('done')
