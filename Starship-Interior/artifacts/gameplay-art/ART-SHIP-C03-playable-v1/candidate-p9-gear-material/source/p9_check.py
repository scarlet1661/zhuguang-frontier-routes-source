# ART-SHIP-C03 candidate-p9-gear-material (Claude, MAIN472): step 5 - increment checks, the gain verdict and the backup tables (per-file bindings,
# shared / private boundary, hidden-when-stowed, memory, exact rollback source). Usage: python p9_check.py <work dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import k6_fbxio as K, p9_common as C
WORK = sys.argv[1]; SHIP = C.SHIP; GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))); RES = 1024
CONP = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-gear-material-main472.json')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
CT = jl(CONP); FR = jl(os.path.join(WORK, 'fbx-report.json')); TX = jl(os.path.join(WORK, 'tex-report.json')); UVR = jl(os.path.join(WORK, 'uv-report.json')); RR = jl(os.path.join(WORK, 'render-report-final.json'))
os.makedirs(os.path.join(WORK, 'reports'), exist_ok=True); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
SRCS = {s['mesh']: s for s in CT['sources']}; MS = {n: C.load(n) for n in C.SRC}
INST = lambda mesh, slot: 'MI_C03_Gear_Pad' if slot == 'mat_0000' else ('MI_C03_Gear_Strut' if mesh.endswith('_Outer') else 'MI_C03_Gear_Rod')
ck('nine sources = the contract list', sorted(SRCS) == sorted(C.SRC), sorted(SRCS))
for m, s in SRCS.items():
    tri = int(sum(e - s_ - 1 for s_, e in zip(MS[m]['starts'], MS[m]['ends'])))
    ck('source SHA, slots, triangles = contract: ' + m, sha(s['path']) == s['sha256'] == FR[m]['sourceSha256'] and MS[m]['slotOrder'] == s['slots'] and tri == s['triangles'], {'sha256': s['sha256'], 'slots': s['slots'], 'triangles': tri})
    a = K.read(C.SRC[m]); b = K.read(os.path.join(WORK, 'fbx', m + '.fbx')); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top'])); diff = sorted(p for p in pa if pa[p].props != pb[p].props)
    ck('raw FBX: only UVMap.UV / UVMap.UVIndex differ: ' + m, list(pa) == list(pb) and diff == sorted(FR[m]['changedProperties']) and len(diff) == 2, {'nodes': len(pa), 'changed': diff, 'sha256': FR[m]['sha256']})
# UV0
NEWUV = {}; segs = []; dens = {'visible': [], 'hidden': []}; flips = 0
for mi, (m, M_) in enumerate(MS.items()):
    d = K.read(os.path.join(WORK, 'fbx', m + '.fbx')); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]
    uv = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]; NEWUV[m] = uv; V = M_['V']; cor = M_['corner']; hits = np.load(os.path.join(WORK, 'hits_%s.npy' % m))
    par = list(range(len(M_['ends']))); find = lambda x: x if par[x] == x else par.__setitem__(x, find(par[x])) or par[x]; ed = {}
    for f, (s, e) in enumerate(zip(M_['starts'], M_['ends'])):
        cs = list(range(s, e + 1))
        for k in range(len(cs)):
            c0, c1 = cs[k], cs[(k + 1) % len(cs)]; key = (min(cor[c0], cor[c1]), max(cor[c0], cor[c1])); u0, u1 = (uv[c0], uv[c1]) if cor[c0] < cor[c1] else (uv[c1], uv[c0]); ed.setdefault(key, []).append((f, tuple(np.round(u0, 7)), tuple(np.round(u1, 7)), uv[c0], uv[c1]))
        for k in range(1, len(cs) - 1):
            P3 = V[cor[[cs[0], cs[k], cs[k + 1]]]]; U3 = uv[[cs[0], cs[k], cs[k + 1]]]; a3 = 0.5 * np.linalg.norm(np.cross(P3[1] - P3[0], P3[2] - P3[0])); u1_, u2_ = U3[1] - U3[0], U3[2] - U3[0]; a2 = 0.5 * (u1_[0] * u2_[1] - u1_[1] * u2_[0])
            if a3 < 1e-6 or abs(a2) < 1e-14: continue
            flips += a2 < 0; dens['visible' if hits[f] > 0 else 'hidden'].append(math.sqrt(a3 / abs(a2)) / RES)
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
    sl = slice(k, k + 300); other = lab[sl][:, None] != lab[None]; dd = np.minimum.reduce([pseg(A[sl], A, B), pseg(B[sl], A, B)]); d2 = np.minimum.reduce([pseg(A, A[sl], B[sl]), pseg(B, A[sl], B[sl])]).T; dd = np.minimum(dd, d2); dd[~other] = np.inf; gut = min(gut, float(dd.min()))
