# MAIN708 (Claude): three-pose sheet (review, annotated): for parked -43.60 / pick -150 / place -115.7 a vertical section in the slewing frame
# through the beam-side cheek (t = +0.75 m from the truss plane), r (out along the boom) vs z, cutting the rotating set (turret, boom heel,
# outrigger, cheek, pin, lower chord) and the FIXED mast and x -32 beam as they fall in that plane, plus a plan inset; and the mouth 720p
# before / after crops (CPU, labelled). Usage: python d1_sheet.py <MAIN701 src> <MAIN701 fbx> <heel.npz> <heel.json> <before png> <after png> <out png>
import sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, FBX701, HN, HJ, BEF, AFT, OUTP = sys.argv[1:8]; sys.dont_write_bytecode = True; sys.path.insert(0, SRC); import c0_common as C
Y = C.Yard(FBX701); P = Y.P; H = np.load(HN); NEW, NG = H['NEW'], H['NG'].astype(str); R = json.load(open(HJ)); AX = np.array([-32.0, -71.0]); TH0 = R['parkedAzimuthDeg']
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 14); FB = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 19); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 12)
W = Image.new('RGB', (1560, 1500), (250, 250, 247)); d = ImageDraw.Draw(W)
d.text((20, 12), 'MAIN708 · 南堆场吊机随转座下弦根部支座 · 三姿态剖视（随转座坐标，剖切面在近横梁一侧侧板中面 t = +0.75 m）与 mouth 720p 静姿对照（CPU 图）', fill=(20, 20, 20), font=FB)
ROT = {'turret': P[444:468], 'boom': P[468:480], 'outrigger': NEW[NG == 'outrigger'], 'cheek': NEW[NG == 'cheek'], 'pin': NEW[NG == 'pin'], 'lowerChord': NEW[NG == 'lowerChord'], 'diag': P[924:972]}
FIX = {'mast': P[48:60], 'beam': P[R['beamFaces']]}
col = {'turret': (60, 60, 60), 'boom': (200, 140, 30), 'outrigger': (40, 40, 40), 'cheek': (40, 40, 40), 'pin': (40, 40, 40), 'lowerChord': (200, 140, 30), 'diag': (200, 140, 30), 'mast': (120, 120, 200), 'beam': (40, 90, 200)}
def frame(th):
    a = math.radians(th); rad = np.array([math.cos(a), math.sin(a), 0.0]); tg = np.array([-math.sin(a), math.cos(a), 0.0]); return rad, tg
def rot(X, dth):
    a = math.radians(dth); c, s = math.cos(a), math.sin(a); Rm = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]); return (X - np.r_[AX, 0]) @ Rm.T + np.r_[AX, 0]
def slice_plane(T, n, d0):
    segs = []
    for t in T:
        s = t @ n - d0; pts = []
        for i in range(3):
            p, q = t[i], t[(i + 1) % 3]; sp, sq = s[i], s[(i + 1) % 3]
            if abs(sp) < 1e-12: pts.append(p)
            if sp * sq < 0: pts.append(p + (q - p) * (sp / (sp - sq)))
        if len(pts) >= 2: segs.append((pts[0], pts[1]))
    return segs
def cline(a, b, rect, fill, width):
    (x0_, y0_, x1_, y1_) = rect; t0, t1 = 0.0, 1.0; dx, dy = b[0] - a[0], b[1] - a[1]
    for pp, qq in ((-dx, a[0] - x0_), (dx, x1_ - a[0]), (-dy, a[1] - y0_), (dy, y1_ - a[1])):
        if pp == 0:
            if qq < 0: return
            continue
        r = qq / pp
        if pp < 0: t0 = max(t0, r)
        else: t1 = min(t1, r)
        if t0 > t1: return
    d.line([(a[0] + dx * t0, a[1] + dy * t0), (a[0] + dx * t1, a[1] + dy * t1)], fill=fill, width=width)
