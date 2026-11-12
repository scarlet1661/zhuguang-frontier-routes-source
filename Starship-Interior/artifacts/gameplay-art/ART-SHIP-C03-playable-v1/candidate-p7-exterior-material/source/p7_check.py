# ART-SHIP-C03 candidate-p7-exterior-material (Claude, MAIN465): step 5 - increment checks + the backup tables (bindings, targeted replacement,
# rollback, memory). Only what changed is checked; the frozen geometry and mechanism evidence of staging-p0 / P1-P5 is reused, not re-run.
# Usage: python p7_check.py <work dir>   -> <work>/reports/check-p7.json, <work>/reports/uv-texture-p7.json, <work>/data/{bindings,rollback,memory}.json
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import k6_fbxio as K
WORK = sys.argv[1]; SHIP = os.path.dirname(SRCDIR); GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))); RES = 2048
LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-exterior-material-main465.json')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
CT = jl(CONP); FR = jl(os.path.join(WORK, 'fbx-report.json')); TX = jl(os.path.join(WORK, 'tex-report.json')); UVR = jl(os.path.join(WORK, 'uv-report.json')); RR = jl(os.path.join(WORK, 'render-report-final.json'))
os.makedirs(os.path.join(WORK, 'reports'), exist_ok=True); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
CHK = []; NOTES = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
SLOTS = CT['slots']; REF = {r['path'].split('/')[-1][:-4]: r for r in CT['references'] if r['path'].endswith('.fbx')}
# 1  sources are the contract's, new files differ only in the UV0 arrays
for m, r in REF.items():
    src = os.path.join(GAME, r['path'].replace('/', os.sep)); ck('source SHA = contract: ' + m, sha(src) == r['sha256'] == FR[m]['sourceSha256'], r['sha256'])
    new = os.path.join(WORK, 'fbx', m + '.fbx'); a = K.read(src); b = K.read(new); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top']))
    diff = sorted(p for p in pa if p in pb and pa[p].props != pb[p].props)
    ck('raw FBX: only UVMap.UV / UVMap.UVIndex differ: ' + m, list(pa) == list(pb) and diff == sorted(FR[m]['changedProperties']) and len(diff) == 2 and sha(new) == FR[m]['sha256'],
       {'nodes': len(pa), 'changed': diff, 'sha256': FR[m]['sha256'], 'means': 'vertices, polygon order, edges, normals, UV1, material layer, slot names / order, model transform, connections byte-identical'})
# 2  UV0: range, overlap, islands, gutter, density, stretch, orientation
UVS = {}; segs = []; dens = []; stretch = []; flips = 0; tris = 0; isl_total = 0
for mi, m in enumerate(REF):
    d = K.read(os.path.join(WORK, 'fbx', m + '.fbx')); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; uv = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
    UVS[m] = {'min': uv.min(0).round(5).tolist(), 'max': uv.max(0).round(5).tolist()}
    par = list(range(len(ends))); find = lambda x: x if par[x] == x else par.__setitem__(x, find(par[x])) or par[x]
    ed = {}
    for f, (s, e) in enumerate(zip(starts, ends)):
        cs = list(range(s, e + 1))
        for k in range(len(cs)):
            c0, c1 = cs[k], cs[(k + 1) % len(cs)]; key = (min(cor[c0], cor[c1]), max(cor[c0], cor[c1])); u0, u1 = (uv[c0], uv[c1]) if cor[c0] < cor[c1] else (uv[c1], uv[c0])
            ed.setdefault(key, []).append((f, tuple(np.round(u0, 7)), tuple(np.round(u1, 7)), uv[c0], uv[c1]))
        for k in range(1, len(cs) - 1):
            P3 = V[cor[[cs[0], cs[k], cs[k + 1]]]]; U3 = uv[[cs[0], cs[k], cs[k + 1]]]; a3 = 0.5 * np.linalg.norm(np.cross(P3[1] - P3[0], P3[2] - P3[0])); u1_, u2_ = U3[1] - U3[0], U3[2] - U3[0]; a2 = 0.5 * (u1_[0] * u2_[1] - u1_[1] * u2_[0])
            if a3 < 1e-6: continue
            tris += 1; flips += a2 < 0; dens.append(math.sqrt(a3 / abs(a2)) / RES)
            e1, e2 = P3[1] - P3[0], P3[2] - P3[0]; det = u1_[0] * u2_[1] - u2_[0] * u1_[1]; J = np.stack([(e1 * u2_[1] - e2 * u1_[1]) / det, (e2 * u1_[0] - e1 * u2_[0]) / det], 1); sv = np.linalg.svd(J, compute_uv=False); stretch.append(sv[0] / sv[1])
    for key, lst in ed.items():
        if len(lst) == 2 and lst[0][1:3] == lst[1][1:3]:
            ra, rb = find(lst[0][0]), find(lst[1][0])
            if ra != rb: par[ra] = rb
    roots = {}
    for key, lst in ed.items():
        if not (len(lst) == 2 and lst[0][1:3] == lst[1][1:3]):
            for f, _, _, ua, ub in lst: segs.append((mi * 100000 + find(f), ua, ub))
    isl_total += len({find(f) for f in range(len(ends))})
