# ART-K01-01 starboard surface continuity, trial 3 (Claude, MAIN423): software shading of one pixel box of the engineering rear camera, from the FBX normals only.
# No Blender, no render engine, no material: for every sub-pixel a ray from the engineering camera finds the first triangle of the two parts (Hull_Main as an
# occluder), the corner normals are interpolated, and the tile shows one plain term of that normal (its upward component, stretched). The point is not to
# imitate the hangar light: a stepped pattern that appears here comes from the stored normals alone; one that does not appear here does not.
# Tiles: flat face normals (the geometry itself) | installed normals | each candidate folder given.
# Usage: python k14_shade.py <游戏 root> <out png> <x0,y0,x1,y1 full-frame px at 1080p> <zoom> [label=candidate dir ...]
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
G, OUTP, BOX, ZOOM = sys.argv[1:5]; CANDS = [a.split('=', 1) for a in sys.argv[5:]]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
A = os.path.join(G, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-K01-01-exterior-refinement-v1'); MAN = {p['id']: p for p in json.load(open(os.path.join(G, 'Starship-Unreal-Lab', 'SourceData', 'import-manifest.json'), encoding='utf-8'))['parts']}
PARTS = {'part_02488': 'candidate-starboard-section-p0/fbx/part_02488.fbx', 'part_02479': 'candidate-starboard-section-p0/fbx/part_02479.fbx', 'part_02484': 'candidate-starboard-hull-p0/fbx/part_02484.fbx'}
EYE, TGT, FOVH, W, H = np.array([-3000.0, 2100.0, 1000.0]), np.array([-87.6000028336739, 42.01416347560257, 123.39310599491]), 64.0, 1920, 1080
def Bf(ue): ue = np.asarray(ue, dtype=np.float64); return np.stack([ue[..., 0], -ue[..., 1], ue[..., 2]], -1) / 100.0
eye = Bf(EYE); f = Bf(TGT) - eye; f /= np.linalg.norm(f); right = np.cross(f, [0, 0, 1.0]); right /= np.linalg.norm(right); up = np.cross(right, f); fpx = (W / 2) / math.tan(math.radians(FOVH / 2))
def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)
def load(path, pid):
    mm = k1_fbx.batch_models(path, wanted={pid})[pid]; CI = mm['starts'][:, None] + np.arange(3)[None, :]; P = mm['V'][mm['corners'][CI]].astype(np.float64); o = np.array(MAN[pid]['origin']); return P + np.array([o[0], -o[1], o[2]]) / 100.0, mm['N'].astype(np.float64)[CI]
base = {pid: load(os.path.join(A, rel.replace('/', os.sep)), pid) for pid, rel in PARTS.items()}; TRI = np.concatenate([base[p][0] for p in PARTS]); NB = np.concatenate([base[p][1] for p in PARTS]); own = np.concatenate([np.full(len(base[p][0]), i) for i, p in enumerate(PARTS)])
cr = np.cross(TRI[:, 1] - TRI[:, 0], TRI[:, 2] - TRI[:, 0]); FN = unit(cr); NF = np.repeat(FN[:, None, :], 3, 1)
sets = [('flat face normals (geometry)', NF), ('installed normals', NB)]
for label, cdir in CANDS:
    N2 = []
    for pid in PARTS:
        p = os.path.join(cdir, 'fbx', pid + '.fbx'); N2.append(load(p, pid)[1] if os.path.exists(p) else base[pid][1])
    sets.append((label, np.concatenate(N2)))
