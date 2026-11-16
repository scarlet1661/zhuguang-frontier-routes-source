# ART-K01-01 MAIN577 stage 2 backup (Claude): READ-ONLY explanation of the hard light / dark blocks on the engine shoulder in the MAIN550 ordinary whole-ship oblique
# capture (Identity550 terminal 720 identity-oblique-after.png, camera = engineering engOblique of k6_views.json). No mesh / texture / light change and no render:
# rays are cast in numpy from the recorded camera through a pixel grid over the shoulder, against the installed K01 private parts (k6_views installedBase FBX)
# and every manifest visual part whose projected box meets the region. Per ray: hit part / triangle, flat (geometric) normal, interpolated corner normal,
# UV0 -> BC colour of the installed private page (where the slot is private), and the capture's pixel. A luminance step in the capture between neighbouring
# samples is then classified: different flat-normal plane (geometric facet), same plane but split corner normals (normal split), same normals but different BC
# (texture region), different part (part boundary), or no change in any (lighting / shadow). Writes shoulder-analysis.json + an annotated engineering diagram.
# Usage: python h1_shoulder.py <out dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k1_fbx
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CT = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-hard-surface-main577.json'), encoding='utf-8-sig'))
IMGP = [c for c in CT['cameras']['historicalImages'] if c['state'] == 'identity-oblique-after'][0]; assert sha(IMGP['path']) == IMGP['sha256']
CAP = np.asarray(Image.open(IMGP['path']).convert('RGB'), float)
VJ = json.load(open(os.path.join(HERE, 'k6_views.json'), encoding='utf-8')); VW = VJ['views']['engOblique']; BASE = VJ['installedBase']
MAN = json.load(open(os.path.join(LAB, 'SourceData', 'import-manifest.json'), encoding='utf-8')); PARTS = {p['id']: p for p in MAN['parts']}
e = np.array(VW['eye']); t = np.array(VW['target']); fw = (t - e) / np.linalg.norm(t - e); rt = np.cross([0, 0, 1.0], fw); rt /= np.linalg.norm(rt); up = np.cross(fw, rt); kf = 640 / math.tan(math.radians(VW['fovH'] / 2))
def proj(P): d = P - e; z = d @ fw; return np.stack([640 + (d @ rt) / z * kf, 360 - (d @ up) / z * kf], -1)
X0, X1, Y0, Y1 = 330, 610, 230, 350                                                  # shoulder region of the capture (720p)
SC = np.array([100.0, -100.0, 100.0])
sel = []
for p in MAN['parts']:
    if p['kind'] != 'visual': continue
    lo, hi = np.array(p['boundsMin']), np.array(p['boundsMax']); C = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    if np.any((C - e) @ fw <= 1): continue
    q = proj(C)
    if q[:, 0].max() >= X0 and q[:, 0].min() <= X1 and q[:, 1].max() >= Y0 and q[:, 1].min() <= Y1: sel.append(p['id'])
GEO = {}
byb = {}
for pid in sel:
    if pid in BASE['parts']: continue
    byb.setdefault(PARTS[pid]['fbx'], []).append(pid)
for fb, ids in byb.items():
    mm = k1_fbx.batch_models(os.path.join(LAB, 'SourceData', 'FBX', fb), set(ids))
    for pid in ids: GEO[pid] = (mm[pid], 'source batch ' + fb, None)
for pid, r in BASE['parts'].items():
    if pid not in sel: continue
    path = os.path.join(GAME, *r['fbx'].split('/')); mm = k1_fbx.batch_models(path); m = list(mm.values())[0]; GEO[pid] = (m, 'installed ' + r['fbx'], r['slotMaterials'])
