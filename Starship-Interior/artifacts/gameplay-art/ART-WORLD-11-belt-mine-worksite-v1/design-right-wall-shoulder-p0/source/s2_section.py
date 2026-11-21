# 砾环 right wall N1-N3 broken-rock block (v12): engineering section (design draft) through the block at site y = YSEC, x-z plane, site metres,
# with the receding back wall of the far notch (y = YBACK) projected as a dashed outline, and a plan inset at z = ZP.
# Original solid = behind the first rock00 hit from +x at each z and below the first hit from above at each x; new = original minus cutters.
# Usage: python s2_section.py <params.json> <out png> [y] [yback]
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(os.path.dirname(HERE), 'drift'); sys.path.insert(0, D); import g1_scene as G
ARGV = sys.argv[:]; sys.argv = [sys.argv[0]]; import g6_limit as L6
PR = json.load(open(ARGV[1])); OUT = ARGV[2]; YSEC = float(ARGV[3]) if len(ARGV) > 3 else -70.0; YBACK = float(ARGV[4]) if len(ARGV) > 4 else -90.0
S = G.scene(); R = S['foundation574/rock00']; cam = G.cameras()['approach-near']; NB = PR['numbers']
CUT = [dict(n=np.array([p[:3] for p in c['planes']], float), d=np.array([p[3] for p in c['planes']], float)) for c in PR['cutters']]
for c in CUT: L = np.linalg.norm(c['n'], axis=1); c['n'] /= L[:, None]; c['d'] /= L
def inside(P):
    m = np.zeros(len(P), bool)
    for c in CUT: m |= ((P @ c['n'].T) <= c['d'][None] + 1e-6).all(1)
    return m
XR, ZR, ST = (215.0, 345.0), (-86.0, 6.0), 0.2
zs = np.arange(ZR[0], ZR[1], ST); xs = np.arange(XR[0], XR[1], ST); X, Z = np.meshgrid(xs, zs)
def section(y):
    O = np.stack([np.full(len(zs), 700.0), np.full(len(zs), y), zs], 1); t, _ = L6.first_hit(O, np.tile([[-1.0, 0, 0]], (len(O), 1)), R); sx = 700 - t
    O = np.stack([xs, np.full(len(xs), y), np.full(len(xs), 60.0)], 1); t, _ = L6.first_hit(O, np.tile([[0, 0, -1.0]], (len(O), 1)), R); sz = 60 - t
    orig = (X <= sx[:, None]) & (Z <= sz[None, :]); new = orig & ~inside(np.stack([X.ravel(), np.full(X.size, y), Z.ravel()], 1)).reshape(X.shape)
    return orig, new
orig, newm = section(YSEC); origB, newB = section(YBACK)
Wd, Hd = 1280, 720; img = Image.new('RGB', (Wd, Hd), (246, 245, 241)); dr = ImageDraw.Draw(img)
FT = r'C:\Windows\Fonts\msyh.ttc'; f13, f16, f18, f22 = (ImageFont.truetype(FT, k) for k in (13, 16, 18, 22))
L0, T0, SC = 70, 62, 6.6
def px(x, z): return L0 + (x - XR[0]) * SC, T0 + (ZR[1] - z) * SC
rgb = np.full(X.shape + (3,), 246, np.uint8); rgb[orig & ~newm] = (226, 196, 170); rgb[newm] = (150, 150, 146)
img.paste(Image.fromarray(rgb[::-1]).resize((int(len(xs) * ST * SC), int(len(zs) * ST * SC)), Image.NEAREST), (L0, T0))
def edges(mask):
    e = np.zeros_like(mask); e[1:] |= mask[1:] != mask[:-1]; e[:, 1:] |= mask[:, 1:] != mask[:, :-1]; return e
for iz, ix in zip(*np.nonzero(edges(orig))): x, y = px(xs[ix], zs[iz]); dr.rectangle([x - .8, y - .8, x + .8, y + .8], fill=(170, 110, 70))
for iz, ix in zip(*np.nonzero(edges(newm))): x, y = px(xs[ix], zs[iz]); dr.rectangle([x - 1.2, y - 1.2, x + 1.2, y + 1.2], fill=(40, 40, 40))
eb = edges(newB)
for k, (iz, ix) in enumerate(zip(*np.nonzero(eb))):
    if (ix + iz) % 6 < 3: x, y = px(xs[ix], zs[iz]); dr.rectangle([x - 1, y - 1, x + 1, y + 1], fill=(40, 90, 160))
