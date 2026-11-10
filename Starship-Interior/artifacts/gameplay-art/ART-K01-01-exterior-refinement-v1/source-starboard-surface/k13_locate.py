# ART-K01-01 starboard surface continuity (Claude, MAIN423): first step of the contract. Maps what is seen on the starboard shoulder / cowl in the engineering
# rear-before original to mesh edges and faces. numpy + PIL only (no Blender, no render): the engineering rear camera projects the installed meshes onto a copy of
# the original; every mesh edge is classified from the installed FBX and drawn where it is visible.
#   white  = design fold: the two faces fold by 8 degrees or more and do not share normals (a real panel break, also hard in the source)
#   blue   = soft crease: fold of 8 degrees or more with shared normals (blended / smooth)
#   red    = normal split on a flat or nearly flat surface: fold under 8 degrees but the corner normals differ by more than 2 degrees (not a geometric edge)
# Usage: python k13_locate.py <游戏 root> <original png> <out dir> <x0,y0,x1,y1 crop> <scale> [candidate dir for an "after" classification]
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw
G, ORIG, OUT, CROP, SCALE = sys.argv[1:6]; CAND = sys.argv[6] if len(sys.argv) > 6 else None; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
A = os.path.join(G, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-K01-01-exterior-refinement-v1'); MAN = {p['id']: p for p in json.load(open(os.path.join(G, 'Starship-Unreal-Lab', 'SourceData', 'import-manifest.json'), encoding='utf-8'))['parts']}
PARTS = {'part_02488': 'candidate-starboard-section-p0/fbx/part_02488.fbx', 'part_02479': 'candidate-starboard-section-p0/fbx/part_02479.fbx'}
OCC = {'part_02484': 'candidate-starboard-hull-p0/fbx/part_02484.fbx'}                                 # occluder only (Hull_Main)
EYE, TGT, FOVH = np.array([-3000.0, 2100.0, 1000.0]), np.array([-87.6000028336739, 42.01416347560257, 123.39310599491]), 64.0
im = Image.open(ORIG).convert('RGB'); W, H = im.size; c = tuple(int(x) for x in CROP.split(',')); sc = float(SCALE)
def Bf(ue): ue = np.asarray(ue, dtype=np.float64); return np.stack([ue[..., 0], -ue[..., 1], ue[..., 2]], -1) / 100.0
eye = Bf(EYE); f = Bf(TGT) - eye; f /= np.linalg.norm(f); right = np.cross(f, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, f); fpx = (W / 2) / math.tan(math.radians(FOVH / 2))
def proj(pb): d = pb - eye; z = d @ f; return np.stack([W / 2 + fpx * (d @ right) / z, H / 2 - fpx * (d @ up) / z], -1), z
def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)
def angd(a, b): return np.degrees(np.arccos(np.clip((unit(a) * unit(b)).sum(-1), -1, 1)))
def load(pid, rel, root=A):
    mm = k1_fbx.batch_models(os.path.join(root, rel.replace('/', os.sep)), wanted={pid})[pid]; CI = mm['starts'][:, None] + np.arange(3)[None, :]; P = mm['V'][mm['corners'][CI]].astype(np.float64); o = np.array(MAN[pid]['origin'])
    PB = P + np.array([o[0], -o[1], o[2]]) / 100.0; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AR = np.linalg.norm(cr, axis=1) / 2; return P, PB, mm['N'].astype(np.float64)[CI], AR, cr / np.maximum(2 * AR, 1e-30)[:, None]
M = {pid: load(pid, rel) for pid, rel in PARTS.items()}
if CAND:
    for pid in PARTS:
        p = os.path.join(CAND, 'fbx', pid + '.fbx')
        if os.path.exists(p): mm = k1_fbx.batch_models(p, wanted={pid})[pid]; CI = mm['starts'][:, None] + np.arange(3)[None, :]; M[pid] = M[pid][:2] + (mm['N'].astype(np.float64)[CI],) + M[pid][3:]