POS = [('现停姿 −43.60°', TH0), ('西侧取料 −150°', -150.0), ('W1 落料 −115.7°', -115.7)]
r0, r1, z0, z1, sc = -2.5, 6.5, 31.0, 40.0, 40; pw = int((r1 - r0) * sc); ph = int((z1 - z0) * sc)
for k, (lab, th) in enumerate(POS):
    ox, oy = 20 + k * (pw + 40), 60; rad, tg = frame(th); O = np.r_[AX, 0.0]; n = tg; d0 = O @ tg + 0.75
    Xr = lambda p: ox + ((p - O) @ rad - r0) * sc; Zr = lambda p: oy + (z1 - p[2]) * sc
    d.rectangle([ox, oy, ox + pw, oy + ph], outline=(200, 200, 195)); d.text((ox + 4, oy + 4), lab, fill=(20, 20, 20), font=F)
    for zz in range(int(z0), int(z1) + 1): d.line([(ox, oy + (z1 - zz) * sc), (ox + 6, oy + (z1 - zz) * sc)], fill=(150, 150, 150)); d.text((ox + 8, oy + (z1 - zz) * sc - 7), str(zz), fill=(130, 130, 130), font=FS)
    for rv in range(int(r0) + 1, int(r1) + 1): d.line([(ox + (rv - r0) * sc, oy + ph), (ox + (rv - r0) * sc, oy + ph - 6)], fill=(150, 150, 150)); d.text((ox + (rv - r0) * sc - 4, oy + ph + 2), str(rv), fill=(130, 130, 130), font=FS)
    d.line([(ox + (0 - r0) * sc, oy), (ox + (0 - r0) * sc, oy + ph)], fill=(200, 60, 60), width=1); d.text((ox + (0 - r0) * sc + 3, oy + 22), '回转轴', fill=(200, 60, 60), font=FS)
    dth = th - TH0
    RECT = (ox, oy, ox + pw, oy + ph)
    for nm, T in list(ROT.items()):
        for p, q in slice_plane(rot(T.reshape(-1, 3), dth).reshape(-1, 3, 3), n, d0): cline((Xr(p), Zr(p)), (Xr(q), Zr(q)), RECT, col[nm], 3)
    for nm, T in FIX.items():
        for p, q in slice_plane(T, n, d0): cline((Xr(p), Zr(p)), (Xr(q), Zr(q)), RECT, col[nm], 3)
        # also the beam / mast outline projected along t (dashed) to show where they sit relative to the plane
    BLO, BHI = np.array(R['beamBox'][0]), np.array(R['beamBox'][1])
    # beam footprint in this frame: r range and t range at its nearest approach (text)
    cl = R['clearanceAtPoses'][['parked', 'pick_minus150', 'place_minus115p7'][k]]
    d.text((ox + 4, oy + ph + 18), '新增面距立柱 %.3f m，距 x −32 横梁 %.3f m' % (cl['mastM'], cl['beamM']), fill=(150, 30, 20), font=F)
    j = R['joints'][['parked', 'pick_minus150', 'place_minus115p7'][k]]
    d.text((ox + 4, oy + ph + 38), '接点1 挂梁锚点在转座内：%s\n接点2 销心在下弦轴上：偏差 %.0f m' % ('是' if j['J1_insideTurretSameTransform'] else '否', j['J2_onChordAxis_distM']), fill=(40, 40, 40), font=FS)
    # plan inset
    px0, py0, psc = ox + 20, oy + ph + 80, 30; pr = 6.5
    PX = lambda p: px0 + (p[0] - (AX[0] - pr)) * psc; PY = lambda p: py0 + ((AX[1] + pr) - p[1]) * psc
    d.rectangle([px0, py0, px0 + 2 * pr * psc, py0 + 2 * pr * psc], outline=(200, 200, 195)); d.text((px0 + 4, py0 + 4), '平面（站点米，北 = +Y 向上）', fill=(40, 40, 40), font=FS)
    def poly(T, c, w=1, fill=None):
        for t in T:
            pts = [(PX(p), PY(p)) for p in t]
            if fill: d.polygon(pts, fill=fill)
            else: d.line(pts + [pts[0]], fill=c, width=w)
    bx = [max(BLO[0], AX[0] - pr), max(BLO[1], AX[1] - pr), min(BHI[0], AX[0] + pr), min(BHI[1], AX[1] + pr)]
    d.rectangle([PX([bx[0], bx[3]]), PY([bx[0], bx[3]]), PX([bx[2], bx[1]]), PY([bx[2], bx[1]])], fill=(160, 190, 235)); d.text((PX([bx[2] + 0.1, AX[1] - pr + 0.3]), PY([0, AX[1] - pr + 0.6])), 'x −32 横梁（顶 37.45）', fill=(40, 90, 200), font=FS)
    mlo, mhi = R['mastBox']; d.rectangle([PX([mlo[0], mhi[1]]), PY([mlo[0], mhi[1]]), PX([mhi[0], mlo[1]]), PY([mhi[0], mlo[1]])], fill=(190, 190, 225))
    for nm, c in (('turret', (90, 90, 90)), ('outrigger', (30, 30, 30)), ('cheek', (30, 30, 30)), ('pin', (30, 30, 30))):
        T = rot(ROT[nm].reshape(-1, 3), dth).reshape(-1, 3, 3); poly(T, c, 1)
    ch = rot(np.array([H['PIN'], H['PIN'] + (np.array([3.785, -105.081, 43.298]) - H['PIN']) * 0.12]), dth); cline((PX(ch[0]), PY(ch[0])), (PX(ch[1]), PY(ch[1])), (px0, py0, px0 + 2 * pr * psc, py0 + 2 * pr * psc), (200, 140, 30), 4)
    d.ellipse([PX(np.r_[AX, 0]) - 3, PY(np.r_[AX, 0]) - 3, PX(np.r_[AX, 0]) + 3, PY(np.r_[AX, 0]) + 3], fill=(200, 60, 60))
