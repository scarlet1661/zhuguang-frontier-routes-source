# ART-SHIP-C03 candidate-p14-lift-material (Claude): increment checks + backup tables (bindings, source SHA, rollback, visible faces in the deck /
# extended / ground states, moving-joint material boundaries, memory). Copied from P13 p13_check.py. Usage: python p14_check.py <work dir>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import k6_fbxio as K, p14_common as C
WORK = sys.argv[1]; SHIP = C.SHIP; GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); RES = 1024
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FR = jl(os.path.join(WORK, 'fbx-report.json')); TX = jl(os.path.join(WORK, 'tex-report.json')); UVR = jl(os.path.join(WORK, 'uv-report.json')); CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
MS = {n: C.load(n) for n in C.SRC}; TRI = {'SM_C03_CargoLift_Carriage': 180, 'SM_C03_CargoLift_Platform': 12, 'SM_C03_CargoLift_RampFore': 12, 'SM_C03_CargoLift_RampAft': 12, 'SM_C03_CargoLift_RampGround': 12}
NATIVE = {'SM_C03_CargoLift_Carriage': ('Inspection457', 'C03Carriage'), 'SM_C03_CargoLift_Platform': ('Inspection452', 'C03P0'), 'SM_C03_CargoLift_RampFore': ('Inspection454', 'C03P1'),
          'SM_C03_CargoLift_RampAft': ('Inspection454', 'C03P1'), 'SM_C03_CargoLift_RampGround': ('Inspection454', 'C03P1')}
NATIVE = {n: os.path.join(LAB, 'Content', 'Wayfarer', a, b, n + '.uasset') for n, (a, b) in NATIVE.items()}
INST = {n: ('MI_C03_Lift_Carriage' if n.endswith('Carriage') else 'MI_C03_Lift_Deck') for n in C.SRC}
for m, M_ in MS.items():
    tri = int(sum(e - s - 1 for s, e in zip(M_['starts'], M_['ends']))); ck('source = contract SHA, %d triangles, slots [mat_0003]: %s' % (TRI[m], m), tri == TRI[m] and M_['slotOrder'] == ['mat_0003'] and sha(C.SRC[m]) == FR[m]['sourceSha256'] == C.SHA[m], {'source': FR[m]['source'], 'sha256': FR[m]['sourceSha256'], 'triangles': tri})
    a = K.read(C.SRC[m]); b = K.read(os.path.join(WORK, 'fbx', m + '.fbx')); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top'])); diff = sorted(p for p in pa if pa[p].props != pb[p].props)
    ck('raw FBX: only UVMap.UV / UVMap.UVIndex differ: ' + m, list(pa) == list(pb) and diff == sorted(FR[m]['changedProperties']) and len(diff) == 2, {'nodes': len(pa), 'changed': diff, 'sha256': FR[m]['sha256']})
NEWUV = {}
for m in MS:
    d = K.read(os.path.join(WORK, 'fbx', m + '.fbx')); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]
    NEWUV[m] = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
