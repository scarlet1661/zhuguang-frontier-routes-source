# ART-SHIP-C03 candidate-p15-loading-lighting (Claude): the two 640 px CPU placement views (PIL, cut from the frozen triangles; no renderer).
#   views/p15-plan-640.png     plan: section at Z 100 + the lift in the three states, lamp fixtures, aim lines and the deck-flush lit points
#   views/p15-section-640.png  section at X -770 (through the target): lamp, cone edges, range arc, rays to the platform per state, fixture inset
# Usage: python p15_draw.py <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import p15_common as C
WORK = sys.argv[1]; LAY = C.jl(os.path.join(WORK, 'lighting-layout.json')); D = np.load(os.path.join(WORK, 'draw.npz')); ST = C.jl(os.path.join(WORK, 'loading-light-states.json'))['states']
os.makedirs(os.path.join(WORK, 'views'), exist_ok=True)
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13); SMALL = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 11)
INK, GREY, LIGHT, LAMP, OK, BAD, FAR, DOOR = (30, 32, 36), (120, 124, 130), (190, 194, 200), (226, 140, 20), (40, 150, 70), (200, 50, 50), (150, 150, 150), (60, 110, 190)
def cut(T, axis, v):
    """segments where the plane coordinate[axis] = v cuts the triangles; returns the other two coordinates of both endpoints"""
    d = T[:, :, axis] - v; keep = (d.min(1) < 0) & (d.max(1) > 0); T, d = T[keep], d[keep]; segs = []
    oth = [i for i in range(3) if i != axis]
    for t, dd in zip(T, d):
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            if (dd[i] < 0) != (dd[j] < 0): s = dd[i] / (dd[i] - dd[j]); pts.append((t[i] + (t[j] - t[i]) * s)[oth])
        if len(pts) == 2: segs.append(pts)
    return segs