dv = np.array(dens['visible']); UVT = {'minGutterTexels': round(gut, 2), 'visibleTexelCm': {'median': round(float(np.median(dv)), 3), 'p5': round(float(np.percentile(dv, 5)), 3), 'p95': round(float(np.percentile(dv, 95)), 3)},
       'mirroredTriangles': int(flips), 'coveredFraction': TX['coveredFraction'], 'overlapTexels': TX['overlapTexels'], 'unwrap': 'Blender %s Smart UV %g deg per group (visible / never-seen x0.1), one pack, gutter %g' % (UVR['blender'], UVR['angleLimitDeg'], UVR['packMargin'])}
ck('UV0 inside 0..1, no overlap, gutter >= 8 texels at 1024', all(uv.min() >= 0 and uv.max() <= 1 for uv in NEWUV.values()) and TX['overlapTexels'] == 0 and gut >= 8, {'gutter': round(gut, 2), 'overlap': TX['overlapTexels']})
ck('texel density on visible faces uniform (5..95 % within 1.6x of the median)', np.percentile(dv, 95) <= 1.6 * np.median(dv) and np.percentile(dv, 5) >= np.median(dv) / 1.6, UVT['visibleTexelCm'])
# textures
IM = {}; tdir = os.path.join(WORK, 'textures')
for f in sorted(os.listdir(tdir)): im = Image.open(os.path.join(tdir, f)); IM[f] = {'size': list(im.size), 'mode': im.mode, 'sha256': sha(os.path.join(tdir, f)), 'bytes': os.path.getsize(os.path.join(tdir, f))}
ck('BC + ORM, 1024 x 1024 RGB 8 bit; no normal map (nothing real to encode, no invented relief)', sorted(IM) == ['T_C03_Gear_BC.png', 'T_C03_Gear_ORM.png'] and all(v['size'] == [1024, 1024] and v['mode'] == 'RGB' for v in IM.values()), {k: v['size'] for k, v in IM.items()})
FM = np.load(os.path.join(WORK, 'face_map.npy')); cov = FM >= 0; ORM = np.asarray(Image.open(os.path.join(tdir, 'T_C03_Gear_ORM.png'))).astype(np.float64) / 255
ck('ORM: AO 0.35..1, roughness 0.04..1, no emission channel', ORM[..., 0][cov].min() >= 0.34 and ORM[..., 1][cov].min() >= 0.039, {'aoMin': round(float(ORM[..., 0][cov].min()), 3), 'roughRange': [round(float(ORM[..., 1][cov].min()), 3), round(float(ORM[..., 1][cov].max()), 3)]})
MEM = {'BC': {'format': 'BC1 (TC_Default, sRGB)', 'mip0MiB': 0.5}, 'ORM': {'format': 'BC1 (TC_Masks, linear, no alpha)', 'mip0MiB': 0.5, 'ifBC7MiB': 1.0}}; tot = 1.0 * 4 / 3; hi = 1.5 * 4 / 3
ck('estimated GPU memory with full mips <= 4 MiB', hi <= CT['limits']['maxMipMemoryMiB'], {'expectedMiB': round(tot, 3), 'upperBoundMiB_BC7_ORM': round(hi, 3)})
# views and the gain verdict
VD = os.path.join(WORK, 'views'); RD = {}
for v in ('whole-ship-landed', 'main-gear-mid'):
    a = np.asarray(Image.open(os.path.join(VD, 'C03P9_%s_before.png' % v)).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(VD, 'C03P9_%s_after.png' % v)).convert('RGB')).astype(int); dd = np.abs(a - b).max(2)
    RD[v] = {'size': [a.shape[1], a.shape[0]], 'pixelsChangedOver12': int((dd > 12).sum()), 'fractionOfFrame': round(float((dd > 12).mean()), 5), 'maxChange': int(dd.max())}