b = [int(x) for x in BOX.split(',')]; z = int(ZOOM); xs = b[0] + (np.arange((b[2] - b[0]) * z) + 0.5) / z; ys = b[1] + (np.arange((b[3] - b[1]) * z) + 0.5) / z; X, Y = np.meshgrid(xs, ys); D = unit(f[None, None, :] + ((X - W / 2) / fpx)[..., None] * right + (-(Y - H / 2) / fpx)[..., None] * up).reshape(-1, 3)
def cast(TRI, own):
    d0 = TRI - eye; zz = d0 @ f; px = W / 2 + fpx * (d0 @ right) / zz; py = H / 2 - fpx * (d0 @ up) / zz; keep = (zz.min(1) > 0) & (px.max(1) >= b[0] - 2) & (px.min(1) <= b[2] + 2) & (py.max(1) >= b[1] - 2) & (py.min(1) <= b[3] + 2); idx = np.nonzero(keep)[0]
    T0, E1, E2 = TRI[idx, 0], TRI[idx, 1] - TRI[idx, 0], TRI[idx, 2] - TRI[idx, 0]; hit = np.full(len(D), -1); UU = np.zeros(len(D)); VV = np.zeros(len(D)); CH = max(1, 3000000 // max(len(idx), 1))
    for s in range(0, len(D), CH):
        d = D[s:s + CH]; pv = np.cross(d[:, None, :], E2[None]); det = (pv * E1[None]).sum(-1); inv = 1.0 / np.where(np.abs(det) < 1e-12, np.nan, det); tv = eye[None, None, :] - T0[None]
        u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, E1[None]); v = (d[:, None, :] * qv).sum(-1) * inv; t = (E2[None] * qv).sum(-1) * inv; ok = (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7) & (t > 1e-4); t = np.where(ok, t, np.inf)
        j = t.argmin(1); r = np.arange(len(d)); got = np.isfinite(t[r, j]); hit[s:s + CH] = np.where(got, idx[j], -1); UU[s:s + CH] = u[r, j]; VV[s:s + CH] = v[r, j]
    return (hit >= 0) & (own[np.maximum(hit, 0)] < 2), np.maximum(hit, 0), np.stack([1 - UU - VV, UU, VV], -1), len(idx)
sel, hh, wgt, nidx = cast(TRI, own); idx = np.arange(nidx); geo = {l: (sel, hh, wgt) for l, _ in sets}
if os.environ.get('K13_SOURCE') == '1':                                                              # the Unity-export source parts (their own triangulation) for the two parts, same occluder
    SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData', 'FBX'); sb = {pid: (load(os.path.join(SD, MAN[pid]['fbx']), pid) if i < 2 else base[pid]) for i, pid in enumerate(PARTS)}
    T2 = np.concatenate([sb[p][0] for p in PARTS]); o2 = np.concatenate([np.full(len(sb[p][0]), i) for i, p in enumerate(PARTS)]); sets.insert(1, ('source part normals', np.concatenate([sb[p][1] for p in PARTS]))); geo['source part normals'] = cast(T2, o2)[:3]
ft = ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf', 18); tiles = []; ref = None; stats = {}
for label, N in sets:
    sel, hh, wgt = geo[label]; n = unit((N[hh] * wgt[..., None]).sum(1)); val = n[:, 2]             # upward component of the shading normal
    if ref is None: lo, hi = np.percentile(val[sel], [2, 98]); ref = (lo, hi)
    g = np.clip((val - ref[0]) / max(ref[1] - ref[0], 1e-6), 0, 1); img = np.where(sel, 40 + 200 * g, 0).reshape(len(ys), len(xs)).astype(np.uint8); t = Image.fromarray(img).convert('RGB'); dr = ImageDraw.Draw(t)
    dr.text((6, 4), label, fill=(255, 255, 0), font=ft, stroke_width=2, stroke_fill=(0, 0, 0)); tiles.append(t)
    v2 = val.reshape(len(ys), len(xs)); m2 = sel.reshape(len(ys), len(xs)); gx = np.abs(np.diff(v2, axis=1)); gm = m2[:, 1:] & m2[:, :-1]; stats[label] = {'stepsOver0.02': int((gx[gm] > 0.02).sum()), 'stepsOver0.05': int((gx[gm] > 0.05).sum()), 'p99Step': round(float(np.percentile(gx[gm], 99)), 4)}
sheet = Image.new('RGB', (sum(t.width for t in tiles) + 6 * (len(tiles) - 1), tiles[0].height), (90, 0, 0)); x = 0
for t in tiles: sheet.paste(t, (x, 0)); x += t.width + 6
sheet.save(OUTP); json.dump({'boxPx1080': b, 'zoom': z, 'term': 'upward component of the interpolated corner normal, same stretch for every tile', 'tiles': [s[0] for s in sets], 'horizontalStepsBetweenNeighbourSubPixels': stats}, open(os.path.splitext(OUTP)[0] + '.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K14_SHADE', sheet.size, 'triangles in box', len(idx), 'pixels on the two parts', int(sel.sum()), json.dumps(stats))
