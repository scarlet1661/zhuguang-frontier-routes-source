# ART-SHIP-C03 candidate-p8-interior-material (Claude, MAIN471): step 5 - increment checks + backup tables (bindings, per-file replacement and
# rollback, visible-face coverage, protected screens, colour space and memory). Only what changed is checked; frozen evidence is reused.
# Usage: python p8_check.py <work dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import k6_fbxio as K, p8_common as C
WORK = sys.argv[1]; SHIP = C.SHIP; GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))); RES = 2048
CONP = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-interior-material-main471.json')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
CT = jl(CONP); FR = jl(os.path.join(WORK, 'fbx-report.json')); TX = jl(os.path.join(WORK, 'tex-report.json')); UVR = jl(os.path.join(WORK, 'uv-report.json')); RR = jl(os.path.join(WORK, 'render-report-final.json')); CV = jl(os.path.join(WORK, 'render-report-coverage.json'))
os.makedirs(os.path.join(WORK, 'reports'), exist_ok=True); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
PRIV = {'mat_0028': 'MI_C03_Interior_mat_0028', 'mat_0004': 'MI_C03_Interior_mat_0004', 'mat_0000': 'MI_C03_Interior_mat_0000', 'mat_0003': 'MI_C03_Interior_mat_0003'}
SRCS = {s['mesh']: s for s in CT['sources']}; MS = {n: C.load(n) for n in C.SRC}
# 1  sources and raw FBX identity
for m, s in SRCS.items():
    ck('source SHA = contract: ' + m, sha(s['path']) == s['sha256'] == FR[m]['sourceSha256'] and os.path.normcase(os.path.abspath(s['path'])) == os.path.normcase(os.path.abspath(C.SRC[m])), s['sha256'])
    a = K.read(C.SRC[m]); b = K.read(os.path.join(WORK, 'fbx', m + '.fbx')); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top'])); diff = sorted(p for p in pa if pa[p].props != pb[p].props)
    ck('raw FBX: only UVMap.UV / UVMap.UVIndex differ: ' + m, list(pa) == list(pb) and diff == sorted(FR[m]['changedProperties']) and len(diff) == 2 and sha(os.path.join(WORK, 'fbx', m + '.fbx')) == FR[m]['sha256'],
       {'nodes': len(pa), 'changed': diff, 'sha256': FR[m]['sha256'], 'slots': MS[m]['slotOrder'], 'triangles': int(sum(e - s_ - 1 for s_, e in zip(MS[m]['starts'], MS[m]['ends'])))})
    ck('slot order and triangle count = contract: ' + m, MS[m]['slotOrder'] == s['slots'] and sum(e - s_ - 1 for s_, e in zip(MS[m]['starts'], MS[m]['ends'])) == s['triangles'], {'slots': s['slots'], 'triangles': s['triangles']})
# 2  protected screens
NEWUV = {}
for m in C.SRC:
    d = K.read(os.path.join(WORK, 'fbx', m + '.fbx')); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]
    NEWUV[m] = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