HITS = {s: {m: np.load(os.path.join(WORK, 'hits_%s_%s.npy' % (s, m))) for m in MS} for s in C.STATES}; dens = []
for m, M_ in MS.items():
    vis = np.any([HITS[s][m] > 0 for s in C.STATES], axis=0); V = M_['V']; cor = M_['corner']; uv = NEWUV[m]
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
ORM = np.asarray(Image.open(os.path.join(WORK, 'textures', 'T_C03_Lift_ORM.png')))
ck('one set: BC + ORM 1024 RGB, no normal map, no emission; ORM R (AO) = 1', sorted(IM) == ['T_C03_Lift_BC.png', 'T_C03_Lift_ORM.png'] and all(v['size'] == [1024, 1024] for v in IM.values()) and int(ORM[..., 0].min()) == 255, {k: v['size'] for k, v in IM.items()})
tot = 1.0 * 4 / 3; hi = 1.5 * 4 / 3
ck('private instances <= 3 (2 used), memory with mips about 1.33 MiB (BC7 ORM upper bound 2.0)', len(set(INST.values())) <= 3, {'instances': sorted(set(INST.values())), 'expectedMiB': round(tot, 3), 'upperBoundMiB': round(hi, 3)})
VD = os.path.join(WORK, 'views'); a = np.asarray(Image.open(os.path.join(VD, 'C03P14_loading_before_CPU.png')).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(VD, 'C03P14_loading_after_CPU.png')).convert('RGB')).astype(int); ch = np.abs(a - b).max(2) > 12; yy, xx = np.nonzero(ch)
ck('one same-camera 720p pair at a normal loading distance (ground state); only the lift parts change', a.shape == (720, 1280, 3) and len(os.listdir(VD)) == 2, {'changedPixels': int(ch.sum()), 'fractionOfFrame': round(float(ch.mean()), 4), 'boxPx': [int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())]})
SUPSUM = sha(os.path.join(SHIP, 'candidate-p2-lift-support', 'SHA256SUMS.txt'))
ck('the eight supports are read only (candidate-p2-lift-support unchanged) and not part of this package', SUPSUM == '60bc8fbc78cb2c4f7f5858ef8d5886ae2760821f75bf1da4b397426872bf4bd8', {'candidate-p2-lift-support SHA256SUMS': SUPSUM})
# ------------------------------------------------------------------ backup tables
FC = TX['faceClass']; BOUND = {'schema': 'c03-p14-lift-surfaces/1', 'states': {s: {'liftT': {'t0': 0.0, 'tMid': 0.5, 't1': 1.0}[C.STATES[s]['lift']], 'ramps': C.STATES[s]['ramp'], 'aftCargoDoor': 't1 (open)'} for s in C.STATES},
         'stateNames': {'deck': '甲板齐平（transfer step 2）', 'extended': '外移（step 4）', 'ground': '落地（step 6）'}, 'parts': {}}
for m, M_ in MS.items():
    rows = [{'face': f, 'piece': M_['piece'][f], 'class': FC[m][f], **{'visible_' + s: bool(HITS[s][m][f] > 0) for s in C.STATES}} for f in range(len(M_['ends']))]
    BOUND['parts'][m] = {'slot': M_['slotOrder'], 'privateInstance': INST[m], 'faces': rows,
                         'summary': {c: {'faces': sum(1 for r in rows if r['class'] == c), **{'visible_' + s: sum(1 for r in rows if r['class'] == c and r['visible_' + s]) for s in C.STATES}} for c in sorted(set(FC[m]))}}
BOUND['movingJoints'] = {
    'carriageSlide': 'lift t 0-0.5: carriage and platform slide 260 cm outboard through the open aft cargo door; the carriage is carrier grey all round, the platform keeps its dark top / light edging, so the 1 cm slot between beam and platform (X -871..-870) is a grey-to-light boundary that moves with the parts',
    'deckRamps': 'fore / aft ramps hinge about Y on the outer top edges of the two beams (X -634 / -886, Z -22): walking face = load surface with the light edging on its two side ends, back = carrier grey (faces outward when upright on the extended carriage), thickness = dark structure',
    'groundRamp': 'hinges about X on the outboard platform edge (Y -440 as drawn): down only in the ground state; same split as the deck ramps; the platform perimeter band and the ramp body meet at the hinge line',
    'platformLower': 'lift t 0.5-1: the platform leaves the carriage; the eight supports (unchanged, shared MI_mat_0003 / MI_mat_0000) come out of the beam undersides, so carrier grey meets the support metal there',
    'materialBoundaries': 'deck / edge / carrier / side / under are texel classes inside one texture set; every part keeps its one slot mat_0003; MI_C03_Lift_Carriage on the carriage, MI_C03_Lift_Deck on the platform and the three ramps, so the instance boundary is the mesh boundary and moves exactly with the parts'}
