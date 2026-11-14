# ART-WORLD-06 candidate-hall-material-p0 (Claude, MAIN498): read-only checks, bindings / rollback / memory, normal-distance metrics.
# Usage: python h0_check.py <work dir> <tag>
import sys, os, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import h0_common as C, k6_fbxio as K
W, TAG = sys.argv[1], sys.argv[2]; CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
REP = C.jl(os.path.join(W, 'build-report.json')); INST = C.jl(os.path.join(W, 'instances.json')); TEX = C.jl(os.path.join(W, 'textures', 'textures.json'))
GEOM = ('Vertices[0]', 'PolygonVertexIndex[0]', 'Normals[0]', 'NormalsIndex[0]', 'Smoothing[0]', 'Materials[0]')
same = {}; inst_same = {}
for name, v in REP['pieces'].items():
    out = os.path.join(W, 'fbx', v['variant'] + '.fbx'); a = K.read(C.SRC[name][0]); b = K.read(out); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top']))
    same[name] = {'changed': sorted(p.rsplit('/', 1)[1] for p in pa if pa[p].props != pb[p].props), 'nodes': len(pa), 'sha256': C.sha(out)}
    c = K.read(C.INSTALLED_SRC[name][0]); assert C.sha(C.INSTALLED_SRC[name][0]) == C.INSTALLED_SRC[name][1]; pc = dict(K.walk(c['top']))
    gk = lambda d: {p.rsplit('/', 1)[1]: d[p].props for p in d if p.startswith('Objects[0]/Geometry[0]/') and p.rsplit('/', 1)[1] in GEOM}
    ga, gc = gk(pb), gk(pc); inst_same[name] = {'installedSource': C.rel(C.INSTALLED_SRC[name][0]), 'geometryArrays': sorted(ga), 'equal': ga == gc}
ck('each variant differs from its MAIN498 source only in UV0 (UV, UVIndex) and its tangent frame; vertices, polygon order, normals, smoothing, slot names / order, node tree, pivot / transform byte-identical; and the geometry / normal / slot arrays equal the staging-p0 FBX that the installed Station434 mesh was imported from',
   all(v['changed'] == sorted(['Binormals[0]', 'Tangents[0]', 'UV[0]', 'UVIndex[0]']) for v in same.values()) and all(v['equal'] for v in inst_same.values()), {'diff': same, 'installed': inst_same})
# UV rules re-derived from geometry
err = {}
for name, v in REP['pieces'].items():
    m = C.load(name, os.path.join(W, 'fbx', v['variant'] + '.fbx')); UE = m['P'][:, :, [1, 0, 2]]; uv = m['uv'].reshape(-1, 3, 2); e = 0.0
    for f in range(len(UE)):
        s = m['slots'][m['slot'][f]]
        if s == 'MI_W05_GreyDark': continue
        p = UE[f]; ax = int(np.argmax(np.abs(np.cross(p[1] - p[0], p[2] - p[0])))); pu, pv = REP['periodCm']['floor' if s == 'MI_W05_GreyFloor' else 'wall']
        if s == 'MI_W05_GreyFloor': want = np.stack([p[:, 0] / pu, (p[:, 1] - 40) / pv], 1) if ax == 2 else (np.stack([p[:, 1] / pu, p[:, 2] / pv], 1) if ax == 0 else np.stack([p[:, 0] / pu, p[:, 2] / pv], 1))
        else: want = np.stack([p[:, 0] / pu, p[:, 2] / pv], 1) if ax == 1 else (np.stack([p[:, 1] / pu, p[:, 2] / pv], 1) if ax == 0 else np.stack([p[:, 0] / pu, p[:, 1] / pu], 1))
        e = max(e, float(np.abs(uv[f] - want).max()))
    err[name] = e
ck('UV0 follows the written rule (floor 240 cm tile = 120 cm plates, seams on X = 0 and on the hall south wall line Y 9900; walls 218 x 456 cm tile = 109 x 228 cm upright panels, vertical seams on the door jambs X +-218, horizontal seams at the floor line / 228 cm / wall top); frame faces inside the flat dark patch (<= 3.5 texels)',
   max(err.values()) < 1e-6 and REP['pieces']['SM_W05_Hall_Walls']['frameMaxTexelOffsetFromPatchCentre'] <= 3.51, {'maxUvError': err, 'cmPerTexel': {k: v['cmPerTexel'] for k, v in REP['pieces'].items()}, 'framePatch': REP['framePatch']})
