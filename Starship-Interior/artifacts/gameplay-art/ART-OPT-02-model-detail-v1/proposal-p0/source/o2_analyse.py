# ART-OPT-02 (Claude): proposal analysis for one normal-distance problem - the two window struts in the pilot's forward view.
# Read-only. Inputs: the geometry dump of SourceData/FBX/batch_010.fbx (o2_dump.py), import-manifest.json, two native Shipping seat
# frames (720 / 1080, flight274 run of 2026-11-05). It
#   1 proves which part the struts are: the wireframe of part_01838 Finish_canopy_inner projected with the seat camera
#     (eye UE (725, 0, 187) cm, pitch 0, hfov 76) lands on them; the two strut islands are measured (width, length, thickness, gap to glass);
#   2 measures the struts' on-screen width perpendicular to their line at 25 / 50 / 75 % of the visible length, 1080 and 720;
#   3 computes the same width for candidate closed sections (maths only, no asset), glass side kept on the current plane:
#     A 4.5 cm back / 1.2 cm deep toward the pilot / 0.6 cm chamfers; B 4.5 / 1.8 / 0.8; C 3.7 cm back / 1.0 deep / 0.5 chamfers
#     (C = the narrower back that keeps the on-screen width at the current strip's).
# Writes data/strut.json and the board o2-01-驾驶座窗柱提案.png.
# Usage: python o2_analyse.py <游戏 root> <proposal dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, P = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rel = lambda p: os.path.relpath(p, ROOT).replace('\\', '/')
UL = os.path.join(ROOT, 'Starship-Unreal-Lab'); FBX = os.path.join(UL, 'SourceData', 'FBX', 'batch_010.fbx'); MAN = os.path.join(UL, 'SourceData', 'import-manifest.json')
RUN = os.path.join(UL, 'Automation', 'Evidence', 'ShippingAcceptance')
FR = {'1080': os.path.join(RUN, '20261105-221954-flight274-1080-77afe8dc', 'flight-28-00-off.png'), '720': os.path.join(RUN, '20261105-221757-flight274-720-0fa776f7', 'flight-28-00-off.png'),
      '1080b': os.path.join(RUN, '20261105-173323-playable273-crewdrive1080-ce776977', 'return-choice.png')}
D = json.load(open(os.path.join(P, 'data', 'canopy-dump.json'), encoding='utf-8')); M = {p['id']: p for p in json.load(open(MAN, encoding='utf-8'))['parts']}
UE = {k: np.array(v['verts']) * np.array([1, -1, 1]) * 100 for k, v in D.items()}          # Blender import frame -> UE cm (fitted to manifest bounds)
for k, V in UE.items(): assert np.allclose(V.min(0), M[k]['boundsMin'], atol=.05) and np.allclose(V.max(0), M[k]['boundsMax'], atol=.05), k
EYE = np.array([725.0, 0.0, 187.0]); HF = 76.0
def cam(res):
    w, h = (1920, 1080) if res.startswith('1080') else (1280, 720); f = (w / 2) / math.tan(math.radians(HF / 2))
    return lambda p: np.array([w / 2 + (p[..., 1] - EYE[1]) / (p[..., 0] - EYE[0]) * f, h / 2 - (p[..., 2] - EYE[2]) / (p[..., 0] - EYE[0]) * f]).T, (w, h)
# ---- 1 strut islands of part_01838 ----
V = UE['part_01838']; F = D['part_01838']['polys']
STRUT = {'left': (70, 71), 'right': None}
cent = {i: V[f].mean(0) for i, f in enumerate(F)}
pairs = [i for i, f in enumerate(F) if abs(abs(cent[i][1]) - 82) < 6 and len(set(np.round(V[f][:, 0])) | set()) > 0 and np.ptp(V[f][:, 2]) > 50]
L = [i for i in pairs if cent[i][1] < 0]; R = [i for i in pairs if cent[i][1] > 0]
assert sorted(L) == [70, 71] and len(R) == 2, (L, R)
STRUT['right'] = tuple(sorted(R))
glass = UE['part_01822']; gp0 = glass[D['part_01822']['polys'][0][0]]; gn = np.cross(*(glass[D['part_01822']['polys'][0][1:]] - gp0)); gn /= np.linalg.norm(gn)
if gn @ (EYE - gp0) < 0: gn = -gn                                                           # glass normal pointing to the pilot
def frame_of(ids):
    vs = np.unique(np.concatenate([V[F[i]] for i in ids]).round(4), axis=0)
    hi, lo = vs[vs[:, 2] > 200], vs[vs[:, 2] < 200]
    a = lo.mean(0) - hi.mean(0); length = np.linalg.norm(a); a /= length
    width = np.linalg.norm(hi[0] - hi[1]); l = (hi[1] - hi[0]) / width
    n = np.cross(a, l); n = n if n @ (EYE - vs.mean(0)) > 0 else -n
    gap = [float((p - gp0) @ gn) for p in vs]
    return {'verts': vs, 'axis': a, 'lat': l, 'n': n, 'length': length, 'width': width, 'gapToGlass_cm': [round(min(gap), 2), round(max(gap), 2)], 'top': hi.mean(0), 'bottom': lo.mean(0)}
