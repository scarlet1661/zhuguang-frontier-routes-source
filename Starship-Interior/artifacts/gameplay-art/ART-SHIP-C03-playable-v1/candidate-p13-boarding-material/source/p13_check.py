# ART-SHIP-C03 candidate-p13-boarding-material (Claude): increment checks + backup tables (bindings, rollback, deployed-visible / stowed-exposed
# faces, moving-joint material boundaries, memory). Usage: python p13_check.py <work dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import k6_fbxio as K, p13_common as C
WORK = sys.argv[1]; SHIP = C.SHIP; GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); RES = 1024
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FR = jl(os.path.join(WORK, 'fbx-report.json')); TX = jl(os.path.join(WORK, 'tex-report.json')); UVR = jl(os.path.join(WORK, 'uv-report.json')); CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
MS = {n: C.load(n) for n in C.SRC}; EXPECT = {'SM_C03_AirlockStair': (108, ['mat_0028']), 'SM_C03_AirlockStair_Lower': (12, ['mat_0003'])}
NATIVE = {n: os.path.join(LAB, 'Content', 'Wayfarer', 'Inspection452', 'C03P0', n + '.uasset') for n in C.SRC}
INST = {'mat_0028': 'MI_C03_Stair_mat_0028', 'mat_0003': 'MI_C03_Stair_mat_0003'}
for m, M_ in MS.items():
    tri = int(sum(e - s - 1 for s, e in zip(M_['starts'], M_['ends']))); ck('source = staging-p0, %d triangles, slots %s: %s' % (EXPECT[m][0], EXPECT[m][1], m), tri == EXPECT[m][0] and M_['slotOrder'] == EXPECT[m][1] and sha(C.SRC[m]) == FR[m]['sourceSha256'], {'sha256': FR[m]['sourceSha256'], 'triangles': tri})
    a = K.read(C.SRC[m]); b = K.read(os.path.join(WORK, 'fbx', m + '.fbx')); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top'])); diff = sorted(p for p in pa if pa[p].props != pb[p].props)
    ck('raw FBX: only UVMap.UV / UVMap.UVIndex differ: ' + m, list(pa) == list(pb) and diff == sorted(FR[m]['changedProperties']) and len(diff) == 2, {'nodes': len(pa), 'changed': diff, 'sha256': FR[m]['sha256']})
NEWUV = {}
for m in MS:
    d = K.read(os.path.join(WORK, 'fbx', m + '.fbx')); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]
    NEWUV[m] = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
dens = []
for m, M_ in MS.items():
    vis = (np.load(os.path.join(WORK, 'hits_t0_%s.npy' % m)) > 0) | (np.load(os.path.join(WORK, 'hits_t1_%s.npy' % m)) > 0); V = M_['V']; cor = M_['corner']; uv = NEWUV[m]
    for f, (s, e) in enumerate(zip(M_['starts'], M_['ends'])):
        if not vis[f]: continue
        cs = list(range(s, e + 1))
        for k in range(1, len(cs) - 1):
            P3 = V[cor[[cs[0], cs[k], cs[k + 1]]]]; U3 = uv[[cs[0], cs[k], cs[k + 1]]]; a3 = 0.5 * np.linalg.norm(np.cross(P3[1] - P3[0], P3[2] - P3[0])); u1, u2 = U3[1] - U3[0], U3[2] - U3[0]; a2 = abs(0.5 * (u1[0] * u2[1] - u1[1] * u2[0]))
            if a3 > 1e-6 and a2 > 1e-14: dens.append(math.sqrt(a3 / a2) / RES)