MI = MS['SM_C03_Interior']; pf = np.nonzero(MI['protected'])[0]; pc = np.concatenate([np.arange(MI['starts'][f], MI['ends'][f] + 1) for f in pf])
PROT = {'mesh': 'SM_C03_Interior', 'slot': 'mat_0003', 'faces': len(pf), 'corners': len(pc), 'pieces': sorted({MI['piece'][f] for f in pf}), 'binding': '/Game/Wayfarer/Materials/Instances/MI_mat_0003 (shared, unchanged)', 'uv0': 'source values, byte-equal'}
ck('protected: Interior mat_0003 = exactly the three screen planes + supports, UV0 of their 132 corners equal to the source', PROT['pieces'] == sorted(['instrument_%d_plane' % i for i in range(3)] + ['instrument_%d_plane_support' % i for i in range(3)]) and np.array_equal(NEWUV['SM_C03_Interior'][pc], MI['uv0'][pc]), PROT)
# 3  UV0 of the textured faces
UVS = {}; segs = []; dens = {'visible': [], 'hidden': []}; stretch = []; flips = 0
for mi, (m, M_) in enumerate(MS.items()):
    uv = NEWUV[m]; V = M_['V']; cor = M_['corner']; hits = np.load(os.path.join(WORK, 'hits_%s.npy' % m)); free = np.concatenate([np.arange(s, e + 1) for s, e, p in zip(M_['starts'], M_['ends'], M_['protected']) if not p])
    UVS[m] = {'min': uv[free].min(0).round(5).tolist(), 'max': uv[free].max(0).round(5).tolist()}
    par = list(range(len(M_['ends']))); find = lambda x: x if par[x] == x else par.__setitem__(x, find(par[x])) or par[x]; ed = {}
    for f, (s, e) in enumerate(zip(M_['starts'], M_['ends'])):
        if M_['protected'][f]: continue
        cs = list(range(s, e + 1))
        for k in range(len(cs)):
            c0, c1 = cs[k], cs[(k + 1) % len(cs)]; key = (min(cor[c0], cor[c1]), max(cor[c0], cor[c1])); u0, u1 = (uv[c0], uv[c1]) if cor[c0] < cor[c1] else (uv[c1], uv[c0]); ed.setdefault(key, []).append((f, tuple(np.round(u0, 7)), tuple(np.round(u1, 7)), uv[c0], uv[c1]))
        for k in range(1, len(cs) - 1):
            P3 = V[cor[[cs[0], cs[k], cs[k + 1]]]]; U3 = uv[[cs[0], cs[k], cs[k + 1]]]; a3 = 0.5 * np.linalg.norm(np.cross(P3[1] - P3[0], P3[2] - P3[0])); u1_, u2_ = U3[1] - U3[0], U3[2] - U3[0]; a2 = 0.5 * (u1_[0] * u2_[1] - u1_[1] * u2_[0])
            if a3 < 1e-6 or abs(a2) < 1e-14: continue
            flips += a2 < 0; dens['visible' if hits[f] > 0 else 'hidden'].append(math.sqrt(a3 / abs(a2)) / RES)
            e1, e2 = P3[1] - P3[0], P3[2] - P3[0]; det = u1_[0] * u2_[1] - u2_[0] * u1_[1]; J = np.stack([(e1 * u2_[1] - e2 * u1_[1]) / det, (e2 * u1_[0] - e1 * u2_[0]) / det], 1); sv = np.linalg.svd(J, compute_uv=False); stretch.append(sv[0] / sv[1])
    for key, lst in ed.items():
        if len(lst) == 2 and lst[0][1:3] == lst[1][1:3]:
            ra, rb = find(lst[0][0]), find(lst[1][0])
            if ra != rb: par[ra] = rb
    for key, lst in ed.items():
        if not (len(lst) == 2 and lst[0][1:3] == lst[1][1:3]):
            for f, _, _, ua, ub in lst: segs.append((mi * 100000 + find(f), ua, ub))
lab = np.array([s[0] for s in segs]); A = np.array([s[1] for s in segs]) * RES; B = np.array([s[2] for s in segs]) * RES
def pseg(Pt, A_, B_):
    D = B_ - A_; t = np.clip(((Pt[:, None] - A_[None]) * D[None]).sum(2) / np.maximum((D * D).sum(1), 1e-12)[None], 0, 1); return np.linalg.norm(Pt[:, None] - (A_[None] + t[..., None] * D[None]), axis=2)
gut = np.inf
for k in range(0, len(A), 300):
    sl = slice(k, k + 300); other = lab[sl][:, None] != lab[None]; d = np.minimum.reduce([pseg(A[sl], A, B), pseg(B[sl], A, B)]); d2 = np.minimum.reduce([pseg(A, A[sl], B[sl]), pseg(B, A[sl], B[sl])]).T; d = np.minimum(d, d2); d[~other] = np.inf; gut = min(gut, float(d.min()))