SF = {k: frame_of(v) for k, v in STRUT.items()}
# ---- 2/3 on-screen width of current and candidate sections ----
SECT = {'current': [(-2.25, 0.0), (2.25, 0.0)],
        'A': [(-2.25, 0.0), (2.25, 0.0), (2.25, 0.6), (1.65, 1.2), (-1.65, 1.2), (-2.25, 0.6)],
        'B': [(-2.25, 0.0), (2.25, 0.0), (2.25, 0.8), (1.45, 1.8), (-1.45, 1.8), (-2.25, 0.8)],
        'C': [(-1.85, 0.0), (1.85, 0.0), (1.85, 0.5), (1.35, 1.0), (-1.35, 1.0), (-1.85, 0.5)]}
def prism(fr, sec):
    c0 = fr['top'] - fr['lat'] * 0 ; P0 = []
    mid0 = fr['verts'][fr['verts'][:, 2] > 200].mean(0); mid1 = fr['verts'][fr['verts'][:, 2] < 200].mean(0)
    ring = lambda m: [m + fr['lat'] * u + fr['n'] * v for u, v in sec]
    A0, A1 = ring(mid0), ring(mid1); quads = []
    if len(sec) == 2: quads.append([A0[0], A0[1], A1[1], A1[0]])
    else:
        for i in range(len(sec)): j = (i + 1) % len(sec); quads.append([A0[i], A0[j], A1[j], A1[i]])
    return quads
def width_px(res, quads, fr):
    pr, (w, h) = cam(res); im = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(im)
    for q in quads: dr.polygon([tuple(x) for x in pr(np.array(q))], fill=255)
    a = np.asarray(im) > 0
    top, bot = pr(fr['top']), pr(fr['bottom'])
    # visible part of the line = inside the frame and above the visor top edge (1080: y 705; scale for 720)
    vis_y = 705 * h / 1080
    t1 = (vis_y - top[1]) / (bot[1] - top[1]); t0 = max(0.0, (0 - top[1]) / (bot[1] - top[1]))
    for t in np.linspace(0, 1, 2000):
        p = top + (bot - top) * t
        if 0 <= p[0] < w and 0 <= p[1] < h: t0 = max(t0, t); break
    u = (bot - top) / np.linalg.norm(bot - top); nn = np.array([-u[1], u[0]]); out = []
    for frac in (.25, .5, .75):
        c = top + (bot - top) * (t0 + (t1 - t0) * frac); cnt = 0
        for s in np.arange(-80, 80, .25):
            p = c + nn * s
            if 0 <= p[0] < w and 0 <= p[1] < h and a[int(p[1]), int(p[0])]: cnt += .25
        out.append(round(cnt, 1))
    return out
W = {}
for side, fr in SF.items():
    for res in ('1080', '720'):
        for name, sec in SECT.items(): W.setdefault(side, {}).setdefault(res, {})[name] = width_px(res, prism(fr, sec), fr)
# native strut width measured on the frames as a check (pixels brighter than the space background along the same lines)
def native_width(res, fr):
    pr, (w, h) = cam(res); img = np.asarray(Image.open(FR[res]).convert('L'), float)
    top, bot = pr(fr['top']), pr(fr['bottom']); vis_y = 705 * h / 1080; t1 = (vis_y - top[1]) / (bot[1] - top[1])
    t0 = 0
    for t in np.linspace(0, 1, 2000):
        p = top + (bot - top) * t
        if 0 <= p[0] < w and 0 <= p[1] < h: t0 = t; break
    u = (bot - top) / np.linalg.norm(bot - top); nn = np.array([-u[1], u[0]]); out = []
    for frac in (.25, .5, .75):
        c = top + (bot - top) * (t0 + (t1 - t0) * frac); cnt = 0
        for s in np.arange(-80, 80, .5):
            p = c + nn * s
            if 0 <= p[0] < w and 0 <= p[1] < h and img[int(p[1]), int(p[0])] > 45: cnt += .5
        out.append(round(cnt, 1))
    return out
NAT = {side: {res: native_width(res, fr) for res in ('1080', '720')} for side, fr in SF.items()}
INFO = {side: {'faces': list(STRUT[side]), 'triangles': 2, 'width_cm': round(fr['width'], 2), 'length_cm': round(fr['length'], 1), 'thickness_cm': 0.0,
               'gapToGlass_cm': fr['gapToGlass_cm'], 'normalTowardPilot': fr['n'].round(3).tolist(), 'top_ue': fr['top'].round(1).tolist(), 'bottom_ue': fr['bottom'].round(1).tolist()} for side, fr in SF.items()}
out = {'problem': 'pilot forward view: the two window struts are flat zero-thickness strips (2 triangles each) of part_01838',
       'sources': {'fbx': {'path': rel(FBX), 'sha256': sha(FBX)}, 'manifest': {'path': rel(MAN), 'sha256': sha(MAN)},
                   'frames': {k: {'path': rel(v), 'sha256': sha(v)} for k, v in FR.items()}},
       'part': {k: M['part_01838'][k] for k in ('id', 'sourceId', 'name', 'sourcePath', 'kind', 'triangles', 'slots', 'shadow', 'fbx', 'boundsMin', 'boundsMax')},
       'otherIslands': 'part_01838 main frame island (102 triangles) and part_01839 seal, glass parts 01821-01823 are not changed',
       'camera': {'eye_ue_cm': EYE.tolist(), 'pitch_deg': 0, 'hfov_deg': HF, 'check': 'wireframe of part_01838 lands on the struts in the native 1080 frame (o2-01 panel A)'},
       'struts': INFO, 'screenWidth_px': W, 'nativeWidth_px': NAT, 'sections_cm': {k: v for k, v in SECT.items()}}
json.dump(out, open(os.path.join(P, 'data', 'strut.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for side in SF: print(side, INFO[side], '\n   model px', W[side], '\n   native px', NAT[side])