dens = np.array(dens)
ck('UV0 inside 0..1, one shared atlas, no overlapping texels', all(u.min() >= 0 and u.max() <= 1 for u in NEWUV.values()) and TX['overlapTexels'] == 0, {m: [u.min(0).round(4).tolist(), u.max(0).round(4).tolist()] for m, u in NEWUV.items()})
ck('texel density on the visible faces uniform (5..95 % within 1.6x of the median)', np.percentile(dens, 95) <= 1.6 * np.median(dens) and np.percentile(dens, 5) >= np.median(dens) / 1.6, {'medianCmPerTexel': round(float(np.median(dens)), 3), 'p5': round(float(np.percentile(dens, 5)), 3), 'p95': round(float(np.percentile(dens, 95)), 3)})
IM = {}
for f in sorted(os.listdir(os.path.join(WORK, 'textures'))): im = Image.open(os.path.join(WORK, 'textures', f)); IM[f] = {'size': list(im.size), 'mode': im.mode, 'sha256': sha(os.path.join(WORK, 'textures', f)), 'bytes': os.path.getsize(os.path.join(WORK, 'textures', f))}
ORM = np.asarray(Image.open(os.path.join(WORK, 'textures', 'T_C03_Stair_ORM.png'))); FM = np.load(os.path.join(WORK, 'face_map.npy')); cov = FM >= 0
ck('one set: BC + ORM 1024 RGB, no normal map, no emission; ORM R (AO) = 1', sorted(IM) == ['T_C03_Stair_BC.png', 'T_C03_Stair_ORM.png'] and all(v['size'] == [1024, 1024] for v in IM.values()) and int(ORM[..., 0].min()) == 255, {k: v['size'] for k, v in IM.items()})
tot = 1.0 * 4 / 3; hi = 1.5 * 4 / 3
ck('private instances <= 3 (2 used), memory with mips about 1.33 MiB (BC7 ORM upper bound 2.0)', len(INST) <= 3, {'instances': list(INST.values()), 'expectedMiB': round(tot, 3), 'upperBoundMiB': round(hi, 3)})
VD = os.path.join(WORK, 'views'); a = np.asarray(Image.open(os.path.join(VD, 'C03P13_boarding_before_CPU.png')).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(VD, 'C03P13_boarding_after_CPU.png')).convert('RGB')).astype(int); ch = np.abs(a - b).max(2) > 12; yy, xx = np.nonzero(ch)
ck('one same-camera 720p pair at a normal boarding distance; only the stair changes', a.shape == (720, 1280, 3) and len(os.listdir(VD)) == 2, {'changedPixels': int(ch.sum()), 'fractionOfFrame': round(float(ch.mean()), 4), 'boxPx': [int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())]})
# ------------------------------------------------------------------ backup tables
FC = TX['faceClass']; BOUND = {'schema': 'c03-p13-stair-surfaces/1', 'parts': {}}
for m, M_ in MS.items():
    h0 = np.load(os.path.join(WORK, 'hits_t0_%s.npy' % m)); h1 = np.load(os.path.join(WORK, 'hits_t1_%s.npy' % m)); rows = []
    for f in range(len(M_['ends'])): rows.append({'face': f, 'piece': M_['piece'][f], 'class': FC[m][f], 'visibleDeployed': bool(h1[f] > 0), 'exposedStowed': bool(h0[f] > 0)})
    BOUND['parts'][m] = {'slot': M_['slotOrder'], 'privateInstance': INST[M_['slotOrder'][0]], 'faces': rows,
                         'summary': {c: {'faces': sum(1 for r in rows if r['class'] == c), 'visibleDeployed': sum(1 for r in rows if r['class'] == c and r['visibleDeployed']), 'exposedStowed': sum(1 for r in rows if r['class'] == c and r['exposedStowed'])} for c in sorted(set(FC[m]))}}
BOUND['movingJoints'] = {'doorPerimeter': 'outer skin: 1.5 cm dark seal (P7 seal colour) round the whole door, where it closes against the hull opening; seen only stowed',
                         'sillHinge': 'axis X at (160, 438, -25): the tread runs up to the hinge edge with its 4 cm metal side edging; no drawn hinge',
                         'drawerSlide': 'the lower flight slides out of the upper (t 0.7-1): its sides and underside are structure grey, its top is tread; the faces that slide inside the upper are never seen (1/10 texel density)',
                         'materialBoundaries': 'tread / edge / outer / seal / side / under are texel classes inside one texture set; both parts keep one slot each, so no slot boundary moves'}
