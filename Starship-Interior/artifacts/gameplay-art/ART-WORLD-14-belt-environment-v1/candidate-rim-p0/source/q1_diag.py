# ART-WORLD-14 mouth rim (Claude, MAIN619): diagnosis sheets and numbers from the per-pixel trace (q1_trace_bl.py) against the capture.
#   <out>/rim-diagnosis_<left|right>.png   six panels at 3 x: capture / wireframe on the capture / uniform grey by face normal / uniform grey by stored
#                                           normal / the same with the rock's own cast shadow / classes
#   <out>/diagnosis.json                    per scope rectangle: classes by pixel, which model follows the capture, the triangles that carry the spikes
# Usage: python q1_diag.py <trace npz> <rock fbx> <out dir> [<tag>]
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
from q1_common import *
NPZ, FBX, OUT = sys.argv[1:4]; TAG = sys.argv[4] if len(sys.argv) > 4 else 'installed'; NOCAP = os.environ.get('Q1_NO_CAPTURE') == '1'; os.makedirs(OUT, exist_ok=True); Z = np.load(NPZ); R = Rock(FBX); CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mine-mouth-rim-main619.json'); CON = jl(CONP); RECTS = {'left': CON['scope720'][0], 'right': CON['scope720'][1]}
cap = Image.open(CAPTURE).convert('RGB'); CA = np.asarray(cap, np.float64); LUM = 0.2126 * CA[..., 0] + 0.7152 * CA[..., 1] + 0.0722 * CA[..., 2]; x0, y0, x1, y1 = [int(v) for v in Z['cropRect']]; SS = int(Z['ss'][0]); F14 = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 14); AMB = 0.18
SLIVER = (R.altitude / R.longest) < 0.15; DEV = np.degrees(np.arccos(np.clip(np.einsum('tcj,tj->tc', R.CN, R.FN), -1, 1))).max(1)        # largest angle between a stored corner normal and the face normal
def grey(lam, sh=None): v = AMB + (1 - AMB) * lam * (1.0 if sh is None else (~sh)); return (255 * np.clip(v, 0, 1) ** (1 / 2.2)).astype(np.uint8)
def classes(ID, FACE, SH):
    out = np.zeros(ID.shape + (3,), np.uint8); hit = ID >= 0; out[hit] = (150, 150, 150); out[hit & SH] = (70, 90, 170); sl = hit & SLIVER[np.clip(ID, 0, None)]; out[sl] = (235, 150, 30); out[sl & SH] = (150, 90, 60); dv = hit & (DEV[np.clip(ID, 0, None)] > 40); out[dv & ~sl] = (200, 60, 200); out[hit & (FACE < 0)] = (220, 30, 30); return out
def wire(ID):
    e = np.zeros(ID.shape, bool); e[:, 1:] |= ID[:, 1:] != ID[:, :-1]; e[1:, :] |= ID[1:, :] != ID[:-1, :]; return e
REP = {'task': 'MAIN619', 'mesh': {'path': rel(FBX), 'sha256': sha(FBX), 'triangles': int(len(R.TRI))}, 'capture': {'path': rel(CAPTURE), 'sha256': sha(CAPTURE)}, 'pose': 'far approach of the capture (samples.json camera); the 12 engineering sample points project to their pixel centres',
       'sun': 'towards site %s' % SUN.round(4).tolist(), 'classes': {'sliver': 'altitude / longest edge < 0.15', 'storedNormalFarFromFace': 'a stored corner normal more than 40 deg from the face normal', 'seenFromBehind': 'the ray meets the back of the triangle (two-sided material)', 'castShadow': 'the rock itself blocks the star'}, 'rects': {}}