for x in range(220, 345, 10):
    a, b = px(x, ZR[0]); dr.line([a, b, a, b + 6], fill=(90, 90, 90)); dr.text((a - 12, b + 8), '%d' % x, font=f13, fill=(80, 80, 80))
for z in range(-80, 6, 10):
    a, b = px(XR[0], z); dr.line([a - 6, b, a, b], fill=(90, 90, 90)); dr.text((a - 36, b - 9), '%d' % z, font=f13, fill=(80, 80, 80))
dr.text((px(XR[1], ZR[0])[0] - 76, px(XR[1], ZR[0])[1] - 22), 'x（米）→ 机位', font=f13, fill=(80, 80, 80)); dr.text((L0 - 40, T0 - 20), 'z（米）', font=f13, fill=(80, 80, 80))
def frontx(mask, z):
    iz = np.argmin(np.abs(zs - z)); r = np.nonzero(mask[iz])[0]; return float(xs[r.max()]) if len(r) else np.nan
def topz(mask, x):
    ix = np.argmin(np.abs(xs - x)); r = np.nonzero(mask[:, ix])[0]; return float(zs[r.max()]) if len(r) else np.nan
FN = np.array([frontx(newm, z) for z in zs]); FB = np.array([frontx(newB, z) for z in zs])
mid = (zs < -25) & (zs > -55); x_front = float(np.nanmedian(FN[mid])); x_back = float(np.nanmedian(FB[mid]))
z_edge = topz(newm, x_front - 0.6); z_foot = float(zs[(FN > x_front + 3) & (zs < -45)].max()) if ((FN > x_front + 3) & (zs < -45)).any() else np.nan
x_pad = NB['padEdge'][0]; z_pad = topz(newm, x_pad - 1)
def lab(p_from, p_to, text, col=(20, 20, 20)):
    a = px(*p_from); b = px(*p_to); dr.line([a, b], fill=col, width=2); dr.ellipse([a[0] - 4, a[1] - 4, a[0] + 4, a[1] + 4], fill=col)
    dr.text((b[0] + 6, b[1] - 12), text, font=f18, fill=col)
lab(((x_pad + x_front) / 2, topz(newm, (x_pad + x_front) / 2)), ((x_pad + x_front) / 2 - 40, 3), '岩台顶面：坪边下露出，朝机位倾斜，顺视线读回洞口')
a = px(x_pad, z_pad); dr.ellipse([a[0] - 5, a[1] - 5, a[0] + 5, a[1] + 5], outline=(150, 60, 40), width=2); dr.text((a[0] - 70, a[1] + 26), '坪边 x %.0f（原处）' % x_pad, font=f16, fill=(150, 60, 40))
lab((x_front, -36), (x_front + 12, -22), '前块侧面 x %.0f，厚 %.0f m（z %.0f…%.0f）' % (x_front, z_edge - z_foot, z_edge, z_foot))
lab((x_back, -40), (x_back - 30, -73), '后壁：缺口 y %.0f 处退到 x %.0f，被前块遮住一段（蓝虚线）' % (YBACK, x_back), col=(40, 90, 160))
lab((x_front + 6, z_foot), (x_front + 14, -68), '底座顶面 z %.0f（原 V 沟一并削去）' % z_foot)
a = px(XR[0] + 1, z_pad + 3); dr.text((a[0] + 4, a[1] - 26), '← 平地向后通往远处泊位（原处未动，中间留空）', font=f16, fill=(70, 70, 70))
ex, ez = cam['eye'][0], cam['eye'][2]; zl = lambda x: ez + (x - ex) * (z_edge - ez) / (x_front - ex)
dr.line([px(344, zl(344)), px(x_front + 0.5, zl(x_front + 0.5))], fill=(60, 110, 170), width=2); dr.text((px(344, zl(344))[0] - 270, px(344, zl(344))[1] - 22), '视线：734 m 进港机位（x %.0f，z %.1f）' % (ex, ez), font=f13, fill=(60, 110, 170))
# plan inset at z = ZP; y right-to-left as on screen, camera at the bottom
ZP = -40.0; PY = (-30.0, -104.0); PXR = (236.0, 330.0); PS = 3.2; PL, PT = 950, 140
ys_p = np.arange(PY[1], PY[0], 0.4); xs_p = np.arange(PXR[0], PXR[1], 0.4)
O = np.stack([np.full(len(ys_p), 700.0), ys_p, np.full(len(ys_p), ZP)], 1); t, _ = L6.first_hit(O, np.tile([[-1.0, 0, 0]], (len(O), 1)), R); SXp = 700 - t
XX, YY = np.meshgrid(xs_p, ys_p); op = XX <= SXp[:, None]; npm = op & ~inside(np.stack([XX.ravel(), YY.ravel(), np.full(XX.size, ZP)], 1)).reshape(XX.shape)
def pp(x, y): return PL + (PY[0] - y) * PS, PT + (x - PXR[0]) * PS
for iy in range(len(ys_p)):
    for ix in range(len(xs_p)):
        if op[iy, ix]:
            a = pp(xs_p[ix], ys_p[iy]); dr.rectangle([a[0], a[1], a[0] + 0.4 * PS, a[1] + 0.4 * PS], fill=(150, 150, 146) if npm[iy, ix] else (226, 196, 170))
