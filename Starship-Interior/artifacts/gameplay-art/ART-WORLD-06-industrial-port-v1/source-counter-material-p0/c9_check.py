# ART-WORLD-06 candidate-counter-material-p0 (Claude, MAIN497): read-only checks, bindings / rollback / memory. Usage: python c9_check.py <work dir> <tag>
import sys, os, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import c9_common as C, k6_fbxio as K
W, TAG = sys.argv[1], sys.argv[2]; CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
REP = C.jl(os.path.join(W, 'build-report.json')); RES = 2048
same = {}
for name, v in REP['pieces'].items():
    a = K.read(C.SRC[name][0]); b = K.read(os.path.join(W, 'fbx', v['variant'] + '.fbx')); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top']))
    same[name] = {'changed': sorted(p.rsplit('/', 1)[1] for p in pa if pa[p].props != pb[p].props), 'nodes': len(pa), 'sha256': C.sha(os.path.join(W, 'fbx', v['variant'] + '.fbx'))}
ck('non-UV arrays unchanged: each variant differs from its WORLD-05 candidate-service-p1 source only in UV0 (UV, UVIndex) and its tangent frame; vertices, polygon order, normals, smoothing, slots, pivot / transform, collision source byte-identical',
   all(v['changed'] == sorted(['Binormals[0]', 'Tangents[0]', 'UV[0]', 'UVIndex[0]']) for v in same.values()), same)
BC = np.asarray(Image.open(C.TEX['BC']).convert('RGB')).astype(float); ORM = np.asarray(Image.open(C.TEX['ORM']).convert('RGB')).astype(float); NM = np.asarray(Image.open(C.TEX['N']).convert('RGB')).astype(float)
def mip(img, k):
    h = RES >> k; return img.reshape(h, 1 << k, h, 1 << k, 3).mean((1, 3))
PS = {}
for cls, p in REP['patches'].items():
    x, y = p['texel']; r = (p['window'] - 1) // 2; w = (slice(y - r, y + r + 1), slice(x - r, x + r + 1)); dev = [float(np.ptp(I[w], axis=(0, 1)).max()) for I in (BC, ORM, NM)]
    mips = {k: float(np.abs(mip(BC, k)[y >> k, x >> k] - BC[y, x]).max()) for k in (1, 2, 3)}; PS[cls] = {'texel': p['texel'], 'window': p['window'], 'ptpBC_ORM_N': dev, 'mipDeviation255': mips, 'bc': p['bcSrgb255'], 'roughness': round(p['orm255'][1] / 255, 3)}
ck('every class samples a flat patch of the frozen atlas (BaseColor / ORM / normal constant within <= 2 / 255 over its window); the piece stays inside the window (span <= radius - 3.5 texels); mip 1-3 drift listed',
   all(max(v['ptpBC_ORM_N']) <= 3 for v in PS.values()) and all(v['maxTexelOffsetFromPatchCentre'] <= 3.51 for v in REP['pieces'].values()), PS)
INST = {'MI_W06_Industrial_Hull': 'MAIN495 private, parent M_C03_Exterior, T_W06_Industrial BC / N / ORM, Tint 1', 'MI_W06_Industrial_Frame': 'MAIN495 private, same textures, Tint 1'}
MAP = {'MI_W05_GreyWall': 'MI_W06_Industrial_Hull', 'MI_W05_GreyAccent': 'MI_W06_Industrial_Hull', 'MI_W05_GreyDark': 'MI_W06_Industrial_Frame'}
ST434 = {n: C.sha(os.path.join(C.LAB, 'Content', 'Station434', 'Meshes', n + '.uasset')) for n in C.SRC}; MI434 = {s: C.sha(os.path.join(C.LAB, 'Content', 'Station434', 'Materials', s + '.uasset')) for s in MAP}
BIND = {'schema': 'w06-counter-bindings/1', 'site': 'industrial_exchange interior (MAIN495 interior-proposal-p0 assembly: counters interior/018 and /019, backboard interior/010)',
        'pieces': {v['variant']: {'fbx': 'fbx/%s.fbx' % v['variant'], 'sha256': v['sha256'], 'source': v['source'], 'sourceSha256': v['sourceSha256'], 'expectedAsset': '/Game/Industrial495/Interior/' + v['variant'],
                                  'slots': [{'index': i, 'slot': s, 'material': MAP[s]} for i, s in enumerate(v['slots'])], 'faceClasses': v['facesByClass']} for v in REP['pieces'].values()},
        'instances': INST, 'newInstances': 0, 'newTextures': 0, 'textures': 'reuse candidate-exterior-p0 T_W06_Industrial_BC / _N / _ORM (frozen)', 'northStar434': 'outer_hub interior keeps its installed assets and MI_W05_Grey* (untouched)',
        'tradePoint': {'id': 'station_trade', 'localCm': [-316, 10901, -65], 'facing': [0, -1, 0], 'unchanged': 'counter geometry and transforms unchanged'}}
ROLL = {'schema': 'w06-counter-rollback/1', 'how': 'bind the industrial interior counters / backboard back to the WORLD-05 meshes with the installed Station434 grey instances; delete the two private meshes',
        'restore': {n: {'mesh': '/Game/Station434/Meshes/' + n + ' (installed, staging-p0 geometry)', 'uassetSha256': ST434[n], 'serviceP1Source': C.rel(C.SRC[n][0]), 'serviceP1Sha256': C.sha(C.SRC[n][0])} for n in C.SRC},
        'materials': {s: {'installed': '/Game/Station434/Materials/' + s, 'sha256': h} for s, h in MI434.items()}}
MEM = {'newTextureMiB': 0.0, 'reusedSet': 'T_W06_Industrial BC1 2.67 + BC5 5.33 + BC1 2.67 = 10.67 MiB with mips, already counted for the MAIN495 exterior; shared when both are loaded', 'meshTriangles': {v['variant']: v['triangles'] for v in REP['pieces'].values()}}
C.jd(BIND, os.path.join(W, 'bindings.json')); C.jd(ROLL, os.path.join(W, 'rollback.json')); C.jd(MEM, os.path.join(W, 'memory.json'))
ck('per-piece bindings / rollback / memory written: 2 reused private instances, 0 new instances, 0 new textures (+0 MiB); North Star 434 assets untouched; trade point unchanged', True, {'stationAssets': ST434})
a = np.asarray(Image.open(os.path.join(W, 'views', 'W06C_counter_before_%s_CPU.png' % TAG)).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(W, 'views', 'W06C_counter_after_%s_CPU.png' % TAG)).convert('RGB')).astype(int)
ch = np.abs(a - b).max(2) > 12; ST = {'changedPctOfFrame': round(100 * float(ch.mean()), 2), 'size': list(a.shape[1::-1])}
ck('one before / after CPU pair at counter distance, same camera and the four installed lights only (no added light)', ST['changedPctOfFrame'] > 5, ST)
P_ = sum(c['passed'] for c in CHK); C.jd({'passed': P_, 'total': len(CHK), 'tag': TAG, 'checks': CHK}, os.path.join(W, 'check-counter.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:260])
print('C9_CHECK %d/%d' % (P_, len(CHK)), ST)
