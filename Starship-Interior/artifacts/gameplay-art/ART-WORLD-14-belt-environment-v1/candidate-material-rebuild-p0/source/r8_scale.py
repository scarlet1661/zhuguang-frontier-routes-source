# ART-WORLD-14 MAIN578 backup (Claude, read-only): scale / repetition / mip audit of the current baseline and of the r8 layers at the two contract views (RockMaterial578/views.json).
# Visible-face range: natural slot-0 triangles of the installed rock whose centre is inside the view frustum and faces the camera, depth = distance along the camera forward
# (no occlusion test: a range, not a visibility proof). Screen density = (width / 2) / tan(FOV / 2) / depth, for 1280 and 1920 wide frames. Texel densities: baseline = the
# installed UV0 on the T_W13_BeltRock page (texels per metre per triangle, area-weighted median), r8 = the metric atlas (macro) and the tiled photo layers.
# Mip level = log2(texels per metre / screen pixels per metre) where > 0. No mesh, texture or render.
# Usage: python r8_scale.py <r8 build dir> <out json>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as F
BD, OUTJ = sys.argv[1:3]
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-rock-material-main578.json')); VJ = jl(CT['views']['path']); RC = jl(os.path.join(BD, 'data', 'material-recipe.json')); REP = jl(os.path.join(BD, 'build-report.json'))
def load(path):
    g = [n for n in [n for n in F.read(path)['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; ar = lambda nd: F.value(nd.props[0])
    VR = ar(g.one('Vertices')).reshape(-1, 3); PVI = ar(g.one('PolygonVertexIndex')).copy(); PVI[2::3] = -PVI[2::3] - 1; ln = g.one('LayerElementNormal'); NR = ar(ln.one('Normals')).reshape(-1, 3)[ar(ln.one('NormalsIndex'))].reshape(-1, 3, 3)
    lu = g.one('LayerElementUV'); UV = ar(lu.one('UV')).reshape(-1, 2)[ar(lu.one('UVIndex'))].reshape(-1, 3, 2); MAT = ar(g.one('LayerElementMaterial').one('Materials'))
    return VR[:, [1, 0, 2]][PVI.reshape(-1, 3)], NR[:, :, [1, 0, 2]].mean(1), UV, MAT
T0, N0, UV0, MAT = load(CT['main']['source']['path']); _, _, UV1, _ = load(os.path.join(BD, REP['fbx']['file'])); nat = MAT == 0
area = 0.5 * np.linalg.norm(np.cross(T0[:, 1] - T0[:, 0], T0[:, 2] - T0[:, 0]), axis=1) / 1e4                                     # m2
def uv_area(U): return 0.5 * np.abs((U[:, 1, 0] - U[:, 0, 0]) * (U[:, 2, 1] - U[:, 0, 1]) - (U[:, 2, 0] - U[:, 0, 0]) * (U[:, 1, 1] - U[:, 0, 1]))
w13 = os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1', 'candidate-rocks-p0', 'textures', 'T_W13_BeltRock_BC.png'); W13N = Image.open(w13).size[0]
base_tpm = np.sqrt(uv_area(UV0[nat]) * W13N ** 2 / np.maximum(area[nat], 1e-9))                                                  # texels per metre (baseline, per triangle)
wmed = lambda v, w: float(v[np.argsort(v)][np.searchsorted(np.cumsum(w[np.argsort(v)]) / w.sum(), 0.5)])
S = RC['uvMetresPerUnit']; macro_tpm = 1024 / S; detP = RC['parameters']['DetailTiling'] * 2048 / S; detS = RC['parameters']['SecondTiling'] * 2048 / S
layers = {'baseline T_W13 page (installed UV0)': {'texelsPerMetre': round(wmed(base_tpm[np.isfinite(base_tpm)], area[nat][np.isfinite(base_tpm)]), 3), 'kind': 'unique (no repeat)', 'featureM': None},
          'r8 macro (structure, tone, fractures)': {'texelsPerMetre': round(macro_tpm, 3), 'kind': 'unique (no repeat)', 'featureM': {'fractureZones': 140, 'slabs': 60, 'undulation': 30, 'scarpGroove': 1.6}},
          'r8 photo detail (primary)': {'texelsPerMetre': round(detP, 1), 'kind': 'tiled every %.1f m' % (S / RC['parameters']['DetailTiling']), 'featureM': {'photoGrain': round(2.7 / 2048, 4), 'photoCracks': 0.3}},
          'r8 photo detail (secondary, rotated)': {'texelsPerMetre': round(detS, 1), 'kind': 'tiled every %.1f m, rotated %d deg' % (S / RC['parameters']['SecondTiling'], RC['parameters']['SecondRotationDeg']), 'featureM': None}}
c = T0.mean(1) / 100.0; rows = []
for v in [x for x in VJ['views']]:
    e = np.array(v['siteEyeCm']) / 100; f, r, u = (np.array(v[k]) for k in ('siteForward', 'siteRight', 'siteUp')); W = 1280 if v['height'] == 720 else 1920; H = v['height']; kf = (W / 2) / math.tan(math.radians(v['horizontalFov'] / 2))
    d = c - e; z = d @ f; sx, sy = W / 2 + (d @ r) / z * kf, H / 2 - (d @ u) / z * kf; face = (N0 * -(d / np.linalg.norm(d, axis=1)[:, None])).sum(1) > 0.05
    vis = nat & (z > 1) & (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H) & face
    if not vis.any(): rows.append({'view': v['name'], 'height': H, 'visibleNaturalTriangles': 0}); continue
    dz = z[vis]; wv = area[vis]; p5, p50, p95 = [float(np.percentile(dz, q)) for q in (5, 50, 95)]; ppm = lambda dd: kf / dd
    row = {'view': v['name'], 'height': H, 'visibleNaturalTriangles': int(vis.sum()), 'depthM_p5_p50_p95': [round(p5, 1), round(p50, 1), round(p95, 1)], 'screenPxPerMetre_near_mid_far': [round(ppm(p5), 2), round(ppm(p50), 2), round(ppm(p95), 2)], 'layers': {}}
    for name, L in layers.items():
        t = L['texelsPerMetre']; lv = [max(0.0, math.log2(t / ppm(dd))) for dd in (p5, p50, p95)]
        ent = {'texelsPerScreenPx_mid': round(t / ppm(p50), 3), 'mipLevel_near_mid_far': [round(x, 1) for x in lv]}
        if L['featureM']: ent['featurePx_mid'] = {k: round(m * ppm(p50), 2) for k, m in L['featureM'].items()}
        if 'tiled' in L['kind']: per = float(L['kind'].split('every ')[1].split(' m')[0]); ent['repeatPeriodPx_near_mid_far'] = [round(per * ppm(dd), 1) for dd in (p5, p50, p95)]
        row['layers'][name] = ent
    rows.append(row)
def risk(row):
    if not row.get('layers'): return 'not visible'
    P = row['layers']['r8 photo detail (primary)']; out = []
    rp = P['repeatPeriodPx_near_mid_far']
    out.append('primary photo period %.1f-%.1f px: %s' % (rp[2], rp[0], 'mips to its mean (no visible stamp; adds no structure)' if rp[0] < 12 else 'resolved grain; repeat visible only if >= ~20 px and unbroken - the rotated 7.5 m sample and macro tone break it'))
    M_ = row['layers']['r8 macro (structure, tone, fractures)']; out.append('macro texel %.2f screen px at mid depth: %s' % (1 / M_['texelsPerScreenPx_mid'], 'magnified -> soft but unique; the scarps / grooves (1.6 m) span ~%.1f px' % M_['featurePx_mid']['scarpGroove']))
    return out
for row in rows: row['risks'] = risk(row)
budget = {'textures': 4, 'samples': 7, 'perSample': 'Macro x1 (clamp), BC x2, N x2, ORM x2 (wrap)', 'math': 'two UV scales + one 2D rotation, UDN normal blend (3 xy adds + normalize), ~40 ALU', 'residentMiBApprox': {'BC 2K BC1': 2.67, 'N 2K BC5': 5.33, 'ORM 2K BC1': 2.67, 'Macro 1K uncompressed RGBA8 (or BC7 1.33)': 5.33, 'totalWithBC7Macro': 12.0},
          'note': 'engineering measures the packaged mips / compression'}
OUT = {'schema': 'r8-scale-audit/1', 'task': 'MAIN578 backup (read-only)', 'views': {'path': rel(CT['views']['path']), 'sha256': CT['views']['sha256']}, 'source': {'path': rel(CT['main']['source']['path']), 'sha256': CT['main']['source']['sha256']},
       'method': 'frustum + facing test on natural triangle centres (no occlusion), nominal camera intrinsics; texel densities from UV area / surface area', 'layers': layers, 'views_': rows, 'samplingBudget': budget,
       'whereEachLayerWorks': {'large faces / fracture zones (macro, 30-140 m)': 'approach (2-3 px/m): 50-400 px features - the main legibility lever; berth (8-12 px/m): broad regions behind the equipment',
                               'mid fractures / scarps (macro, 1.6 m grooves on 60 m slabs)': 'approach: 3-5 px lines with lit / shadow sides; berth: 13-20 px soft scarps (macro texel ~1.2 m: soft, not crisp)',
                               'fine grain (photo, 3 m / 7.5 m tiles)': 'approach: below a pixel -> averaged by mips (colour only); berth: resolves as grain at ~25-100 px per tile; close views only would show photo cracks'},
       'limits': 'no occlusion / mip measurement on GPU; nominal per-view densities; the CPU preview approximates mips with box-reduced copies (r8_mips.py)'}
json.dump(OUT, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for r_ in rows: print(r_['view'], r_['height'], r_.get('depthM_p5_p50_p95'), r_.get('screenPxPerMetre_near_mid_far'), {k: v.get('mipLevel_near_mid_far') for k, v in r_.get('layers', {}).items()})
print(layers)