for name, (a, b, c, d) in RECTS.items():
    ID = Z['fid'][b:d, a:c]; hit = ID >= 0; idc = np.clip(ID, 0, None); FACE = Z['fface'][b:d, a:c]; SH = Z['fsh'][b:d, a:c]; LF = Z['flf'][b:d, a:c]; LSn = Z['fls'][b:d, a:c]; L = LUM[b:d, a:c]; n = int(hit.sum())
    models = {'faceNormalNoShadow': AMB + (1 - AMB) * LF, 'storedNormalNoShadow': AMB + (1 - AMB) * LSn, 'faceNormalWithCastShadow': AMB + (1 - AMB) * LF * (~SH), 'storedNormalWithCastShadow': AMB + (1 - AMB) * LSn * (~SH), 'castShadowOnly': 1.0 - 0.8 * SH}
    corr = {k: round(float(np.corrcoef(L[hit], v[hit])[0, 1]), 3) for k, v in models.items()}; ids, cnt = np.unique(ID[hit], return_counts=True); order = np.argsort(-cnt); tris = []
    for k in order[:14]:
        t = int(ids[k]); m = ID == t; tris.append({'triangle': t, 'pixels': int(cnt[k]), 'altitudeM': round(float(R.altitude[t]), 2), 'longestEdgeM': round(float(R.longest[t]), 2), 'sliver': bool(SLIVER[t]), 'seenFromBehind': bool(FACE[m].mean() < 0), 'faceNormalTowardsStar': round(float(R.FN[t] @ SUN), 2), 'storedNormalFromFaceDeg': round(float(DEV[t]), 1),
                     'shareInCastShadow': round(float(SH[m].mean()), 2), 'captureLumaMean': round(float(L[m].mean()), 1), 'slot': int(R.MAT[t])})
    dark = hit & (L < 0.6 * np.median(L[hit])); sl = hit & SLIVER[idc]
    REP['rects'][name] = {'rect720': [a, b, c, d], 'rockPixels': n, 'trianglesSeen': int(len(ids)), 'pixelsOnSlivers': int(sl.sum()), 'pixelsSeenFromBehind': int((hit & (FACE < 0)).sum()), 'pixelsWithStoredNormalFarFromFace': int((hit & (DEV[idc] > 40)).sum()), 'pixelsInCastShadow': int((hit & SH).sum()),
                          'pixelsWhereTheFaceIsTurnedFromTheStar': int((hit & (LF <= 0)).sum()), 'captureLuma': {'median': round(float(np.median(L[hit])), 1), 'p5': round(float(np.percentile(L[hit], 5)), 1), 'p95': round(float(np.percentile(L[hit], 95)), 1)},
                          'darkCapturePixels': {'definition': 'luma below 0.6 x the median of the rectangle', 'count': int(dark.sum()), 'onSlivers': int((dark & sl).sum()), 'inCastShadow': int((dark & SH).sum()), 'faceTurnedFromTheStar': int((dark & (LF <= 0)).sum()), 'faceLitAndUnshaded': int((dark & (LF > 0.15) & ~SH).sum()), 'storedNormalDarkButFaceLit': int((dark & (LF > 0.15) & (LSn < 0.05)).sum())},
                          'correlationOfCaptureLumaWith': corr, 'largestTrianglesOnScreen': tris}
    # sheet at 3 x
    m = 14; A0, B0, C0, D0 = max(a - m, x0), max(b - m, y0), min(c + m, x1), min(d + m, y1); sx = slice((A0 - x0) * SS, (C0 - x0) * SS); sy = slice((B0 - y0) * SS, (D0 - y0) * SS); w, h = (C0 - A0) * SS, (D0 - B0) * SS; cid = Z['cid'][sy, sx]; cf = Z['cface'][sy, sx]; csh = Z['csh'][sy, sx]; clf = Z['clf'][sy, sx]; cls_ = Z['cls'][sy, sx]; bg = cid < 0
    def g3(v): o = np.repeat(v[..., None], 3, 2); o[bg] = (10, 10, 14); return o
    if NOCAP:                                                   # package version: the capture is cited, not copied
        card = Image.new('RGB', (w, h), (236, 236, 232)); cd = ImageDraw.Draw(card); cd.multiline_text((10, 10), '实拍不拷入本包，按路径与 SHA 引用：\n%s\nsha256 %s\n同一矩形：(%d, %d)–(%d, %d)，放大 3 倍\n用 source/q1_diag.py（不设 Q1_NO_CAPTURE）\n可从原图重出带实拍的同一张表' % ('\n'.join(rel(CAPTURE)[i:i + 44] for i in range(0, len(rel(CAPTURE)), 44)), sha(CAPTURE)[:16] + '…', A0, B0, C0, D0), font=F14, fill=(40, 40, 40), spacing=6)
        capc = np.asarray(card); wr = g3(grey(clf)); wr[wire(cid)] = (0, 200, 220); t0, t1 = '实拍（引用，不拷贝）', '同机位线框叠在灰模上（青线＝三角边）'
    else:
        capc = np.asarray(cap.crop((A0, B0, C0, D0)).resize((w, h), Image.LANCZOS)).copy(); wr = capc.copy(); wr[wire(cid)] = (0, 255, 255); t0, t1 = '实拍（普通客户端，放大 3 倍）', '同机位线框叠在实拍上（青线＝三角边）'
    panels = [(t0, capc), (t1, wr), ('统一灰材质：按面法线，无投影', g3(grey(clf))), ('统一灰材质：按存储法线，无投影', g3(grey(cls_))), ('统一灰材质：存储法线＋岩体自身投影', g3(grey(cls_, csh))), ('分类：橙＝细长三角 蓝＝投影 紫＝法线偏离 红＝背面', classes(cid, cf, csh))]
    sheet = Image.new('RGB', (3 * w + 4 * 8, 2 * (h + 26) + 3 * 8), (250, 250, 248)); dr = ImageDraw.Draw(sheet)
    for k, (title, arr) in enumerate(panels): px = 8 + (k % 3) * (w + 8); py = 8 + (k // 3) * (h + 26 + 8); dr.text((px, py), title, font=F14, fill=(25, 25, 25)); sheet.paste(Image.fromarray(arr), (px, py + 24)); (NOCAP and k == 0) or dr.rectangle([px + (a - A0) * SS, py + 24 + (b - B0) * SS, px + (c - A0) * SS, py + 24 + (d - B0) * SS], outline=(255, 220, 0))
    sheet.save(os.path.join(OUT, 'rim-diagnosis_%s_%s.png' % (TAG, name)), optimize=True)
json.dump(REP, open(os.path.join(OUT, 'diagnosis-%s.json' % TAG), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for name, r in REP['rects'].items():
    print(name, {k: v for k, v in r.items() if k not in ('largestTrianglesOnScreen',)})
    for t in r['largestTrianglesOnScreen']: print('   ', t)