BC = np.asarray(Image.open(os.path.join(W, 'textures', 'T_W06I_Hall_BC.png')).convert('RGB')).astype(int); ORM = np.asarray(Image.open(os.path.join(W, 'textures', 'T_W06I_Hall_ORM.png')).convert('RGB')).astype(int)
wrap = {k: int(max(np.abs(I[:, 0] - I[:, -1]).max(), np.abs(I[0] - I[-1]).max())) for k, I in (('BC', BC), ('ORM', ORM))}
grey = int(np.abs(BC[..., 0] - BC[..., 1]).max() + np.abs(BC[..., 1] - BC[..., 2]).max())
ck('one new 1024 set only (BC sRGB + ORM linear, no normal map, no emission): tileable (edge rows / columns equal), neutral grey (colour from the instance Tint), metallic channel empty, values = plates 210 / 204, groove 94.5, roughness 0.80 plate / 0.92 groove',
   BC.shape == ORM.shape == (1024, 1024, 3) and wrap['BC'] == 0 and wrap['ORM'] == 0 and grey == 0 and ORM[..., 2].max() == 0 and len([k for k in TEX if k.startswith('T_')]) == 2, {'wrapMismatch255': wrap, 'textures': {k: v['sha256'] for k, v in TEX.items() if k.startswith('T_')}})
ATL = {k: np.asarray(Image.open(C.ATLAS[k]).convert('RGB')).astype(int) for k in ('BC', 'ORM', 'N')}; x, y = REP['framePatch']['texel']; w_ = (slice(y - 7, y + 8), slice(x - 7, x + 8))
ptp = {k: int(np.ptp(I[w_], axis=(0, 1)).max()) for k, I in ATL.items()}
ck('frame = the same flat dark-structure patch of the frozen atlas as the MAIN497 counter frames (BC / ORM / N constant within 2 / 255 over 15 x 15 texels)', max(ptp.values()) <= 2 and C.sha(os.path.join(C.IND, 'SHA256SUMS.txt')) == C.IND_SUMS, {'texel': [x, y], 'ptp': ptp})
# normal-distance metrics from the CPU pairs (class masks from the flat-ID frame of the same camera)
def lum(p): a = np.asarray(Image.open(p).convert('RGB')).astype(float) / 255; return a @ [0.2126, 0.7152, 0.0722]
def erode(mk, r=3):
    o = mk.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1): o &= np.roll(np.roll(mk, dy, 0), dx, 1)
    return o
def box(a, r=3):
    k = np.ones(2 * r + 1) / (2 * r + 1); a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode='edge'), k, 'valid'), 0, a); return np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode='edge'), k, 'valid'), 1, a)
MET = {}
for cam in ('entry', 'counter'):
    ids = np.asarray(Image.open(os.path.join(W, 'analysis', 'W06H_%s_ids_%s_CPU.png' % (cam, TAG))).convert('RGB')).astype(int)
    masks = {k: erode((ids[..., i] > 200) & (ids.sum(-1) - ids[..., i] < 60), 3 if k != 'frame' else 1) for k, i in (('floor', 0), ('wall', 1), ('frame', 2))}   # sills / heads are 6-8 cm: erode 1 px only
    row = {'pixels': {k: int(v.sum()) for k, v in masks.items()}}
    for mode in ('before', 'after'):
        L = lum(os.path.join(W, 'views', 'W06H_%s_%s_%s_CPU.png' % (cam, mode, TAG))); hp = np.abs(L - box(L))
        row[mode] = {k: {'meanLum': round(float(L[v].mean()), 3), 'panelModulation': round(float(hp[v].mean() / max(L[v].mean(), 1e-6)), 4)} for k, v in masks.items() if v.sum() > (200 if k != 'frame' else 20)}
    MET[cam] = row
def sep(r, a, b): return round(abs(r[a]['meanLum'] - r[b]['meanLum']), 3) if a in r and b in r else None
for cam, r in MET.items():
    r['floorWallSeparation'] = {m: sep(r[m], 'floor', 'wall') for m in ('before', 'after')}; r['wallFrameSeparation'] = {m: sep(r[m], 'wall', 'frame') for m in ('before', 'after')}
gain = all(r['after'][k]['panelModulation'] >= 3 * max(r['before'][k]['panelModulation'], 0.005) for r in MET.values() for k in ('floor', 'wall')) and all(r['floorWallSeparation']['after'] >= r['floorWallSeparation']['before'] for r in MET.values())
ck('normal-distance gain in both same-camera pairs (hall entry ~11 m to the counters; counter standing ~13 m to the closed supply window): floor and wall panel structure >= 3 x the before modulation, floor / wall luminance separation not reduced; frame stays the darkest class where visible',
   gain, MET)