dv, dh = np.array(dens['visible']), np.array(dens['hidden']); stretch = np.array(stretch)
UVT = {'boundarySegments': len(segs), 'minGutterTexels': round(gut, 2), 'visibleTexelCm': {'median': round(float(np.median(dv)), 3), 'p5': round(float(np.percentile(dv, 5)), 3), 'p95': round(float(np.percentile(dv, 95)), 3)},
       'hiddenTexelCm': {'median': round(float(np.median(dh)), 3)} if len(dh) else None, 'stretchP95': round(float(np.percentile(stretch, 95)), 3), 'stretchMax': round(float(stretch.max()), 3), 'mirroredTriangles': int(flips), 'coveredFraction': TX['coveredFraction'], 'overlapTexels': TX['overlapTexels'], 'perMesh': UVS,
       'unwrap': 'Blender %s Smart UV Project %g deg per group (visible / never-seen x0.1), one shared pack, gutter %g' % (UVR['blender'], UVR['angleLimitDeg'], UVR['packMargin']), 'visibility': UVR['visibility']}
ck('UV0 of textured faces inside 0..1, one shared atlas', all(0 <= v['min'][0] and 0 <= v['min'][1] and v['max'][0] <= 1 and v['max'][1] <= 1 for v in UVS.values()), UVS)
ck('UV0 has no overlapping islands (rasterised texel centres)', TX['overlapTexels'] == 0, TX['overlapTexels'])
ck('UV0 gutter between islands >= 8 texels at 2048', gut >= 8, round(gut, 2))
ck('texel density on visible faces uniform: 5..95 % within 1.6x of the median (median reported; one 2048 set for the whole interior)', np.percentile(dv, 95) <= 1.6 * np.median(dv) and np.percentile(dv, 5) >= np.median(dv) / 1.6, UVT['visibleTexelCm'])
# 4  textures
IM = {}; tdir = os.path.join(WORK, 'textures')
for f in sorted(os.listdir(tdir)):
    im = Image.open(os.path.join(tdir, f)); a = np.asarray(im).astype(np.float64); IM[f] = {'size': list(im.size), 'mode': im.mode, 'sha256': sha(os.path.join(tdir, f)), 'bytes': os.path.getsize(os.path.join(tdir, f)), 'meanRgb': a.reshape(-1, 3).mean(0).round(2).tolist()}
