# MAIN662 survey: installed visual meshes of belt_mine/001 (conveyor, Connections577 = candidate-connections-p1) and 000 (loader gantry, Gantry619 =
# candidate-gantry-legs-p0) in site metres, their parts near the 001 -> 000 hand-over, and where it all lands in the canonical berth 720p frame
# (BerthContact641 phase-108: eye (109.82372, -109.82372, 39.4383) m, P -13.900670 Y 135, fov 52).   Usage: python a1_survey.py <out dir>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); W11 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1')
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
ar = lambda nd: K.value(nd.props[0])
ASM = json.load(open(os.path.join(GAME, 'Starship-Unreal-Lab', 'Content', 'World428', 'Data', 'assembly.json'), encoding='utf-8-sig')); ROW = {r['id'].split('/', 1)[1]: r for r in ASM['pieces'] if r['site'] == 'belt_mine'}
def fbx(path):
    d = K.read(path); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1
    mats = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in [n for n in d['top'] if n.name == 'Objects'][0].kids if x.name == 'Material']
    return VR, P.reshape(-1, 3), np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))), mats
def place(row, VR):
    r = ROW[row]; L = np.array(r['locationUeCm'], float); X, Y, Z = (np.array(r[k], float) for k in ('xAxisUe', 'yAxisUe', 'zAxisUe')); s = float(r['scale']) if not isinstance(r['scale'], list) else np.array(r['scale'])
    ue = VR[:, [1, 0, 2]] * s                                           # W04 raw (y, x, z) -> UE local
    return (L + ue[:, 0:1] * X + ue[:, 1:2] * Y + ue[:, 2:3] * Z) / 100.0
SRC = {'001': os.path.join(W11, 'candidate-connections-p1', 'fbx', 'SM_W04_Mine_Conveyor.fbx'), '000': os.path.join(W11, 'candidate-gantry-legs-p0', 'fbx', 'SM_W04_Mine_LoaderGantry.fbx'), '002': os.path.join(W11, 'candidate-connections-p1', 'fbx', 'SM_W04_Mine_Crusher.fbx')}
CAM = json.load(open(os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Rim621', 'comparison.json'), encoding='utf-8-sig'))['cameras']['berth-wide']   # same eye / P -13.900670 / Y 135 / fov 52 as phase-108
E = np.array(CAM['eye']); FW, RT, UP = [np.array(x, float) for x in CAM['basis']]; FPX = 640 / math.tan(math.radians(CAM['fov'] / 2))
assert abs(math.degrees(math.asin(FW[2])) + 13.900670) < 1e-3 and abs(math.degrees(math.atan2(FW[1], FW[0])) - 135.0) < 1e-3
def proj(p): d = np.asarray(p) - E; z = d @ FW; return np.array([640 + FPX * (d @ RT) / z, 360 - FPX * (d @ UP) / z]), z
REP = {'camera': {'eye': E.tolist(), 'forward': FW.round(6).tolist(), 'right': RT.round(6).tolist(), 'up': UP.round(6).tolist()}}
G = {}
for row, path in SRC.items():
    VR, F, M, mats = fbx(path); W = place(row, VR); T = W[F]; G[row] = (T, M, mats)
    REP[row] = {'fbx': os.path.relpath(path, GAME).replace(os.sep, '/'), 'row': {k: ROW[row][k] for k in ('locationUeCm', 'xAxisUe', 'yAxisUe', 'zAxisUe', 'scale', 'asset', 'visualAsset')}, 'mats': mats, 'tris': int(len(F)), 'siteMin': W.min(0).round(2).tolist(), 'siteMax': W.max(0).round(2).tolist()}
np.savez_compressed(os.path.join(OUT, 'installed_parts.npz'), **{r + '_T': G[r][0] for r in G}, **{r + '_M': G[r][1] for r in G})
# 001 profile along y and x-extent per z band near the gantry end
T1, M1, _ = G['001']; V1 = T1.reshape(-1, 3)
prof = []
for y0 in np.arange(78, 112, 1.0):
    s = V1[(V1[:, 1] >= y0) & (V1[:, 1] < y0 + 1)]
    if len(s): prof.append([float(y0), round(float(s[:, 0].min()), 2), round(float(s[:, 0].max()), 2), round(float(s[:, 2].min()), 2), round(float(s[:, 2].max()), 2), int(len(s))])
REP['001_profile_y'] = prof
# gantry parts near x in [-8, 8], y in [60, 85], any z (the receiving / delivering hardware on the beam)
T0, M0, _ = G['000']; c0 = T0.mean(1); sel = (np.abs(c0[:, 0]) < 10) & (c0[:, 1] > 58) & (c0[:, 1] < 86); V0 = T0[sel].reshape(-1, 3)
REP['000_centre_band'] = {'tris': int(sel.sum()), 'min': V0.min(0).round(2).tolist() if len(V0) else None, 'max': V0.max(0).round(2).tolist() if len(V0) else None}
zs = sorted(set(np.round(V0[:, 2], 2).tolist())); REP['000_centre_band_z'] = zs[:60]
# berth frame projections of key points
pts = {'001 top end (0, 81, 35)': (0, 81, 35), '001 crusher end (0, 106, 25)': (0, 106, 25), 'gantry beam centre (0, 73, 39)': (0, 73, 39), 'gantry west leg foot (-42.5, 75, -2)': (-42.5, 75, -2), 'gantry east leg foot (42.5, 75, -2)': (42.5, 75, -2), 'berth centre (0, 0, -1.65)': (0, 0, -1.65), 'beam under (0, 64.9, 21.5)': (0, 64.9, 21.5)}
REP['projections'] = {k: [round(float(v), 1) for v in proj(np.array(p, float))[0]] for k, p in pts.items()}
json.dump(REP, open(os.path.join(OUT, 'survey.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in REP.items() if k not in ('001_profile_y', '000_centre_band_z')}, ensure_ascii=False, indent=0)); print('001 profile', prof); print('000 band z', zs[:60])
# overlay wireframes on the berth photo
ph = Image.open(os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'BerthContact641', 'terminal', 'shipping', '720', 'berth-wide.png')).convert('RGB'); d = ImageDraw.Draw(ph, 'RGBA')
for row, col in (('000', (255, 80, 80, 120)), ('001', (80, 220, 255, 160)), ('002', (120, 255, 120, 70))):
    for t in G[row][0][::1]:
        q = [proj(p)[0] for p in t]
        if all(proj(p)[1] > 0 for p in t): d.line([tuple(q[0]), tuple(q[1]), tuple(q[2]), tuple(q[0])], fill=col, width=1)
ph.save(os.path.join(OUT, 'wire_berth.png')); ph.crop((0, 0, 640, 360)).resize((1280, 720)).save(os.path.join(OUT, 'wire_berth_crop2x.png'))