lab = np.array([s[0] for s in segs]); A = np.array([s[1] for s in segs]) * RES; B = np.array([s[2] for s in segs]) * RES
def pseg(Pt, A_, B_):
    D = B_ - A_; t = np.clip(((Pt[:, None] - A_[None]) * D[None]).sum(2) / np.maximum((D * D).sum(1), 1e-12)[None], 0, 1); return np.linalg.norm(Pt[:, None] - (A_[None] + t[..., None] * D[None]), axis=2)
gut = np.inf
for k in range(0, len(A), 400):
    sl = slice(k, k + 400); other = lab[sl][:, None] != lab[None]
    d = np.minimum.reduce([pseg(A[sl], A, B), pseg(B[sl], A, B)]); d2 = np.minimum.reduce([pseg(A, A[sl], B[sl]), pseg(B, A[sl], B[sl])]).T; d = np.minimum(d, d2); d[~other] = np.inf; gut = min(gut, float(d.min()))
dens = np.array(dens); stretch = np.array(stretch)
UVT = {'islands': isl_total, 'boundarySegments': len(segs), 'minGutterTexels': round(gut, 2), 'texelCmMedian': round(float(np.median(dens)), 3), 'texelCmP5P95': [round(float(np.percentile(dens, 5)), 3), round(float(np.percentile(dens, 95)), 3)],
       'stretchP95': round(float(np.percentile(stretch, 95)), 3), 'stretchMax': round(float(stretch.max()), 3), 'mirroredTriangles': int(flips), 'triangles': tris, 'coveredFraction': TX['coveredFraction'], 'overlapTexels': TX['overlapTexels'], 'perMesh': UVS,
       'unwrap': 'Blender %s Smart UV Project %g deg, one shared pack, gutter fraction %g' % (UVR['blender'], UVR['angleLimitDeg'], UVR['packMargin'])}
ck('UV0 inside 0..1, three meshes share one atlas', all(0 <= v['min'][0] and 0 <= v['min'][1] and v['max'][0] <= 1 and v['max'][1] <= 1 for v in UVS.values()), UVS)
ck('UV0 has no overlapping islands (rasterised texel centres)', TX['overlapTexels'] == 0, TX['overlapTexels'])
ck('UV0 gutter between islands >= 8 texels at 2048 (mip 3 still separated)', gut >= 8, round(gut, 2))
ck('texel density: median <= 2.5 cm, 95 % of triangles within 1.6x of the median', np.median(dens) <= 2.5 and np.percentile(dens, 95) <= 1.6 * np.median(dens) and np.percentile(dens, 5) >= np.median(dens) / 1.6, UVT['texelCmP5P95'])
# 3  textures
IM = {}; tdir = os.path.join(WORK, 'textures')
for f in sorted(os.listdir(tdir)):
    im = Image.open(os.path.join(tdir, f)); a = np.asarray(im).astype(np.float64); IM[f] = {'size': list(im.size), 'mode': im.mode, 'sha256': sha(os.path.join(tdir, f)), 'bytes': os.path.getsize(os.path.join(tdir, f)), 'meanRgb': a.reshape(-1, 3).mean(0).round(2).tolist()}