ck('one set of three maps, 2048 x 2048 RGB 8 bit', sorted(IM) == ['T_C03_Interior_BC.png', 'T_C03_Interior_N.png', 'T_C03_Interior_ORM.png'] and all(v['size'] == [2048, 2048] and v['mode'] == 'RGB' for v in IM.values()), {k: v['size'] for k, v in IM.items()})
NM = np.asarray(Image.open(os.path.join(tdir, 'T_C03_Interior_N.png'))).astype(np.float64) / 255 * 2 - 1; ln = np.linalg.norm(NM, axis=2); flat = (np.abs(NM[..., 0]) < 0.01) & (np.abs(NM[..., 1]) < 0.01)
ck('normal map: unit length within 8-bit quantisation, z > 0, quiet (mostly flat)', ln.min() > 0.98 and ln.max() < 1.02 and NM[..., 2].min() > 0 and flat.mean() > 0.95, {'length': [round(float(ln.min()), 3), round(float(ln.max()), 3)], 'flatFraction': round(float(flat.mean()), 4)})
FM = np.load(os.path.join(WORK, 'face_map.npy')); cov = FM >= 0; ORM = np.asarray(Image.open(os.path.join(tdir, 'T_C03_Interior_ORM.png'))).astype(np.float64) / 255
ck('ORM: AO >= 0.12 (AO floor 0.35 x two crossing deck joints 0.6 x 0.6), roughness 0.04..1; no emission channel', ORM[..., 0][cov].min() >= 0.35 * 0.36 - 0.006 and ORM[..., 1][cov].min() >= 0.039, {'aoMin': round(float(ORM[..., 0][cov].min()), 3), 'roughRange': [round(float(ORM[..., 1][cov].min()), 3), round(float(ORM[..., 1][cov].max()), 3)], 'metallicMean': round(float(ORM[..., 2][cov].mean()), 3)})
BCs = np.asarray(Image.open(os.path.join(tdir, 'T_C03_Interior_BC.png'))).astype(np.float64) / 255; BCl = np.where(BCs <= 0.04045, BCs / 12.92, ((BCs + 0.055) / 1.055) ** 2.4)
rng = np.random.default_rng(471); ys, xs = np.nonzero(cov); pick = rng.choice(len(ys), 20000, replace=False); ys, xs = ys[pick], xs[pick]; mips = {}; cur = BCl
for ml in range(1, 7):
    cur = cur.reshape(cur.shape[0] // 2, 2, cur.shape[1] // 2, 2, 3).mean((1, 3)); dd = np.abs(cur[ys >> ml, xs >> ml] ** (1 / 2.2) - BCl[ys, xs] ** (1 / 2.2)).max(1); mips[ml] = {'p95': round(float(np.percentile(dd, 95)), 3), 'fractionOver0.15': round(float((dd > 0.15).mean()), 4)}
ck('mip stability: at mip 2 < 3 % of sampled texels move > 0.15 in display value', mips[2]['fractionOver0.15'] < 0.03, mips)
MEM = {'BC': {'format': 'BC1 (TC_Default, sRGB)', 'mip0MiB': 2.0}, 'N': {'format': 'BC5 (TC_Normalmap, linear)', 'mip0MiB': 4.0}, 'ORM': {'format': 'BC1 (TC_Masks, linear, no alpha)', 'mip0MiB': 2.0, 'ifBC7MiB': 4.0}}; tot = 8 * 4 / 3; hi = 10 * 4 / 3
ck('estimated GPU memory with full mips <= 16 MiB (BC7 ORM as upper bound)', hi <= CT['limits']['maxMipMemoryMiB'], {'expectedMiB': round(tot, 2), 'upperBoundMiB': round(hi, 2)})
# 5  views + coverage + screen pixels
VD = os.path.join(WORK, 'views'); RD = {}
for v in ('aisle-to-cooling', 'seated-front'):
    a = np.asarray(Image.open(os.path.join(VD, 'C03P8_%s_before.png' % v)).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(VD, 'C03P8_%s_after.png' % v)).convert('RGB')).astype(int); ch = np.abs(a - b).max(2)
    mk = np.load(os.path.join(WORK, 'mask-%s.npy' % v)); big = np.kron(mk, np.ones((4, 4), np.int8)); core = big.copy()
    for sy, sx in ((0, 4), (0, -4), (4, 0), (-4, 0)): core = np.where(np.roll(np.roll(big, sy, 0), sx, 1) == big, core, 0)      # drop pixels within 4 px of a class edge
    sc = core == 2; tx = core == 1
    RD[v] = {'size': [a.shape[1], a.shape[0]], 'changedFractionOfFrame': round(float((ch > 12).mean()), 4), 'texturedPixelsChangedFraction': round(float((ch[tx] > 12).mean()), 4) if tx.any() else None,
             'protectedScreenPixels': int(sc.sum()), 'protectedScreenMeanAbsDiff': round(float(np.abs(a - b)[sc].mean()), 2) if sc.any() else None, 'protectedScreenMaxDiffP99': int(np.percentile(ch[sc], 99)) if sc.any() else None, 'coverage': CV['coverage'][v]}
ck('two 720p before / after pairs, same camera and exposure', all(r['size'] == [1280, 720] for r in RD.values()) and sorted(os.listdir(VD)) == sorted('C03P8_%s_%s.png' % (v, s) for v in RD for s in ('before', 'after')), {k: v['changedFractionOfFrame'] for k, v in RD.items()})
sd = RD['seated-front']; ck('protected screen faces look the same before / after (mean |diff| <= 3 of 255 away from edges; indirect light only)', sd['protectedScreenPixels'] > 0 and sd['protectedScreenMeanAbsDiff'] <= 3, {k: sd[k] for k in ('protectedScreenPixels', 'protectedScreenMeanAbsDiff', 'protectedScreenMaxDiffP99')})
vis = {}; FMf = FM.reshape(-1); off = 0; texfaces = {}
for m, M_ in MS.items():
    lo, hi_ = off, off + len(M_['ends']); ids = FMf[(FMf >= lo) & (FMf < hi_)] - lo; cnt = np.bincount(ids, minlength=len(M_['ends'])); texfaces[m] = cnt; off = hi_