def posed(state, names):
    ks = C.state_keys(state); out = []
    for nm in names:
        path = C.DOORS[nm][1] if nm in C.DOORS else (C.LIFT.get(nm) or C.SUP[nm]); TT = C.part(nm, path, None if nm in C.DOORS else [])[0]; M = C.ue_matrix(nm, ks); out.append(TT @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(out)
T0 = C.scene(None)[0]; LIFTN = list(C.LIFT); LAMPS = LAY['lights']
# ------------------------------------------------------------------ plan (X right = ship aft to fore, Y up = port at the bottom)
X0, X1, Y0, Y1 = -1120.0, -200.0, -780.0, -80.0; S = 640 / (X1 - X0); H = int(round((Y1 - Y0) * S)) + 40
im = Image.new('RGB', (640, H), (250, 250, 248)); g = ImageDraw.Draw(im); pp = lambda x, y: (float((x - X0) * S), float(40 + (Y1 - y) * S))
for a, b in cut(T0, 2, 100.0): g.line([pp(*a), pp(*b)], fill=GREY, width=1)
for st, col in (('ground', LIGHT), ('extended', LIGHT), ('deck', INK)):
    for a, b in cut(posed(st, LIFTN), 2, -24.0): g.line([pp(*a), pp(*b)], fill=col, width=1)
for a, b in cut(posed('deck', list(C.DOORS)), 2, 100.0): g.line([pp(*a), pp(*b)], fill=DOOR, width=2)
for k in D.files:
    if not k.startswith('deck__') or not k.endswith('loading_lift'): continue
    A = D[k]
    for p, lit in zip(A[::7, :3], A[::7, 3]): x, y = pp(p[0], p[1]); g.point((x, y), fill=OK if lit else BAD)
for l, W in zip(LAMPS, D['fixtures']):
    lp = np.array(l['positionUECm']); ap = np.array(l['aimPointUECm']); g.line([pp(lp[0], lp[1]), pp(ap[0], ap[1])], fill=LAMP, width=2)
    q = [pp(*W[i, :2]) for i in range(20)]; g.polygon(q, outline=LAMP, fill=(255, 220, 160)); x, y = pp(lp[0], lp[1]); g.ellipse([x - 4, y - 4, x + 4, y + 4], outline=LAMP, width=2)
    g.text((x + 7, y - 18), {'loading_lift': '灯 A', 'loading_aisle': '灯 B'}[l['id']], font=FONT, fill=LAMP)
tx, ty = pp(-770, -335); g.line([tx - 6, ty, tx + 6, ty], fill=BAD, width=2); g.line([tx, ty - 6, tx, ty + 6], fill=BAD, width=2)
rx0, ry0 = pp(-1088, -140); rx1, ry1 = pp(-250, -430); g.rectangle([rx0, ry0, rx1, ry1], outline=(150, 90, 200), width=1)
g.text((8, 6), 'P15 平面定位（CPU，只表示安装与遮挡，不代表亮度）  Z 100 剖切 · 货梯 Z −24', font=FONT, fill=INK)
g.text((8, H - 36), '黑：甲板齐平　浅灰：外移/落地　蓝：货门（关）　紫框：契约范围　绿/红点：灯 A 照到/未照到（甲板齐平）', font=SMALL, fill=INK)
bx, by = pp(-340, -700); g.line([bx, by, bx + 100 * S, by], fill=INK, width=2); g.text((bx, by - 16), '1 m', font=SMALL, fill=INK)
g.text((8, H - 20), '船首在右（+X），左舷在下（−Y）', font=SMALL, fill=GREY)
im.save(os.path.join(WORK, 'views', 'p15-plan-640.png'))
# ------------------------------------------------------------------ section at X -770 (Y left = port, Z up)
Y0, Y1, Z0, Z1 = -780.0, -100.0, -290.0, 420.0; S = 640 / (Y1 - Y0); H = int(round((Z1 - Z0) * S)) + 40
im = Image.new('RGB', (640, H), (250, 250, 248)); g = ImageDraw.Draw(im); pp = lambda y, z: (float((y - Y0) * S), float(40 + (Z1 - z) * S))
XC = -770.0
for a, b in cut(T0, 0, XC): g.line([pp(*a), pp(*b)], fill=GREY, width=1)
for a, b in cut(posed('deck', ['SM_C03_CargoDoor_Aft']), 0, XC): g.line([pp(*a), pp(*b)], fill=DOOR, width=2)
ks = C.state_keys('deck');
for st, col in (('extended', FAR), ('ground', FAR), ('deck', INK)):
    for a, b in cut(posed(st, LIFTN + list(C.SUP)), 0, XC): g.line([pp(*a), pp(*b)], fill=col, width=2)
la = next(l for l in LAMPS if l['id'] == 'loading_lift'); lp = np.array(la['positionUECm']); dv = np.array(la['directionUE']); half = math.radians(la['light']['coneDegrees'] / 2); rng = la['light']['rangeCm']
ang = math.atan2(dv[2], dv[1])
for s_ in (-1, 1):
    a2 = ang + s_ * half; e = lp[1:] + rng * np.array([math.cos(a2), math.sin(a2)]); g.line([pp(*lp[1:]), pp(*e)], fill=(240, 190, 120), width=1)
arc = [pp(*(lp[1:] + rng * np.array([math.cos(ang + t), math.sin(ang + t)]))) for t in np.linspace(-half, half, 60)]; g.line(arc, fill=(240, 190, 120), width=1)
for st, key in (('deck', 'deck|aftDoor_t1|foreDoor_t0'), ('extended', 'extended|aftDoor_t1|foreDoor_t0'), ('ground', 'ground|aftDoor_t1|foreDoor_t0')):
    A = D['%s__SM_C03_CargoLift_Platform__loading_lift' % st]; sel = A[np.abs(A[:, 0] - XC) < 2.5]; sel = sel[np.argsort(sel[:, 1])]
    for p, lit in zip(sel[::max(1, len(sel) // 9), :3], sel[::max(1, len(sel) // 9), 3]):
        d = np.linalg.norm(p - lp); col = OK if lit else (FAR if d > rng else BAD); g.line([pp(*lp[1:]), pp(p[1], p[2])], fill=col, width=1)
x, y = pp(*lp[1:]); g.ellipse([x - 4, y - 4, x + 4, y + 4], fill=LAMP)
tx, ty = pp(-335, -22); g.line([tx - 6, ty, tx + 6, ty], fill=BAD, width=2); g.line([tx, ty - 6, tx, ty + 6], fill=BAD, width=2)
for st, (yy, zz) in (('甲板齐平', (-340, -10)), ('外移', (-600, -10)), ('落地', (-600, -240))): g.text(pp(yy - 40, zz + 30), st, font=SMALL, fill=INK)
g.text((8, 6), 'P15 剖面 X −770（CPU，只表示安装与遮挡，不代表亮度）', font=FONT, fill=INK)
g.text((8, 24), '灯 A：绿线照到　红线被挡　灰线超出 600 cm 量程　橙线：130° 光锥与量程', font=SMALL, fill=INK)
bx, by = pp(-760, -280); g.line([bx, by, bx + 100 * S, by], fill=INK, width=2); g.text((bx, by - 16), '1 m', font=SMALL, fill=INK)
# inset: the fixture seat, x8
IW, IH, SC = 200, 120, 8.0; ix, iy = 640 - IW - 8, H - IH - 8; inset = Image.new('RGB', (IW, IH), (255, 255, 255)); ig = ImageDraw.Draw(inset); ic = lambda y, z: (IW / 2 + (y - lp[1]) * SC, IH / 2 - (z - lp[2] - 2.5) * SC)
for a, b in cut(T0, 0, XC + 0.07): ig.line([ic(*a), ic(*b)], fill=GREY, width=2)
import tri_kit as TK
W = D['fixtures'][[l['id'] for l in LAMPS].index('loading_lift')]; FXM = C.jl(C.P('candidate-p12-cabin-fixtures', 'data', 'fixtures.json'))['meshes']['SM_C03_Fixture_Panel']
for a, b in cut(TK.tri_of(W, FXM['F']), 0, XC + 0.07): ig.line([ic(*a), ic(*b)], fill=LAMP, width=2)
cx, cy = ic(*lp[1:]); ig.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=LAMP); ig.line([cx, cy, cx + dv[1] * 50, cy - dv[2] * 50], fill=OK, width=1)
ig.line([8, IH - 10, 8 + 2 * SC, IH - 10], fill=INK, width=2); ig.text((8, IH - 26), '2 cm', font=SMALL, fill=INK); ig.text((6, 4), '灯 A 安装 ×8：衬板 / 灯具 / 光点', font=SMALL, fill=INK)
im.paste(inset, (ix, iy)); g.rectangle([ix, iy, ix + IW - 1, iy + IH - 1], outline=INK)
im.save(os.path.join(WORK, 'views', 'p15-section-640.png'))
for f in ('p15-plan-640.png', 'p15-section-640.png'): print(f, Image.open(os.path.join(WORK, 'views', f)).size)