dr.rectangle([PL, PT, PL + (PY[0] - PY[1]) * PS, PT + (PXR[1] - PXR[0]) * PS], outline=(90, 90, 90))
for k, (yv, col, nm) in enumerate(((YSEC, (150, 60, 40), '剖切 y %.0f' % YSEC), (YBACK, (40, 90, 160), '后壁 y %.0f' % YBACK))):
    a, b = pp(PXR[0], yv), pp(PXR[1], yv); dr.line([a, b], fill=col, width=2); dr.text((a[0] + 3, a[1] + 2 + 18 * k), nm, font=f13, fill=col)
for nm, yv in (('N1', -40.0), ('N2', -66.0), ('N3', -90.0)):
    a = pp(PXR[1], yv); dr.text((a[0] - 8, a[1] + 4), nm, font=f13, fill=(60, 60, 60))
dr.text((PL, PT - 44), '平面 z = %.0f（机位在下，左右同画面）' % ZP, font=f16, fill=(30, 30, 30))
dr.text((PL, PT - 22), '左端斜面并回母岩；右端缺口露出后壁', font=f13, fill=(60, 60, 60))
dr.text((L0, 14), '砾环右壁下段 N1–N3 · 洞口断岩经前块剖面 y = %.0f m（站点米）· 设计稿，未建模' % YSEC, font=f22, fill=(20, 20, 20))
lx, ly = 950, 470
for col, tx in (((150, 150, 146), '保留岩体（新轮廓 黑线）'), ((226, 196, 170), '退去体积（原轮廓 褐线）')):
    dr.rectangle([lx, ly, lx + 22, ly + 16], fill=col, outline=(60, 60, 60)); dr.text((lx + 30, ly - 3), tx, font=f16, fill=(30, 30, 30)); ly += 26
dr.line([lx, ly + 8, lx + 22, ly + 8], fill=(40, 90, 160), width=3); dr.text((lx + 30, ly - 3), '缺口处后壁新轮廓（y %.0f，投影）' % YBACK, font=f16, fill=(30, 30, 30)); ly += 26
for tx in ('只在原外包络内退体积，不加岩体、碎石或设备', '泊位、坪边净空、材质、机位与曝光不动', '来源：Foreground660 实测网格 + 切体 params.json', '暗面只来自实际遮挡（星光方向 MAIN714 拟合）'):
    dr.text((lx, ly + 6), tx, font=f13, fill=(60, 60, 60)); ly += 20
img.save(OUT)
json.dump(dict(y=YSEC, yBack=YBACK, frontFaceX=x_front, frontEdgeZ=z_edge, plinthTopZ=z_foot, blockThicknessM=round(z_edge - z_foot, 1), backWallX=x_back,
               frontOverBackM=round(x_front - x_back, 1), padEdge=[x_pad, z_pad], removedAreaM2=round(float((orig & ~newm).sum() * ST * ST), 1), addedSolidCells=int((newm & ~orig).sum()),
               planZ=ZP, planRemovedM2=round(float((op & ~npm).sum() * 0.16), 1)), open(OUT[:-4] + '.json', 'w'), indent=1)
print('ok', x_front, z_edge, z_foot, x_back)