BC = {k: np.asarray(Image.open(os.path.join(GAME, *v['bc'].split('/'))).convert('RGB'), float) for k, v in BASE['materials'].items()}
TRI = []; META = []
for pid, (m, src, slots) in GEO.items():
    T = k1_fbx.triangles(m); P = m['V'][m['corners'][T]] * SC + np.array(PARTS[pid]['origin']); N = m['N'][T] * SC if m['N'] is not None else None
    uv = m['UV'].get('UVMap', next(iter(m['UV'].values()), None)) if m['UV'] else None
    for i in range(len(T)): TRI.append(P[i]); META.append((pid, i, None if N is None else N[i], None if uv is None else uv[T[i]], m['slots'][m['mat'][i]] if len(m['slots']) else None, slots))
TRI = np.array(TRI); E1 = TRI[:, 1] - TRI[:, 0]; E2 = TRI[:, 2] - TRI[:, 0]
def cast(px_, py_):
    d = fw * kf + rt * (px_ - 640) - up * (py_ - 360); d /= np.linalg.norm(d); h = np.cross(d, E2); a = np.einsum('ij,ij->i', E1, h); ok = np.abs(a) > 1e-12
    f = np.where(ok, 1 / np.where(ok, a, 1), 0); s = e - TRI[:, 0]; u = f * np.einsum('ij,ij->i', s, h); q = np.cross(s, E1); v = f * (q @ d); tt = f * np.einsum('ij,ij->i', E2, q)
    m = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 1)
    if not m.any(): return None
    i = int(np.where(m)[0][np.argmin(tt[m])]); return i, float(u[i]), float(v[i]), d
grid = {}
for py_ in range(Y0, Y1 + 1, 4):
    for px_ in range(X0, X1 + 1, 4):
        r = cast(px_, py_)
        if r is None: continue
        i, u, v, d = r; pid, ti, Nc, UV, slot, slots = META[i]; fn = np.cross(E1[i], E2[i]); fn /= np.linalg.norm(fn); fn = fn if fn @ d < 0 else -fn
        ns = None if Nc is None else (Nc[0] * (1 - u - v) + Nc[1] * u + Nc[2] * v); ns = None if ns is None else ns / np.linalg.norm(ns); ns = None if ns is None else (ns if ns @ fn > 0 else -ns)
        col = None
        if slots and UV is not None and slots.get(slot) in BC:
            uv = UV[0] * (1 - u - v) + UV[1] * u + UV[2] * v; img = BC[slots[slot]]; H_, W_ = img.shape[:2]; col = img[int(np.clip((1 - uv[1] % 1) * H_, 0, H_ - 1)), int(np.clip((uv[0] % 1) * W_, 0, W_ - 1))].tolist()
        grid[(px_, py_)] = {'part': pid, 'name': PARTS[pid]['name'], 'tri': ti, 'slot': slot, 'flatN': fn.round(3).tolist(), 'shadeN': None if ns is None else ns.round(3).tolist(),
                            'splitDeg': None if ns is None else round(float(np.degrees(np.arccos(np.clip(fn @ ns, -1, 1)))), 1), 'bc': col, 'capLum': round(float(CAP[py_, px_] @ [0.2126, 0.7152, 0.0722]), 1), 'capRGB': CAP[py_, px_].round(0).tolist()}
steps = []
for (px_, py_), g in grid.items():
    for dx, dy in ((4, 0), (0, 4)):
        h = grid.get((px_ + dx, py_ + dy))
        if h is None or (abs(h['capLum'] - g['capLum']) < 18 and np.abs(np.array(h['capRGB']) - np.array(g['capRGB'])).max() < 14): continue   # luminance OR hue step
        if h['part'] != g['part']: cls = 'part boundary'
        elif h['tri'] == g['tri']: cls = 'within one triangle (lighting / texture gradient)'
        elif np.degrees(np.arccos(np.clip(np.dot(h['flatN'], g['flatN']), -1, 1))) > 5:
            sn = None if (h['shadeN'] is None or g['shadeN'] is None) else np.degrees(np.arccos(np.clip(np.dot(h['shadeN'], g['shadeN']), -1, 1)))
            cls = 'geometric facet, hard (shading normals split)' if (sn is not None and sn > 5) else 'geometric facet, smoothed normals'
        elif g['slot'] != h['slot']: cls = 'material slot boundary (same plane, different slot)'
        elif g['bc'] is None or h['bc'] is None: cls = 'same plane, same shared-material slot (BC not sampled)'
        elif np.abs(np.array(g['bc']) - np.array(h['bc'])).max() > 12: cls = 'texture region (same plane, BC differs)'
        else: cls = 'same plane, same BC (shadow / lighting)'
        steps.append({'at': [px_, py_], 'to': [px_ + dx, py_ + dy], 'dLum': round(h['capLum'] - g['capLum'], 1), 'class': cls, 'a': {k: g[k] for k in ('part', 'name', 'tri', 'slot', 'splitDeg')}, 'b': {k: h[k] for k in ('part', 'name', 'tri', 'slot', 'splitDeg')}})