TRI = np.concatenate([M[p][1] for p in PARTS] + [load(p, r)[1] for p, r in OCC.items()]); T0, E1, E2 = TRI[:, 0], TRI[:, 1] - TRI[:, 0], TRI[:, 2] - TRI[:, 0]
def first_hit(pts):                                                                                       # distance of the first surface along eye -> pts (Moeller-Trumbore, chunked)
    out = np.full(len(pts), np.inf)
    for s in range(0, len(pts), 400):
        d = unit(pts[s:s + 400] - eye); pv = np.cross(d[:, None, :], E2[None]); det = (pv * E1[None]).sum(-1); inv = 1.0 / np.where(np.abs(det) < 1e-12, np.nan, det); tv = eye[None, None, :] - T0[None]
        u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, E1[None]); v = (d[:, None, :] * qv).sum(-1) * inv; t = (E2[None] * qv).sum(-1) * inv; ok = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 1e-4)
        out[s:s + 400] = np.where(ok, t, np.inf).min(1)
    return out
canvas = im.crop(c).resize((round((c[2] - c[0]) * sc), round((c[3] - c[1]) * sc)), Image.LANCZOS); dr = ImageDraw.Draw(canvas); STAT = {}
for pid in PARTS:
    P, PB, CN, AR, FN = M[pid]; nT = len(P); vid = np.unique(np.round(P.reshape(-1, 3) / 1e-5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(nT, 3); E = {}
    for fi in np.nonzero(AR > 1e-10)[0]:
        for k in range(3): a, b = int(vid[fi, k]), int(vid[fi, (k + 1) % 3]); E.setdefault((min(a, b), max(a, b)), []).append((int(fi), k))
    rows = []
    for fs in E.values():
        if len(fs) != 2: continue
        (f1, c1), (f2, c2) = fs; fold = float(angd(FN[f1], FN[f2])); same = vid[f1, c1] == vid[f2, (c2 + 1) % 3]; n2a, n2b = (CN[f2, (c2 + 1) % 3], CN[f2, c2]) if same else (CN[f2, c2], CN[f2, (c2 + 1) % 3])
        split = max(float(angd(CN[f1, c1], n2a)), float(angd(CN[f1, (c1 + 1) % 3], n2b))); cls = ('design' if split > 2 else 'soft') if fold >= 8 else ('split' if split > 2 else None)
        if cls: rows.append((f1, c1, f2, cls, fold, split))
    a = np.array([PB[r[0], r[1]] for r in rows]); b = np.array([PB[r[0], (r[1] + 1) % 3] for r in rows]); mid = (a + b) / 2; q = np.concatenate([a * 0.9 + b * 0.1, mid, a * 0.1 + b * 0.9])
    vis = (first_hit(q) >= np.linalg.norm(q - eye, axis=1) - 0.02).reshape(3, -1).any(0); pa, _ = proj(a); pb, _ = proj(b); st = {'design': [0, 0.0], 'soft': [0, 0.0], 'split': [0, 0.0]}; vis_rows = []
    for order in ('design', 'soft', 'split'):
        for i, r in enumerate(rows):
            if r[3] != order or not vis[i]: continue
            x0, y0, x1, y1 = pa[i][0], pa[i][1], pb[i][0], pb[i][1]
            if max(x0, x1) < c[0] or min(x0, x1) > c[2] or max(y0, y1) < c[1] or min(y0, y1) > c[3]: continue
            L = math.hypot(x1 - x0, y1 - y0); st[order][0] += 1; st[order][1] += L; vis_rows.append({'faces': [r[0], r[2]], 'class': order, 'foldDeg': round(r[4], 1), 'splitDeg': round(r[5], 1), 'px': [round(x0), round(y0), round(x1), round(y1)], 'lengthPx': round(L, 1)})
            dr.line([((x0 - c[0]) * sc, (y0 - c[1]) * sc), ((x1 - c[0]) * sc, (y1 - c[1]) * sc)], fill={'design': (255, 255, 255), 'soft': (60, 140, 255), 'split': (255, 40, 40)}[order], width=1 if order == 'design' else 2)
    STAT[pid] = {'visibleInCrop': {k: {'edges': v[0], 'lengthPx': round(v[1])} for k, v in st.items()}, 'edges': sorted(vis_rows, key=lambda r: -r['lengthPx'])}
tag = 'after' if CAND else 'before'; os.makedirs(OUT, exist_ok=True); canvas.save(os.path.join(OUT, 'locate-%s.png' % tag))
json.dump({'original': ORIG, 'camera': {'eyeUeCm': EYE.tolist(), 'targetUeCm': TGT.tolist(), 'fovH': FOVH}, 'crop': list(c), 'scale': sc, 'state': tag, 'parts': STAT}, open(os.path.join(OUT, 'locate-%s.json' % tag), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
print('K13_LOCATE', tag, canvas.size, json.dumps({p: s['visibleInCrop'] for p, s in STAT.items()}))