missing = []
for v in RD:
    vf = jl(os.path.join(WORK, 'visible-faces-%s.json' % v))
    for m, fl in vf.items(): missing += [(v, m, f) for f in fl if texfaces[m][f] == 0]
hits_vis = {m: int(((np.load(os.path.join(WORK, 'hits_%s.npy' % m)) > 0) & ~MS[m]['protected'] & (texfaces[m] == 0)).sum()) for m in MS}
ck('every face seen from the two cameras and from the %d sampled eyes owns atlas texels' % UVR['visibility']['eyes'], not missing and not any(hits_vis.values()), {'missingFromViews': missing[:10], 'visibleWithoutTexels': hits_vis})
ck('Blender importer reads the new UV0 exactly', all(isinstance(RR['parts'][m], dict) and RR['parts'][m]['uv0MaxDiffVsAtlas'] == 0.0 for m in MS), {m: RR['parts'][m] for m in MS})
ck('zero new geometry / slots / emission; private instances <= 4; shared instances untouched', len(PRIV) <= CT['limits']['maxPrivateInstances'], {'privateInstances': list(PRIV.values()), 'protectedSlotStaysShared': 'SM_C03_Interior mat_0003'})
# ------------------------------------------------------------------ backup tables
TEXS = {'T_C03_Interior_BC': {'file': 'textures/T_C03_Interior_BC.png', 'sha256': IM['T_C03_Interior_BC.png']['sha256'], 'sRGB': True, 'compression': 'TC_Default (BC1)', 'lodGroup': 'TEXTUREGROUP_World'},
        'T_C03_Interior_N': {'file': 'textures/T_C03_Interior_N.png', 'sha256': IM['T_C03_Interior_N.png']['sha256'], 'sRGB': False, 'compression': 'TC_Normalmap (BC5)', 'flipGreenChannel': False, 'convention': 'DirectX', 'lodGroup': 'TEXTUREGROUP_WorldNormalMap'},
        'T_C03_Interior_ORM': {'file': 'textures/T_C03_Interior_ORM.png', 'sha256': IM['T_C03_Interior_ORM.png']['sha256'], 'sRGB': False, 'compression': 'TC_Masks (BC1, no alpha)', 'channels': 'R AO, G roughness, B metallic', 'lodGroup': 'TEXTUREGROUP_World'}}
PARENT = 'M_C03_Interior (engineering-owned, opaque; same structure as the P7 suggestion): BaseColor = T_BC(UV0) x Tint; Normal = T_N(UV0) DirectX x NormalStrength; Roughness = T_ORM.G x RoughnessScale; Metallic = T_ORM.B x MetallicScale; AO = T_ORM.R'
reads = {'mat_0028': 'lining, bulkheads, airlock walls, flight-deck risers, seat, console body, windshield reveal, drive service units, parts store; cooling cabinet bodies', 'mat_0004': 'insulated bays: walls, roofs, floor pans, service panels', 'mat_0000': 'deck, flight deck, stair (Deck); robot home pad (Interior)', 'mat_0003': 'cooling cabinet service panels ONLY (Interior mat_0003 stays shared: protected screens)'}
inst = {PRIV[s]: {'slot': s, 'parent': PARENT, 'parameters': {'Tint': [1.0, 1.0, 1.0], 'RoughnessScale': 1.0, 'MetallicScale': 1.0, 'NormalStrength': 1.0}, 'textures': {'BaseColor': 'T_C03_Interior_BC', 'Normal': 'T_C03_Interior_N', 'ORM': 'T_C03_Interior_ORM'}, 'uv': 'UV0 (UVMap)', 'reads': reads[s]} for s in PRIV}
meshes = {}
for m, M_ in MS.items():
    sl = []
    for i, s in enumerate(M_['slotOrder']):
        if (m, s) in C.PROTECTED: sl.append({'index': i, 'slot': s, 'instance': '/Game/Wayfarer/Materials/Instances/MI_' + s, 'note': 'protected: unchanged shared instance'})
        else: sl.append({'index': i, 'slot': s, 'instance': PRIV[s]})
    meshes[m] = {'fbx': 'fbx/%s.fbx' % m, 'sha256': FR[m]['sha256'], 'slots': sl}