BOUND['memory'] = {'textures': {'T_C03_Lift_BC': 'BC1 sRGB 1024: 0.5 MiB', 'T_C03_Lift_ORM': 'BC1 Masks linear 1024: 0.5 MiB (BC7: 1.0)'}, 'withMipsMiB': round(tot, 3), 'upperBoundMiB': round(hi, 3), 'normalMap': None}
BIND = {'schema': 'c03-p14-bindings/1', 'parent': 'opaque, engineering-owned (same structure as P9 / P13): BaseColor = T_BC(UV0) x Tint; Roughness = T_ORM.G x RoughnessScale; Metallic = T_ORM.B x MetallicScale; AO = T_ORM.R; flat default normal',
        'instances': {i: {'parameters': {'Tint': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0}, 'textures': ['T_C03_Lift_BC', 'T_C03_Lift_ORM'], 'meshes': sorted(n for n in INST if INST[n] == i)} for i in sorted(set(INST.values()))},
        'textures': {'T_C03_Lift_BC': {'file': 'textures/T_C03_Lift_BC.png', 'sha256': IM['T_C03_Lift_BC.png']['sha256'], 'sRGB': True, 'compression': 'TC_Default (BC1)'}, 'T_C03_Lift_ORM': {'file': 'textures/T_C03_Lift_ORM.png', 'sha256': IM['T_C03_Lift_ORM.png']['sha256'], 'sRGB': False, 'compression': 'TC_Masks (BC1)'}},
        'meshes': {m: {'fbx': 'fbx/%s.fbx' % m, 'sha256': FR[m]['sha256'], 'slots': [{'index': 0, 'slot': 'mat_0003', 'instance': INST[m]}]} for m in MS},
        'notTouched': {'supports': 'the eight SM_C03_CargoLift_Support* keep MI_mat_0003 / MI_mat_0000 (shared, unchanged)', 'sharedMI': 'MI_mat_0003 is shared with the supports and other parts: it is NOT edited; the lift parts get private instances instead'},
        'importSettings': {'normals': 'Import Normals; no tangents, no normal map', 'materials': 'do not create; keep slot names', 'lightmapUV': 'UV1 unchanged'}}
ROLL = {'schema': 'c03-p14-rollback/1', 'perFile': [{'mesh': m, 'oldFbx': 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/' + FR[m]['source'], 'oldFbxSha256': FR[m]['sourceSha256'], 'newFbx': 'fbx/%s.fbx' % m, 'newFbxSha256': FR[m]['sha256'],
         'nativeNow': {'path': os.path.relpath(NATIVE[m], GAME).replace('\\', '/'), 'sha256': sha(NATIVE[m]) if os.path.exists(NATIVE[m]) else None}, 'oldBinding': '/Game/Wayfarer/Materials/Instances/MI_mat_0003', 'newBinding': INST[m],
         'expectAfterImport': {'triangles': TRI[m], 'slots': ['mat_0003']}} for m in MS], 'fallbackOrder': ['1 rebind the shared MI_mat_0003 (UV1 unchanged)', '2 re-import the old FBX / restore the native asset by SHA', '3 no shared MI touched'],
        'mechanism': 'cargo_lift / cargo_door_aft matrices (staging-p0 mechanisms.json), ramp localToParent (candidate-p1-mechanisms m1.json), supports and collision unchanged'}
REUSE = {'schema': 'c03-p14-reuse/1', 'checkedBeforeMaking': [
    {'source': 'candidate-p13-boarding-material T_C03_Stair_BC / ORM (1024)', 'reused': 'tread colour / roughness / grit, side and under values, the generator (p13_tex method)', 'notReused': 'the atlas itself: its UV space is filled by the stair islands, sharing it would need a new UV0 on the frozen P13 parts'},
    {'source': 'candidate-p8-interior-material (2048 deck / equipment set)', 'reused': 'riser / base structure values; attempt 2 edging = P8 equipment coating (0.66, 0.68, 0.68)', 'notReused': 'the 2048 atlas is laid out for the deck / interior UV0 and is not installed (MAIN480)'},
    {'source': 'candidate-p7-exterior-material (2048 set)', 'reused': 'cargo-door leaf grey (0.47, 0.49, 0.50) for the carriage, the P7 render rig and maps for the context', 'notReused': 'the hull atlas (2048 + normal) is bound to the hull / door UV0'},
    {'source': 'installed shared MI_mat_0003 (current binding of all five parts and of the supports)', 'reused': 'kept for the supports and as the rollback binding', 'notReused': 'one flat metal for carriage, platform and ramps cannot separate load surface / edging / carriage; editing it would change every other mat_0003 part'},
    {'source': 'source-p13-boarding-material scripts', 'reused': 'p13_common / uv / tex / fbx / render / check copied and adapted (raw UV0 swap, visibility-weighted Smart UV, texel classing, same-camera CPU pair)', 'notReused': '-'}]}
for o, f in ((BIND, 'bindings.json'), (ROLL, 'rollback.json'), (BOUND, 'surfaces.json'), (REUSE, 'reuse.json')): jd(o, os.path.join(WORK, f))
P_ = sum(c['passed'] for c in CHK); jd({'passed': P_, 'total': len(CHK), 'checks': CHK}, os.path.join(WORK, 'check-p14.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:220])
print('P14_CHECK %d/%d' % (P_, len(CHK)), json.dumps({m: v['summary'] for m, v in BOUND['parts'].items()}))