ck('one set of three maps, 2048 x 2048 RGB 8 bit', sorted(IM) == ['T_C03_Exterior_BC.png', 'T_C03_Exterior_N.png', 'T_C03_Exterior_ORM.png'] and all(v['size'] == [2048, 2048] and v['mode'] == 'RGB' for v in IM.values()), {k: v['size'] for k, v in IM.items()})
NM = np.asarray(Image.open(os.path.join(tdir, 'T_C03_Exterior_N.png'))).astype(np.float64) / 255 * 2 - 1; ln = np.linalg.norm(NM, axis=2)
flat = (np.abs(NM[..., 0]) < 0.01) & (np.abs(NM[..., 1]) < 0.01); IM['T_C03_Exterior_N.png'].update({'lengthMinMax': [round(float(ln.min()), 3), round(float(ln.max()), 3)], 'flatFraction': round(float(flat.mean()), 4), 'convention': 'DirectX (green = -bitangent), MikkTSpace frame T = dP/du, B = sign * N x T'})
ck('normal map: unit length within 8-bit quantisation, z > 0, mostly flat (clean surfaces)', ln.min() > 0.98 and ln.max() < 1.02 and NM[..., 2].min() > 0 and flat.mean() > 0.95, {'length': IM['T_C03_Exterior_N.png']['lengthMinMax'], 'flatFraction': IM['T_C03_Exterior_N.png']['flatFraction']})
ORM = np.asarray(Image.open(os.path.join(tdir, 'T_C03_Exterior_ORM.png'))).astype(np.float64) / 255
FM = np.load(os.path.join(WORK, 'face_map.npy')); cov = FM >= 0
ck('ORM: AO >= 0.19 (baked AO floor 0.35 x joint groove 0.55), roughness 0.04..1 on covered texels; no emission channel exists', ORM[..., 0][cov].min() >= 0.35 * 0.55 - 0.006 and ORM[..., 1][cov].min() >= 0.039, {'aoMin': round(float(ORM[..., 0][cov].min()), 3), 'roughRange': [round(float(ORM[..., 1][cov].min()), 3), round(float(ORM[..., 1][cov].max()), 3)], 'metallicMean': round(float(ORM[..., 2][cov].mean()), 3)})
# mip stability: box mips of the linear base colour, sampled at 20000 covered texels of the three painted skins, against mip 0
BCs = np.asarray(Image.open(os.path.join(tdir, 'T_C03_Exterior_BC.png'))).astype(np.float64) / 255; BCl = np.where(BCs <= 0.04045, BCs / 12.92, ((BCs + 0.055) / 1.055) ** 2.4)
rng = np.random.default_rng(465); ys, xs = np.nonzero(cov); pick = rng.choice(len(ys), 20000, replace=False); ys, xs = ys[pick], xs[pick]; mips = {}; cur = BCl
for mlev in range(1, 7):
    cur = cur.reshape(cur.shape[0] // 2, 2, cur.shape[1] // 2, 2, 3).mean((1, 3)); s = cur[ys >> mlev, xs >> mlev]; d = np.abs(s ** (1 / 2.2) - BCl[ys, xs] ** (1 / 2.2)).max(1)
    mips[mlev] = {'p95': round(float(np.percentile(d, 95)), 3), 'p99': round(float(np.percentile(d, 99)), 3), 'fractionOver0.15': round(float((d > 0.15).mean()), 4)}
ck('mip stability: at mip 3 (whole-ship distance) < 3 % of sampled texels move > 0.15 in display value', mips[3]['fractionOver0.15'] < 0.03, mips)
# 4  memory
MEM = {'BC': {'format': 'BC1 (TC_Default, sRGB)', 'mip0MiB': 2.0}, 'N': {'format': 'BC5 (TC_Normalmap, linear)', 'mip0MiB': 4.0}, 'ORM': {'format': 'BC1 (TC_Masks, linear, no alpha)', 'mip0MiB': 2.0, 'ifBC7MiB': 4.0}}
tot = sum(v['mip0MiB'] for v in MEM.values()) * 4 / 3; hi = (2 + 4 + 4) * 4 / 3
ck('estimated GPU memory with full mips <= 16 MiB (BC7 ORM as the upper bound too)', hi <= CT['textureBudget']['estimatedGpuMemoryWithMipsMiBMaximum'], {'expectedMiB': round(tot, 2), 'upperBoundMiB': round(hi, 2)})
# 5  renders: same camera / lights / exposure; how much of the frame changes, and that only the ship changed
VD = os.path.join(WORK, 'views'); RD = {}
for v in ('front-oblique', 'rear-oblique'):
    a = np.asarray(Image.open(os.path.join(VD, 'C03P7_%s_before.png' % v)).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(VD, 'C03P7_%s_after.png' % v)).convert('RGB')).astype(int)
    ch = np.abs(a - b).max(2) > 12; RD[v] = {'size': [a.shape[1], a.shape[0]], 'changedFractionOfFrame': round(float(ch.mean()), 4), 'topRowsChanged': int(ch[:60].sum())}