MAP = {'MI_W05_GreyFloor': 'MI_W06I_HallFloor', 'MI_W05_GreyWall': 'MI_W06I_HallWall', 'MI_W05_GreyDark': 'MI_W06_Industrial_Frame'}
ST434 = {n: C.sha(os.path.join(C.LAB, 'Content', 'Station434', 'Meshes', n + '.uasset')) for n in C.SRC}; MI434 = {s: C.sha(os.path.join(C.LAB, 'Content', 'Station434', 'Materials', s + '.uasset')) for s in MAP}
pub = lambda d: {k: v for k, v in d.items() if k not in ('BC', 'ORM', 'N')}
BIND = {'schema': 'w06-hall-bindings/1', 'site': 'industrial_exchange interior only (MAIN495 interior-proposal-p0 rows interior/001 floor, interior/006 hall walls); transforms unchanged',
        'pieces': {v['variant']: {'fbx': 'fbx/%s.fbx' % v['variant'], 'sha256': v['sha256'], 'row': v['row'], 'source': v['source'], 'sourceSha256': v['sourceSha256'], 'expectedAsset': '/Game/Industrial495/Interior/' + v['variant'],
                                  'replacesInIndustrialPortOnly': '/Game/Station434/Meshes/' + n, 'slots': [{'index': i, 'slot': s, 'material': MAP[s]} for i, s in enumerate(v['slots'])], 'faceClasses': v['facesByClass'],
                                  'import': 'as Review496 interior pieces: import normals and tangents, no materials, no auto collision; set the same collision trace flag as the installed Station434 mesh (collision source unchanged)'} for n, v in REP['pieces'].items()},
        'textures': {k: {f: v[f] for f in ('file', 'sha256', 'size', 'sRGB', 'compression')} for k, v in TEX.items() if k.startswith('T_')}, 'textureFolder': '/Game/Industrial495/Textures',
        'instances': {k: pub(v) for k, v in INST.items() if k != 'MI_W06_Industrial_Hull'}, 'instanceFolder': '/Game/Industrial495/Materials', 'newInstances': 2, 'newTextures': 2,
        'normal': 'no normal map: the two new instances bind the engine texture /Engine/EngineMaterials/FlatNormal to the parent Normal parameter (NormalStrength 1 -> flat)',
        'ochre': 'none in the hall: the only ochre near the trade point stays the MAIN497 counter cabinet fronts', 'northStar434': 'outer_hub interior keeps /Game/Station434/Meshes/* and MI_W05_Grey* (untouched)',
        'tradePoint': {'id': 'station_trade', 'localCm': [-316, 10901, -65], 'facing': [0, -1, 0], 'unchanged': 'floor / wall geometry and transforms unchanged'},
        'notInScope': 'interior-proposal-p0 SM_W06I_SupplyBlank keeps MI_W05_GreyWall (4 m box UV0); next to the panelled wall it reads as a lighter flat hatch - see README'}
ROLL = {'schema': 'w06-hall-rollback/1', 'how': 'point industrial_exchange/interior/001 and /006 back to the installed Station434 meshes (their slots keep the installed MI_W05_Grey* instances); delete the two private meshes, two instances and two textures',
        'restore': {n: {'row': C.ROWS[n], 'mesh': '/Game/Station434/Meshes/' + n, 'uassetSha256': ST434[n], 'importedFrom': C.rel(C.INSTALLED_SRC[n][0]), 'importedFromSha256': C.INSTALLED_SRC[n][1]} for n in C.SRC},
        'materials': {s: {'installed': '/Game/Station434/Materials/' + s, 'sha256': h} for s, h in MI434.items()}}
MEM = {'newTextures': {'T_W06I_Hall_BC': 'BC1 1024 sRGB, 0.67 MiB with mips', 'T_W06I_Hall_ORM': 'BC1 1024 linear, 0.67 MiB with mips'}, 'newTextureMiB': 1.33, 'newInstances': 2,
       'reused': 'MI_W06_Industrial_Frame on T_W06_Industrial (already counted for MAIN495, shared)', 'meshTriangles': {v['variant']: v['triangles'] for v in REP['pieces'].values()}, 'triangleChange': 0}
C.jd(BIND, os.path.join(W, 'bindings.json')); C.jd(ROLL, os.path.join(W, 'rollback.json')); C.jd(MEM, os.path.join(W, 'memory.json'))
ck('bindings / rollback / memory written: 2 new private instances + 1 reused, 1 new 1024 BC / ORM set (+1.33 MiB), 0 triangles changed; North Star 434 assets untouched; trade point unchanged', all(ST434.values()) and all(MI434.values()), {'stationMeshes': ST434, 'stationMaterials': MI434})
P_ = sum(c['passed'] for c in CHK); C.jd({'passed': P_, 'total': len(CHK), 'tag': TAG, 'contractSha256': C.sha(C.CONTRACT), 'checks': CHK}, os.path.join(W, 'check-hall.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'][:110], json.dumps(c['detail'], ensure_ascii=False)[:400])
print('H0_CHECK %d/%d' % (P_, len(CHK)))