yy = 60 + ph + 80 + int(13 * 30) + 20
A = R['clearanceArc']; ex = R['expectedJointContacts']
T = ['取料至落料弧（−150° → −115.7°，0.05° 步，面取样 2 cm，误差界 = 半对角 + r·半步）新增面最小净距：',
     '  对 x −32 横梁：挂梁 %.3f m（%.2f°，确定下限 %.3f；挂梁底 37.65 高出梁顶 37.45 的竖向间隙）；侧板 %.3f m（%.2f°，下限 %.3f）；销 %.3f m；新下弦 %.3f m。' % (A['beamXminus32']['outrigger']['minM'], A['beamXminus32']['outrigger']['atDeg'], A['beamXminus32']['outrigger']['certainLowerM'], A['beamXminus32']['cheek']['minM'], A['beamXminus32']['cheek']['atDeg'], A['beamXminus32']['cheek']['certainLowerM'], A['beamXminus32']['pin']['minM'], A['beamXminus32']['lowerChord_r<12']['minM']),
     '  对固定立柱：挂梁 %.3f m（下限 %.3f）；侧板 %.3f m；销 %.3f m；新下弦 %.3f m。MAIN702 的 0.5924 m 是旧臂根对横梁的下界，不适用于本件。' % (A['mast']['outrigger']['minM'], A['mast']['outrigger']['certainLowerM'], A['mast']['cheek']['minM'], A['mast']['pin']['minM'], A['mast']['lowerChord_r<12']['minM']),
     '预期接合面（随动件之间，单列不计入净距）：挂梁内端 0.40 m 埋入转座、顶面在主臂根盒内；侧板上端伸入挂梁 0.25 m；销穿两侧板（两端各露 5 cm）；新下弦起点在销内。',
     '图例：灰 / 黑 = 转座、挂梁、侧板、销（随动，槽 StructureDark）；橙 = 主臂、下弦、斜撑（随动，槽 HazardAmber）；紫 = 固定立柱；蓝 = x −32 横梁（固定）；红线 = 回转轴。']
for t in T: d.text((20, yy), t, fill=(150, 30, 20) if t.startswith(('取料', '预期')) else (40, 40, 40), font=F); yy += 24
b = Image.open(BEF).convert('RGB'); a = Image.open(AFT).convert('RGB'); box = (895, 180, 995, 255); cb, ca = b.crop(box), a.crop(box); w, h = cb.size
yy += 8; d.text((20, yy), 'MAIN701 mouth 720p 同机位（左：工程普通客户端实拍 MAIN701；右：本件 CPU 合成，仅改动处替换；×5 最近邻）', fill=(40, 40, 40), font=F); yy += 22
W.paste(cb.resize((w * 5, h * 5), Image.NEAREST), (20, yy)); W.paste(ca.resize((w * 5, h * 5), Image.NEAREST), (20 + w * 5 + 20, yy)); W.paste(cb, (20 + w * 10 + 50, yy)); W.paste(ca, (20 + w * 11 + 60, yy))
d.text((20 + w * 10 + 50, yy + h + 6), '原大 1:1（前 / 后）', fill=(40, 40, 40), font=FS)
W = W.crop((0, 0, 1560, min(1500, yy + h * 5 + 20))); W.save(OUTP); print('SHEET_OK', W.size)