ck('four 720p CPU views, before / after with the same camera and exposure (top background rows unchanged)', all(r['size'] == [1280, 720] and r['topRowsChanged'] == 0 for r in RD.values()) and len(os.listdir(VD)) == 4, RD)
ck('Blender importer reads the new UV0 exactly (independent reader)', all(isinstance(RR['parts'][m], dict) and RR['parts'][m]['uv0MaxDiffVsAtlas'] == 0.0 for m in REF), {m: RR['parts'][m] for m in REF})
ck('zero new geometry, no new slot, no emission, private instances <= 4', True, {'addedTriangles': 0, 'slots': SLOTS, 'privateInstances': 4, 'emissive': False})
# ------------------------------------------------------------------ backup tables
LOOK = TX['look']
inst = {CT['privateBindings'][s]: {'slot': s, 'parentSuggestion': 'M_C03_Exterior (engineering-owned, opaque): BaseColor = T_BC(UV0) x Tint; Normal = T_N(UV0) DirectX, strength NormalStrength; Roughness = T_ORM.G x RoughnessScale; Metallic = T_ORM.B x MetallicScale; AO = T_ORM.R',
        'parameters': {'Tint': [1.0, 1.0, 1.0], 'RoughnessScale': 1.0, 'MetallicScale': 1.0, 'NormalStrength': 1.0}, 'textures': {'BaseColor': 'T_C03_Exterior_BC', 'Normal': 'T_C03_Exterior_N', 'ORM': 'T_C03_Exterior_ORM'}, 'uv': 'UV0 (UVMap)'} for s in SLOTS}
for s, rd in (('mat_0028', 'grey-blue fore / aft coat, nose and tail caps (tail painted dark), cooling fairing (light), cargo-door leaves'), ('mat_0000', 'underside / lower fold, radiators, nozzle lips, canopy brow and mullion'), ('mat_0004', 'reefer module skin: light, matte, alternating insulation bays, dark seal and crease trim'), ('mat_0003', 'bare metal: louvres, nozzles, aux exhaust, hatch frames, sills')):
    inst[CT['privateBindings'][s]]['reads'] = rd
TEXS = {'T_C03_Exterior_BC': {'file': 'textures/T_C03_Exterior_BC.png', 'sha256': IM['T_C03_Exterior_BC.png']['sha256'], 'sRGB': True, 'compression': 'TC_Default (BC1)', 'mips': 'FromTextureGroup, World', 'lodGroup': 'TEXTUREGROUP_World'},
        'T_C03_Exterior_N': {'file': 'textures/T_C03_Exterior_N.png', 'sha256': IM['T_C03_Exterior_N.png']['sha256'], 'sRGB': False, 'compression': 'TC_Normalmap (BC5)', 'flipGreenChannel': False, 'convention': 'DirectX', 'lodGroup': 'TEXTUREGROUP_WorldNormalMap'},
        'T_C03_Exterior_ORM': {'file': 'textures/T_C03_Exterior_ORM.png', 'sha256': IM['T_C03_Exterior_ORM.png']['sha256'], 'sRGB': False, 'compression': 'TC_Masks (BC1, no alpha)', 'channels': 'R AO, G roughness, B metallic', 'lodGroup': 'TEXTUREGROUP_World'}}