summary = {}
for s in steps: summary.setdefault(s['class'], {}).setdefault(s['a']['name'] + ' / ' + s['b']['name'], 0); summary[s['class']][s['a']['name'] + ' / ' + s['b']['name']] += 1
parts = {}
for g in grid.values(): parts.setdefault(g['part'] + ' ' + g['name'], 0); parts[g['part'] + ' ' + g['name']] += 1
REP = {'schema': 'h1-shoulder/1', 'readOnly': True, 'capture': IMGP, 'camera': 'k6_views engOblique (the Identity550 capture camera)', 'region720': [X0, Y0, X1, Y1], 'gridPx': 4,
       'geometry': {pid: GEO[pid][1] for pid in GEO}, 'hitSamplesByPart': dict(sorted(parts.items(), key=lambda kv: -kv[1])), 'stepRule': 'capture step between 4 px neighbours: luminance >= 18 / 255 or any channel >= 14 / 255 (hue blocks too)',
       'steps': len(steps), 'byClass': summary, 'observation': 'from the capture pixels', 'inference': 'part / face / normal / BC come from source and installed FBX + textures, not from the engine'}
json.dump(REP, open(os.path.join(OUT, 'shoulder-analysis.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump(steps, open(os.path.join(OUT, 'shoulder-steps.json'), 'w', encoding='utf-8', newline='\n'), indent=0, ensure_ascii=False)
COLS = {'part boundary': (80, 160, 255), 'geometric facet, hard (shading normals split)': (255, 60, 60), 'geometric facet, smoothed normals': (255, 180, 40), 'texture region (same plane, BC differs)': (60, 220, 90),
        'same plane, same BC (shadow / lighting)': (200, 80, 255), 'material slot boundary (same plane, different slot)': (0, 230, 230), 'same plane, same shared-material slot (BC not sampled)': (230, 230, 230), 'within one triangle (lighting / texture gradient)': (150, 150, 150)}
im = Image.open(IMGP['path']).convert('RGB').crop((X0 - 20, Y0 - 20, X1 + 20, Y1 + 20)).resize(((X1 - X0 + 40) * 3, (Y1 - Y0 + 40) * 3), Image.NEAREST); dr = ImageDraw.Draw(im)
for s in steps:
    (ax, ay), (bx, by) = s['at'], s['to']; mx, my = ((ax + bx) / 2 - X0 + 20) * 3, ((ay + by) / 2 - Y0 + 20) * 3; dr.ellipse((mx - 4, my - 4, mx + 4, my + 4), outline=COLS[s['class']], width=2)
y = 6
for k, c in COLS.items(): dr.rectangle((6, y, 18, y + 12), fill=c); dr.text((24, y), k, fill=(255, 255, 255)); y += 16
im.save(os.path.join(OUT, 'shoulder-diagram.png'))
print('H1_SHOULDER samples', len(grid), 'steps', len(steps)); print(json.dumps(REP['hitSamplesByPart'], ensure_ascii=False)[:600]); print(json.dumps(summary, ensure_ascii=False, indent=0)[:1500])