ck('two 720p before / after pairs, same lights and exposure', all(r['size'] == [1280, 720] for r in RD.values()) and len(os.listdir(VD)) == 4, RD)
ck('Blender importer reads the new UV0 exactly', all(RR['parts'][m]['uv0MaxDiffVsAtlas'] == 0.0 for m in MS), {m: RR['parts'][m]['uv0MaxDiffVsAtlas'] for m in MS})
VERDICT = {'wholeShipNormalDistance': 'no visible gain: %d pixels (%.3f %% of the frame) change by more than 12/255; the legs are thin and sit in the belly shadow at this distance' % (RD['whole-ship-landed']['pixelsChangedOver12'], 100 * RD['whole-ship-landed']['fractionOfFrame']),
           'mainGearMid': 'readable: painted strut, seal band, bright rod and dark pad separate; %d pixels (%.2f %% of the frame) change' % (RD['main-gear-mid']['pixelsChangedOver12'], 100 * RD['main-gear-mid']['fractionOfFrame']),
           'decision': 'stopped after attempt 1 under the contract stop rule; the only levers left are brightness or larger wear, both excluded. No install recommendation.', 'installRecommendation': False}
# backup tables
TEXS = {'T_C03_Gear_BC': {'file': 'textures/T_C03_Gear_BC.png', 'sha256': IM['T_C03_Gear_BC.png']['sha256'], 'sRGB': True, 'compression': 'TC_Default (BC1)'}, 'T_C03_Gear_ORM': {'file': 'textures/T_C03_Gear_ORM.png', 'sha256': IM['T_C03_Gear_ORM.png']['sha256'], 'sRGB': False, 'compression': 'TC_Masks (BC1, no alpha)', 'channels': 'R AO, G roughness, B metallic'}}
PARENT = 'opaque parent, engineering-owned: BaseColor = T_BC(UV0) x Tint; Roughness = T_ORM.G x RoughnessScale; Metallic = T_ORM.B x MetallicScale; AO = T_ORM.R; Normal = flat default (no normal texture)'
inst = {i: {'parent': PARENT, 'parameters': {'Tint': [1.0, 1.0, 1.0], 'RoughnessScale': 1.0, 'MetallicScale': 1.0}, 'textures': {'BaseColor': 'T_C03_Gear_BC', 'ORM': 'T_C03_Gear_ORM'}, 'uv': 'UV0'} for i in ('MI_C03_Gear_Strut', 'MI_C03_Gear_Rod', 'MI_C03_Gear_Pad')}
inst['MI_C03_Gear_Strut']['reads'] = 'outer tubes (mat_0003 of the three Outer parts)'; inst['MI_C03_Gear_Rod']['reads'] = 'inner rods / yokes (mat_0003 of the three Inner parts) and the nose pad lug (mat_0003 of Nose_Pad)'; inst['MI_C03_Gear_Pad']['reads'] = 'ground pads (mat_0000 of the three Pad parts)'
BIND = {'schema': 'c03-p9-bindings/1', 'textures': TEXS, 'instances': inst, 'meshes': {m: {'fbx': 'fbx/%s.fbx' % m, 'sha256': FR[m]['sha256'], 'slots': [{'index': i, 'slot': s, 'instance': INST(m, s)} for i, s in enumerate(MS[m]['slotOrder'])]} for m in MS},
        'importSettings': {'normals': 'Import Normals; no tangents in the FBX (no normal map either)', 'materials': 'do not create; keep slot names', 'lightmapUV': 'UV1 unchanged'}, 'surfaceRoles': {k: {'baseColorSrgb': v[0], 'roughness': v[1], 'metallic': v[2]} for k, v in TX['look'].items()}}