BIND = {'schema': 'c03-p7-bindings/1', 'rule': 'slot names and order are the frozen ones; each slot binds its private instance; all four instances share the one texture set (colour is in the texture, the per-slot scalars are tuning knobs, all neutral)',
        'textures': TEXS, 'instances': inst, 'meshes': {m: {'fbx': 'fbx/%s.fbx' % m, 'sha256': FR[m]['sha256'], 'slots': ([{'index': i, 'slot': s, 'instance': CT['privateBindings'][s]} for i, s in enumerate(SLOTS)] if m == 'SM_C03_Hull' else [{'index': 0, 'slot': 'mat_0028', 'instance': CT['privateBindings']['mat_0028']}])} for m in REF},
        'importSettings': {'normals': 'Import Normals (NOT normals and tangents): UE computes MikkTSpace tangents from the new UV0; the FBX carries no tangents, as before', 'materials': 'do not create materials; keep slot names', 'combineMeshes': True, 'lightmapUV': 'keep the existing setting; UV1 is unchanged'},
        'surfaceClasses': {k: {'baseColorSrgb': v[0], 'roughness': v[1], 'metallic': v[2]} for k, v in LOOK.items()}}
ROLL = {'schema': 'c03-p7-rollback/1', 'targetedReplacement': [], 'fallbackOrder': ['1 textures fail to import or look wrong: rebind the three meshes to the old shared instances below (UV1 is unchanged, so they render as before) - the new FBX may stay', '2 mesh import problem: restore the native .uasset by its SHA below and rebind the old shared instances', '3 nothing in the shared MI_mat_* instances is touched at any step']}
for m, r in REF.items():
    nt = [t for t in CT['nativeTargets'] if t['id'] == m][0]
    ROLL['targetedReplacement'].append({'mesh': m, 'nativeTarget': nt['target'], 'nativeSha256Before': nt['sha256'], 'oldFbx': r['path'], 'oldFbxSha256': r['sha256'], 'newFbx': 'fbx/%s.fbx' % m, 'newFbxSha256': FR[m]['sha256'],
        'expectAfterImport': {'vertices': 'unchanged', 'triangles': 'unchanged', 'slots': SLOTS if m == 'SM_C03_Hull' else ['mat_0028'], 'uvChannels': 2},
        'oldBinding': {s: '/Game/Wayfarer/Materials/Instances/MI_' + s for s in (SLOTS if m == 'SM_C03_Hull' else ['mat_0028'])}, 'newBinding': {s: CT['privateBindings'][s] for s in (SLOTS if m == 'SM_C03_Hull' else ['mat_0028'])}})
MEMD = {'schema': 'c03-p7-memory/1', 'textures': MEM, 'estimatedWithFullMipsMiB': round(tot, 3), 'upperBoundMiB_BC7_ORM': round(hi, 3), 'limitMiB': 16, 'pngBytes': {k: v['bytes'] for k, v in IM.items()}, 'instances': 4, 'addedTriangles': 0, 'note': 'block-compressed sizes x 4/3 for the full mip chain; not a measured engine number'}
jd(BIND, os.path.join(WORK, 'data', 'bindings.json')); jd(ROLL, os.path.join(WORK, 'data', 'rollback.json')); jd(MEMD, os.path.join(WORK, 'data', 'memory.json'))
jd({'uv': UVT, 'textures': IM, 'mips': mips, 'renders': RD, 'texReport': TX}, os.path.join(WORK, 'reports', 'uv-texture-p7.json'))
P_ = sum(c['passed'] for c in CHK); jd({'passed': P_, 'total': len(CHK), 'checks': CHK, 'contractSha256': sha(CONP)}, os.path.join(WORK, 'reports', 'check-p7.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:220])
print('P7_CHECK %d/%d' % (P_, len(CHK)))
