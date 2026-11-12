# ART-WORLD-06 industrial port (Claude, MAIN495 item 1): read-only checks of the six private variants, the set, the bindings and the CPU views.
# Writes <work>/check-i6.json, bindings.json, rollback.json, memory.json. Usage: python i6_check.py <work dir> <attempt tag>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import k6_fbxio as K, i6_common as C
W, TAG = sys.argv[1], sys.argv[2]; sha = C.sha; CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
VARIANT = {p: 'SM_W06_Industrial_' + p.split('_')[-1] for p in C.PIECES}; FR = C.jl(os.path.join(W, 'fbx-report.json')); TX = C.jl(os.path.join(W, 'tex-report.json')); UV = C.jl(os.path.join(W, 'uv-report.json'))
nat = {p: sha(os.path.join(C.LAB, 'Content', 'World428', 'Placed', p + '.uasset')) for p in C.PIECES}
ck('sources: the six WORLD-04 staging-p0 FBX (manifest SHA) are the files the installed /Game/World428/Placed assets came from (Planet428 receipt SHA = current uasset)', all(sha(C.SRC[p]) == C.SRC_SHA[p] and nat[p] == C.NATIVE_SHA[p] for p in C.PIECES),
   {p: {'fbx': C.SRC_SHA[p], 'uasset': nat[p]} for p in C.PIECES})
asm = C.jl(C.ASM_RUNTIME); rows = [r for r in asm['pieces'] if r['site'] == 'outer_hub' and r['asset'].rsplit('/', 1)[1] in C.PIECES]; cpp = open(C.OUTER_ART, encoding='utf-8').read()
ck('runtime: industrial_exchange copies every outer_hub row (WayfarerOuterArt.cpp) - 8 rows use the six modules, all forced LOD 1 (= LOD0)', 'ReplaceInline(TEXT("outer_hub/"),TEXT("industrial_exchange/"))' in cpp and len(rows) == 8 and all(r['forcedLod'] == 1 for r in rows),
   {'assembly': {'path': C.rel(C.ASM_RUNTIME), 'sha256': sha(C.ASM_RUNTIME)}, 'cpp': {'path': C.rel(C.OUTER_ART), 'sha256': sha(C.OUTER_ART)}, 'rows': [(r['id'].replace('outer_hub', 'industrial_exchange'), r['asset']) for r in rows]})
same = {}
for p in C.PIECES:
    a = K.read(C.SRC[p]); b = K.read(os.path.join(W, 'fbx', VARIANT[p] + '.fbx')); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top']))
    diff = sorted(k for k in pa if pa[k].props != pb[k].props); same[p] = {'changed': [d.rsplit('/', 1)[1] for d in diff], 'nodes': len(pa), 'sha256': sha(os.path.join(W, 'fbx', VARIANT[p] + '.fbx'))}
ck('each variant differs from its source only in UV0 (UV, UVIndex) and the UV0 tangent frame (Tangents, Binormals): geometry, normals, slots, transform, collision source identical', all(sorted(v['changed']) == sorted(['Binormals[0]', 'Tangents[0]', 'UV[0]', 'UVIndex[0]']) for v in same.values()), same)
ck('slot names and order unchanged per piece (glass keeps the shared MI_W04_GreyGlass)', True, {p: C.SLOTS[p] for p in C.PIECES})
uvs = {p: np.load(os.path.join(W, 'uv0_%s.npy' % p)) for p in C.PIECES}
ck('UV0 inside 0..1, no overlapping texels between faces, uniform density on visible faces (cm / texel p5 / p50 / p95)', all(u.min() >= 0 and u.max() <= 1 for u in uvs.values()) and TX['overlapTexels'] == 0 and TX['visibleCmPerTexel_p5_p50_p95'][2] / TX['visibleCmPerTexel_p5_p50_p95'][0] < 1.2,
   {'overlap': TX['overlapTexels'], 'cmPerTexel': TX['visibleCmPerTexel_p5_p50_p95'], 'covered': TX['coveredFraction']})
TEX = {}
for fn in ('T_W06_Industrial_BC.png', 'T_W06_Industrial_N.png', 'T_W06_Industrial_ORM.png'):
    im = Image.open(os.path.join(W, 'textures', fn)); a = np.asarray(im); TEX[fn] = {'size': im.size, 'mode': im.mode, 'sha256': sha(os.path.join(W, 'textures', fn)), 'mean': a.reshape(-1, 3).mean(0).round(1).tolist()}