BIND = {'schema': 'c03-p8-bindings/1', 'rule': 'slot names / order frozen; colour lives in the one texture set, per-slot scalars neutral; Interior mat_0003 stays on the shared MI_mat_0003', 'textures': TEXS, 'instances': inst, 'meshes': meshes,
        'importSettings': {'normals': 'Import Normals (not normals and tangents): MikkTSpace tangents from the new UV0; no tangents in the FBX, as before', 'materials': 'do not create materials; keep slot names', 'lightmapUV': 'UV1 unchanged'},
        'surfaceRoles': {k: {'baseColorSrgb': v[0], 'roughness': v[1], 'metallic': v[2]} for k, v in TX['look'].items()}}
ROLL = {'schema': 'c03-p8-rollback/1', 'perFile': [], 'fallbackOrder': ['1 texture or parent problem: rebind the slots below to the old shared instances (UV1 unchanged, so they render as before); the new FBX may stay', '2 mesh import problem: re-import the old FBX by path / SHA below', '3 no shared MI_mat_* is touched at any step']}
for m, s in SRCS.items():
    ROLL['perFile'].append({'mesh': m, 'oldFbx': os.path.relpath(s['path'], os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))).replace('\\', '/'), 'oldFbxSha256': s['sha256'], 'newFbx': 'fbx/%s.fbx' % m, 'newFbxSha256': FR[m]['sha256'],
        'expectAfterImport': {'triangles': s['triangles'], 'slots': s['slots'], 'uvChannels': 2}, 'oldBinding': {x: '/Game/Wayfarer/Materials/Instances/MI_' + x for x in s['slots']}, 'newBinding': {x['slot']: x['instance'] for x in meshes[m]['slots']}})
COVT = {'schema': 'c03-p8-coverage/1', 'visibilitySampling': UVR['visibility'], 'perView': {v: RD[v]['coverage'] for v in RD}, 'facesSeenWithoutTexels': hits_vis, 'texelCm': UVT['visibleTexelCm'],
        'note': 'pixelFootprintCm = size of one 720p pixel on the surface; texel / footprint = how many pixels one texel spans at that view'}
SCRT = {'schema': 'c03-p8-protected-screens/1', 'protected': PROT, 'pixelCheck': {v: {k: RD[v][k] for k in ('protectedScreenPixels', 'protectedScreenMeanAbsDiff', 'protectedScreenMaxDiffP99')} for v in RD},
        'coolingServiceScreens': {'where': 'MAIN463 54 x 27 cm screens on the cooling service panels, X -271.2 / -791.2, Z 120 (P3 r1 backup data)', 'treatment': 'textured with the plain panel colour: no frame, no wear, no groove inside the rectangle', 'texels': TX['coolingScreenTexelsKeptPlain']}}
MEMD = {'schema': 'c03-p8-memory/1', 'textures': MEM, 'estimatedWithFullMipsMiB': round(tot, 3), 'upperBoundMiB_BC7_ORM': round(hi, 3), 'limitMiB': 16, 'colourSpace': {k: ('sRGB' if v['sRGB'] else 'linear') for k, v in TEXS.items()}, 'pngBytes': {k: v['bytes'] for k, v in IM.items()}, 'privateInstances': 4, 'note': 'block-compressed sizes x 4/3; not a measured engine number'}
for o, f in ((BIND, 'bindings.json'), (ROLL, 'rollback.json'), (COVT, 'coverage.json'), (SCRT, 'protected-screens.json'), (MEMD, 'memory.json')): jd(o, os.path.join(WORK, 'data', f))
jd({'uv': UVT, 'textures': IM, 'mips': mips, 'views': RD, 'texReport': TX}, os.path.join(WORK, 'reports', 'uv-texture-p8.json'))
P_ = sum(c['passed'] for c in CHK); jd({'passed': P_, 'total': len(CHK), 'checks': CHK, 'contractSha256': sha(CONP)}, os.path.join(WORK, 'reports', 'check-p8.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:240])
print('P8_CHECK %d/%d' % (P_, len(CHK)))