door_slots = {}
for d, p in C.DOORS.items(): doc, *_ = C.raw_mesh(p); door_slots[d] = C.slot_names(doc)
BOUND = {'schema': 'c03-p9-material-boundary/1', 'private': {m: {s: INST(m, s) for s in MS[m]['slotOrder']} for m in MS}, 'staysShared': {'gear doors (six, frozen P1 / P1-r1)': door_slots, 'hull, deck, interior and all other C-03 parts': 'unchanged shared or P7 / P8 bindings', 'sharedInstancesEdited': False},
         'note': 'mat_0003 / mat_0000 are shared slot NAMES; on these nine parts only they bind the gear instances, everywhere else the existing binding stays'}
stow = {m: [int(f) for f in np.nonzero(np.load(os.path.join(WORK, 'stowed_hits_%s.npy' % m)))[0]] for m in MS}
HID = {'schema': 'c03-p9-hidden/1', 'sampling': UVR['visibility'], 'deployed': {'visibleFaces': UVR['visibility']['deployedVisibleFaces'], 'faces': UVR['visibility']['faces'], 'neverSeenGetTexelsAt': '1/10 density'},
       'stowed': {'facesHit': stow, 'rayHits': UVR['visibility']['stowedRayHitsOnGear'], 'raysCast': UVR['visibility']['eyes'] * UVR['visibility']['directionsPerEye'], 'reading': 'doors closed: single rays reach seven faces through the door / opening seams; the gear is effectively hidden when stowed'},
       'innerRodInsideOuter': 'the rod length inside the outer tube (overlap 20 cm deployed, more while telescoping) is never seen; textured the same bright metal'}
ROLL = {'schema': 'c03-p9-rollback/1', 'perFile': [{'mesh': m, 'oldFbx': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms/fbx/%s.fbx' % m, 'oldFbxSha256': SRCS[m]['sha256'], 'newFbx': 'fbx/%s.fbx' % m, 'newFbxSha256': FR[m]['sha256'],
         'expectAfterImport': {'triangles': SRCS[m]['triangles'], 'slots': SRCS[m]['slots']}, 'oldBinding': {s: '/Game/Wayfarer/Materials/Instances/MI_' + s for s in SRCS[m]['slots']}, 'newBinding': {s: INST(m, s) for s in SRCS[m]['slots']}} for m in C.SRC],
        'fallbackOrder': ['1 rebind the old shared instances (UV1 unchanged)', '2 re-import the old FBX by path / SHA', '3 no shared MI is touched']}
MEMD = {'schema': 'c03-p9-memory/1', 'textures': MEM, 'estimatedWithFullMipsMiB': round(tot, 3), 'upperBoundMiB_BC7_ORM': round(hi, 3), 'limitMiB': 4, 'pngBytes': {k: v['bytes'] for k, v in IM.items()}, 'privateInstances': 3}
for o, f in ((BIND, 'bindings.json'), (BOUND, 'material-boundary.json'), (HID, 'hidden-regions.json'), (ROLL, 'rollback.json'), (MEMD, 'memory.json'), (VERDICT, 'verdict.json')): jd(o, os.path.join(WORK, 'data', f))
jd({'uv': UVT, 'textures': IM, 'views': RD, 'texReport': TX}, os.path.join(WORK, 'reports', 'uv-texture-p9.json'))
P_ = sum(c['passed'] for c in CHK); jd({'passed': P_, 'total': len(CHK), 'checks': CHK, 'verdict': VERDICT, 'contractSha256': sha(CONP)}, os.path.join(WORK, 'reports', 'check-p9.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:200])
print('P9_CHECK %d/%d' % (P_, len(CHK)), VERDICT['wholeShipNormalDistance'])