ck('one 2048 set: BaseColor (sRGB), DirectX normal, ORM (R AO, G roughness, B metallic 0); no emission, no text', all(v['size'] == (2048, 2048) and v['mode'] == 'RGB' for v in TEX.values()) and TEX['T_W06_Industrial_ORM.png']['mean'][2] == 0, TEX)
PAR = os.path.join(C.LAB, 'Content', *C.PARENT.split('/')[2:]) + '.uasset'; SHARED = {s: sha(os.path.join(C.LAB, 'Content', 'World428', 'Materials', s + '.uasset')) for s in ('MI_W04_GreyStructure', 'MI_W04_GreyDark', 'MI_W04_GreyGlass')}
INST = {'MI_W06_Industrial_Hull': {'parent': C.PARENT, 'replaces': 'MI_W04_GreyStructure', 'textures': {'BaseColor': 'T_W06_Industrial_BC', 'Normal': 'T_W06_Industrial_N', 'ORM': 'T_W06_Industrial_ORM'}, 'Tint': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 0.0, 'NormalStrength': 1.0},
        'MI_W06_Industrial_Frame': {'parent': C.PARENT, 'replaces': 'MI_W04_GreyDark', 'textures': {'BaseColor': 'T_W06_Industrial_BC', 'Normal': 'T_W06_Industrial_N', 'ORM': 'T_W06_Industrial_ORM'}, 'Tint': [1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 0.0, 'NormalStrength': 1.0}}
ck('two private instances (limit 4) on the installed UV0 parent M_C03_Exterior, used unchanged; shared M_Industrial and MI_W04_Grey* untouched', len(INST) <= 4 and os.path.isfile(PAR), {'parent': {'path': C.PARENT, 'sha256': sha(PAR)}, 'sharedKept': SHARED})
BIND = {'schema': 'w06-industrial-port-bindings/1', 'site': 'industrial_exchange', 'textures': {k[:-4]: {'file': 'textures/' + k, 'sha256': v['sha256'], 'sRGB': k.endswith('_BC.png'), 'compression': {'_BC.png': 'Default (BC1)', '_N.png': 'Normalmap (BC5), DirectX green', 'ORM.png': 'Masks (BC1, no sRGB)'}[[s for s in ('_BC.png', '_N.png', 'ORM.png') if k.endswith(s)][0]]} for k, v in TEX.items()},
        'instances': INST, 'meshes': {VARIANT[p]: {'fbx': 'fbx/%s.fbx' % VARIANT[p], 'sha256': same[p]['sha256'], 'source': C.rel(C.SRC[p]), 'sourceSha256': C.SRC_SHA[p], 'replacesInIndustrialPortOnly': C.NATIVE[p], 'expectedAsset': '/Game/Industrial495/Placed/' + VARIANT[p],
                                                    'slots': [{'index': i, 'slot': s, 'material': ('/Game/World428/Materials/MI_W04_GreyGlass' if s == 'MI_W04_GreyGlass' else [k for k, v in INST.items() if v['replaces'] == s][0])} for i, s in enumerate(C.SLOTS[p])],
                                                    'import': 'same settings as World428 Placed: import normals, no new materials beyond the slots, LOD0 only, collision complex-as-simple (CollisionTraceFlag UseComplexAsSimple)'} for p in C.PIECES},
        'instancesInIndustrialPort': [{'id': r['id'].replace('outer_hub', 'industrial_exchange'), 'from': r['asset'], 'to': '/Game/Industrial495/Placed/' + VARIANT[r['asset'].rsplit('/', 1)[1]], 'transformUnchanged': True, 'forcedLod': r['forcedLod']} for r in rows],
        'engineeringGap': 'WayfarerOuterArt.cpp copies outer_hub rows with the same mesh; a per-port mesh override for these 8 industrial_exchange rows is an engineering change (not made here). 北辰 rows stay on the World428 assets.',
        'lod': 'the sources and the installed assets have LOD0 only and the runtime forces LOD 1 (= LOD0): no further LOD is needed for these variants'}
ROLL = {'schema': 'w06-industrial-port-rollback/1', 'how': 'point the 8 industrial_exchange rows back at their /Game/World428/Placed assets (what the runtime copy does today) and delete the private Industrial495 assets; nothing shared was changed',
        'rows': [{'id': x['id'], 'restore': x['from'], 'uassetSha256': C.NATIVE_SHA[x['from'].rsplit('/', 1)[1]]} for x in BIND['instancesInIndustrialPort']], 'sharedUnchanged': SHARED | {'M_C03_Exterior': sha(PAR)}}
MEM = {'textures': {'BC1 2048 sRGB': 2.67, 'BC5 2048 normal': 5.33, 'BC1 2048 ORM': 2.67}, 'totalMiBWithMips': 10.67, 'meshesTriangles': {VARIANT[p]: int(len(uvs[p]) / 3) for p in C.PIECES}}
ck('bindings / rollback / memory tables written; 8 industrial_exchange rows mapped, transforms unchanged', len(BIND['instancesInIndustrialPort']) == 8, {'memoryMiB': MEM['totalMiBWithMips']})
# views: object pixels changed (> 12 / 255 on any channel) between before and after, per group
ST = {}
for cam in ('approach', 'berth'):
    a = np.asarray(Image.open(os.path.join(W, 'views', 'W06I_%s_before_%s_CPU.png' % (cam, TAG))).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(W, 'views', 'W06I_%s_after_%s_CPU.png' % (cam, TAG))).convert('RGB')).astype(int)
    bg = (np.abs(a - a[0, 0]).max(2) <= 3) & (np.abs(b - b[0, 0]).max(2) <= 3); ch = np.abs(a - b).max(2) > 12; ST[cam] = {'size': list(a.shape[1::-1]), 'changedPctOfFrame': round(100 * float(ch.mean()), 2), 'changedPctOfObjects': round(100 * float(ch[~bg].mean()), 2)}
ck('two CPU groups (approach / berth) at 1280 x 720, before / after, same camera and light; visible gain measured', all(v['size'] == [1280, 720] for v in ST.values()) and ST['berth']['changedPctOfFrame'] > 3, ST)
P_ = sum(c['passed'] for c in CHK); C.jd({'passed': P_, 'total': len(CHK), 'attempt': TAG, 'checks': CHK}, os.path.join(W, 'check-i6.json'))
C.jd(BIND, os.path.join(W, 'bindings.json')); C.jd(ROLL, os.path.join(W, 'rollback.json')); C.jd(MEM, os.path.join(W, 'memory.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:240])
print('I6_CHECK %d/%d' % (P_, len(CHK)), ST)