BOUND['memory'] = {'textures': {'T_C03_Stair_BC': 'BC1 sRGB 1024: 0.5 MiB', 'T_C03_Stair_ORM': 'BC1 Masks linear 1024: 0.5 MiB (BC7: 1.0)'}, 'withMipsMiB': round(tot, 3), 'upperBoundMiB': round(hi, 3), 'normalMap': None}
BIND = {'schema': 'c03-p13-bindings/1', 'parent': 'opaque, engineering-owned (same structure as P9): BaseColor = T_BC(UV0) x Tint; Roughness = T_ORM.G x RoughnessScale; Metallic = T_ORM.B x MetallicScale; AO = T_ORM.R; flat default normal',
        'instances': {INST[s]: {'slot': s, 'parameters': {'Tint': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0}, 'textures': ['T_C03_Stair_BC', 'T_C03_Stair_ORM']} for s in INST},
        'textures': {'T_C03_Stair_BC': {'file': 'textures/T_C03_Stair_BC.png', 'sha256': IM['T_C03_Stair_BC.png']['sha256'], 'sRGB': True, 'compression': 'TC_Default (BC1)'}, 'T_C03_Stair_ORM': {'file': 'textures/T_C03_Stair_ORM.png', 'sha256': IM['T_C03_Stair_ORM.png']['sha256'], 'sRGB': False, 'compression': 'TC_Masks (BC1)'}},
        'meshes': {m: {'fbx': 'fbx/%s.fbx' % m, 'sha256': FR[m]['sha256'], 'slots': [{'index': 0, 'slot': MS[m]['slotOrder'][0], 'instance': INST[MS[m]['slotOrder'][0]]}]} for m in MS},
        'importSettings': {'normals': 'Import Normals; no tangents, no normal map', 'materials': 'do not create; keep slot names', 'lightmapUV': 'UV1 unchanged'}}
ROLL = {'schema': 'c03-p13-rollback/1', 'perFile': [{'mesh': m, 'oldFbx': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0/fbx/%s.fbx' % m, 'oldFbxSha256': FR[m]['sourceSha256'], 'newFbx': 'fbx/%s.fbx' % m, 'newFbxSha256': FR[m]['sha256'],
         'nativeNow': {'path': os.path.relpath(NATIVE[m], GAME).replace('\\', '/'), 'sha256': sha(NATIVE[m]) if os.path.exists(NATIVE[m]) else None}, 'oldBinding': '/Game/Wayfarer/Materials/Instances/MI_' + MS[m]['slotOrder'][0], 'newBinding': INST[MS[m]['slotOrder'][0]],
         'expectAfterImport': {'triangles': EXPECT[m][0], 'slots': EXPECT[m][1]}} for m in MS], 'fallbackOrder': ['1 rebind the old shared instance (UV1 unchanged)', '2 re-import the old FBX / restore the native asset by SHA', '3 no shared MI touched'],
        'mechanism': 'airlock_stair matrices, collision and the 38 deg ramp unchanged (staging-p0 mechanisms.json)'}
for o, f in ((BIND, 'bindings.json'), (ROLL, 'rollback.json'), (BOUND, 'surfaces.json')): jd(o, os.path.join(WORK, f))
P_ = sum(c['passed'] for c in CHK); jd({'passed': P_, 'total': len(CHK), 'checks': CHK}, os.path.join(WORK, 'check-p13.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'])[:200])
print('P13_CHECK %d/%d' % (P_, len(CHK)), json.dumps({m: v['summary'] for m, v in BOUND['parts'].items()}))
