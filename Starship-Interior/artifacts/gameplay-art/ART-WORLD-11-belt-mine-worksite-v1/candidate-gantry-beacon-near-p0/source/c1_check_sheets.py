# MAIN666 check + sheets: (1) re-read the candidate FBX: the 36 StructureDark polygons equal to the source LOD2 ones (positions, normals, UV, tangents,
# binormals, smoothing), slot names / order unchanged, the head inside the source head envelope, outward winding, no degenerate triangle;
# (2) the 720p same-camera CPU pair at the 180 m cockpit view (unannotated frames, captions outside), a 4x crop sheet for review, frame metrics
# (orange px per lamp, rim / band rows) and the switch distance where the 40 cm rim falls under 1 px.   Usage: python c1_check_sheets.py <build dir> <render dir> <out dir>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
BD, RN, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
BR = json.load(open(os.path.join(BD, 'build-report.json'), encoding='utf-8')); SRC = os.path.join(GAME, *BR['source']['path'].split('/')); CAND = os.path.join(BD, *BR['candidate']['path'].split('/'))
def load(p):
    d = K.read(p); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [n for n in o.kids if n.name == 'Geometry'][0]; A = lambda n: K.value(n.props[0]); r = {}
    r['V'] = A(g.one('Vertices')).reshape(-1, 3); P = A(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; r['T'] = P.reshape(-1, 3); ln = g.one('LayerElementNormal'); r['N'] = A(ln.one('Normals')).reshape(-1, 3)[A(ln.one('NormalsIndex'))]
    lu = g.one('LayerElementUV'); r['UV'] = A(lu.one('UV')).reshape(-1, 2)[A(lu.one('UVIndex'))]; r['TA'] = A(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3); r['BI'] = A(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3)
    r['M'] = A(g.one('LayerElementMaterial').one('Materials')); r['S'] = A(g.one('LayerElementSmoothing').one('Smoothing')); r['mats'] = [K.value(m.props[1]).split(b'\x00')[0].decode() for m in o.kids if m.name == 'Material']
    r['model'] = [K.value(m.props[1]).split(b'\x00')[0].decode() for m in o.kids if m.name == 'Model']; return r
S0, S1 = load(SRC), load(CAND); d0 = np.where(S0['M'] == 0)[0]; d1 = np.arange(len(d0)); c0 = np.array([3 * f + j for f in d0 for j in range(3)]); c1 = np.arange(3 * len(d0))
CK = {'triangles': [int(len(S0['T'])), int(len(S1['T']))], 'slots': {'source': S0['mats'], 'candidate': S1['mats'], 'same': S0['mats'] == S1['mats']}, 'model': S1['model'],
      'keptDark': {'count': int(len(d0)), 'positions': bool(np.array_equal(S0['V'][S0['T'][d0]], S1['V'][S1['T'][d1]])), 'normals': bool(np.array_equal(S0['N'][c0], S1['N'][c1])), 'uv': bool(np.array_equal(S0['UV'][c0], S1['UV'][c1])),
                   'tangents': bool(np.array_equal(S0['TA'][c0], S1['TA'][c1])), 'binormals': bool(np.array_equal(S0['BI'][c0], S1['BI'][c1])), 'smoothing': bool(np.array_equal(S0['S'][d0], S1['S'][d1])), 'slot': bool(np.all(S1['M'][d1] == 0))}}
H = S1['V'][S1['T'][len(d0):]]; R = np.hypot(H[..., 0], H[..., 1]); src_head = S0['V'][S0['T'][S0['M'] == 1]]
CK['envelope'] = {'headRmaxCm': round(float(R.max()), 3), 'headZcm': [round(float(H[..., 2].min()), 3), round(float(H[..., 2].max()), 3)], 'sourceHeadRmaxCm': round(float(np.hypot(src_head[..., 0], src_head[..., 1]).max()), 3), 'sourceHeadZcm': [round(float(src_head[..., 2].min()), 3), round(float(src_head[..., 2].max()), 3)]}
cr = np.cross(H[:, 1] - H[:, 0], H[:, 2] - H[:, 0]); c2 = (cr ** 2).sum(1); n = BR['windingSign'] * cr / np.sqrt(c2)[:, None]; cen = H.mean(1)
out = []
for i in range(len(H)):
    radial = np.array([cen[i][0], cen[i][1], 0.0]); out.append(n[i] @ radial >= -1e-6 or abs(n[i][2]) > 0.95)
CK['head'] = {'minCross2': float(c2.min()), 'degenerate': int((c2 < 1e-8).sum()), 'outwardOrFlat': int(sum(out)), 'of': int(len(H)), 'bySlot': BR['triangles']['bySlot']}
CK['allPassed'] = bool(CK['slots']['same'] and all(CK['keptDark'][k] for k in ('positions', 'normals', 'uv', 'tangents', 'binormals', 'smoothing', 'slot')) and CK['envelope']['headRmaxCm'] <= CK['envelope']['sourceHeadRmaxCm'] + 1e-6
                       and CK['envelope']['headZcm'][0] >= CK['envelope']['sourceHeadZcm'][0] - 1e-6 and CK['envelope']['headZcm'][1] <= CK['envelope']['sourceHeadZcm'][1] + 1e-6 and CK['head']['degenerate'] == 0 and CK['head']['outwardOrFlat'] == CK['head']['of'])
json.dump(CK, open(os.path.join(OUT, 'check-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
# ---------------------------------------------------------------- frames
b = Image.open(os.path.join(RN, 'beacon_mouth_before_720.png')).convert('RGB'); a = Image.open(os.path.join(RN, 'beacon_mouth_after_720.png')).convert('RGB'); B_, A_ = np.asarray(b, float), np.asarray(a, float)
orange = lambda X: (X[..., 0] > 150) & (X[..., 1] < 150) & (X[..., 0] - X[..., 2] > 80)
EYE = np.array([171.42961, -0.11638, 3.185]); M = {}
for nm, box, row in (('reuse05', (130, 60, 200, 135), (43.0, 75.0, 43.0)), ('reuse04', (330, 180, 375, 225), (-43.0, 75.0, 43.0))):
    x0, y0, x1, y1 = box; ob, oa = orange(B_[y0:y1, x0:x1]), orange(A_[y0:y1, x0:x1]); ys, xs = np.where(oa); cx = int(np.median(xs)) + x0; col = A_[y0:y1, cx]
    dist = float(np.linalg.norm(np.array([row[0], row[1], row[2] + 1.5]) - EYE)); pxm = (640 / math.tan(math.radians(38))) / dist
    M[nm] = {'distanceM': round(dist, 1), 'pxPerM': round(pxm, 2), 'orangePx': [int(ob.sum()), int(oa.sum())], 'rimBandPx': round(0.40 * pxm, 2), 'glassBandPx': round(0.40 * pxm, 2), 'cupPx': round(0.90 * pxm, 2),
              'centreColumnLumaAfter': [round(float(c @ [0.2126, 0.7152, 0.0722]), 1) for c in col]}
SW = {'cockpitFov76_rim1pxAtM': round(0.40 * (640 / math.tan(math.radians(38))), 0), 'externalFov52_rim1pxAtM': round(0.40 * (640 / math.tan(math.radians(26))), 0), 'recommendedSwitchM': 300,
      'why': 'the 40 cm rim is ~2 px at the 154 m lamp and falls under 1 px near 330 m in the 76 deg cockpit view (525 m in the 52 deg external views); switch back to the installed head beyond 300 m so 734 m and 2.04 km keep the full orange shape'}
json.dump({'lamps': M, 'switch': SW}, open(os.path.join(OUT, 'frame-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
sh = Image.new('RGB', (1280 * 2 + 24, 720 + 92), (18, 24, 28)); d = ImageDraw.Draw(sh); sh.paste(b, (0, 86)); sh.paste(a, (1304, 86))
d.text((10, 8), '雪鸮驾驶座距港 180 m（RockStation614/snowowl/720/mouth.png 原机位）· 720p 原大 · CPU 预览，同机位同光照（暗场，接近原图），非实拍', font=F(21), fill=(240, 240, 240))
d.text((6, 52), 'CPU 前：现装 LOD2 灯头（4.25 m 60 面球）', font=F(18), fill=(220, 220, 220)); d.text((1310, 52), 'CPU 后：近景私有灯头（底座杯 + 透光带 + 40 cm 罩沿 + 灯罩），立柱 / 横梁原样', font=F(18), fill=(255, 200, 120))
sh.save(os.path.join(OUT, 'pair_mouth_720.png'))
k = 4; cb, ca = b.crop((110, 50, 230, 150)), a.crop((110, 50, 230, 150)); fb, fa = b.crop((320, 175, 390, 230)), a.crop((320, 175, 390, 230))
z = Image.new('RGB', (cb.size[0] * k * 2 + 30, cb.size[1] * k + fb.size[1] * k + 100), (18, 24, 28)); e = ImageDraw.Draw(z)
e.text((10, 6), '审图放大（4 倍，仅说明，验收看原大）：左 改前，右 改后；上 近灯 reuse05 约 %.0f m，下 远灯 reuse04 约 %.0f m' % (M['reuse05']['distanceM'], M['reuse04']['distanceM']), font=F(16), fill=(240, 240, 240))
z.paste(cb.resize((cb.size[0] * k, cb.size[1] * k), Image.NEAREST), (10, 36)); z.paste(ca.resize((ca.size[0] * k, ca.size[1] * k), Image.NEAREST), (20 + cb.size[0] * k, 36))
y2 = 46 + cb.size[1] * k; z.paste(fb.resize((fb.size[0] * k, fb.size[1] * k), Image.NEAREST), (10, y2)); z.paste(fa.resize((fa.size[0] * k, fa.size[1] * k), Image.NEAREST), (20 + cb.size[0] * k, y2))
z.save(os.path.join(OUT, 'crop4x_mouth.png')); print(json.dumps({'allPassed': CK['allPassed'], 'keptDark': CK['keptDark'], 'envelope': CK['envelope'], 'head': CK['head']}), json.dumps({k_: {kk: v for kk, v in M[k_].items() if kk != 'centreColumnLumaAfter'} for k_ in M}), SW['recommendedSwitchM'])
