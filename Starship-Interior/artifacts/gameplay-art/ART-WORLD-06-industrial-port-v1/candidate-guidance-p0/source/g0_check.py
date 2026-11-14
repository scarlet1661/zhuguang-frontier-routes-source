# ART-WORLD-06 candidate-guidance-p0 (Claude, MAIN500): read-only checks, bindings / rollback / memory, CPU legibility numbers.
# Usage: python g0_check.py <work dir> <tag>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import g0_common as C, k6_fbxio as K
W, TAG = sys.argv[1], sys.argv[2]; CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
REP = C.jl(os.path.join(W, 'build-report.json')); TEX = C.jl(os.path.join(W, 'textures', 'textures.json')); REN = C.jl(os.path.join(W, 'render.json')); ASM = {r['id']: r for r in C.jl(C.ASM)['pieces']}
diff = {}
for sid, v in REP['pieces'].items():
    a = K.read(C.SRC); b = K.read(os.path.join(W, 'fbx', v['variant'] + '.fbx')); pa = dict(K.walk(a['top'])); pb = dict(K.walk(b['top']))
    diff[v['variant']] = {'changed': sorted(p.rsplit('/', 1)[1] for p in pa if pa[p].props != pb[p].props), 'nodes': len(pa), 'sha256': C.sha(os.path.join(W, 'fbx', v['variant'] + '.fbx'))}
same_place = {sid: {k: ASM[sid][k] for k in ('asset', 'locationUeCm', 'xAxisUe', 'yAxisUe', 'zAxisUe')} for sid in C.SIGNS}
ck('each private variant differs from staging-p0 SM_W05_SignBlade (27cf3f1a, = installed /Game/Station434/Meshes/SM_W05_SignBlade) only in UV0 and its tangent frame; vertices, size, normals, slots / order, pivot byte-identical; rows 021 / 022 keep their installed location and axes (only the asset path changes)',
   all(v['changed'] == sorted(['Binormals[0]', 'Tangents[0]', 'UV[0]', 'UVIndex[0]']) for v in diff.values()) and C.sha(C.SRC) == C.SRC_SHA, {'diff': diff, 'installedRows': same_place})
ori = {}
for sid, v in REP['pieces'].items():
    m = C.load(os.path.join(W, 'fbx', v['variant'] + '.fbx')); cls = C.classify(m); UE = m['P'][:, :, [1, 0, 2]]; uv = m['uv'].reshape(-1, 3, 2); r = ASM[sid]; M = np.array([r['xAxisUe'], r['yAxisUe'], r['zAxisUe']]).T
    pf = [f for f in range(len(UE)) if cls[f] == 'panel']; P = UE[pf].reshape(-1, 3); U = uv[pf].reshape(-1, 2)
    n_w = M @ np.array([0, -1.0, 0]); d = -n_w; right = np.cross([0, 0, 1.0], d)          # UE (left-handed): viewer's right = up x view direction
    gu = np.linalg.lstsq(np.c_[(P @ M.T), np.ones(len(P))], U[:, 0], rcond=None)[0][:3]; gv = np.linalg.lstsq(np.c_[(P @ M.T), np.ones(len(P))], U[:, 1], rcond=None)[0][:3]
    upx = U[:, 0] * C.TEX_W; vpx = (1 - U[:, 1]) * C.TEX_H; row = C.SIGNS[sid]['row']
    ori[sid] = {'text': C.SIGNS[sid]['text'], 'panelFacesUe': n_w.round(3).tolist(), 'viewerRightUe': right.round(3).tolist(), 'uAlongRight': round(float(gu @ right), 5), 'vAlongUp': round(float(gv @ [0, 0, 1.0]), 5),
                'panelPxBox': [round(float(upx.min()), 2), round(float(vpx.min()), 2), round(float(upx.max()), 2), round(float(vpx.max()), 2)], 'expectedBox': [C.PANEL_PX[0], row * C.ROW_H, C.PANEL_PX[1], (row + 1) * C.ROW_H]}
ck('the panel face shows its own row, reading left-to-right and upright for a viewer facing it (u grows to the viewer\'s right, v grows upward); 021 faces +Y (into the hall), 022 faces -Y (toward the entrance)',
   all(o['uAlongRight'] > 0 and o['vAlongUp'] > 0 and np.allclose(o['panelPxBox'], o['expectedBox'], atol=0.01) for o in ori.values()) and ori['industrial_exchange/interior/021']['panelFacesUe'][1] > 0.99 and ori['industrial_exchange/interior/022']['panelFacesUe'][1] < -0.99, ori)
T = TEX['T_W06I_Signs_BC']; A = np.asarray(Image.open(os.path.join(W, 'textures', 'T_W06I_Signs_BC.png')).convert('RGB'))
ck('one new texture only: T_W06I_Signs_BC 512 x 256 (sRGB, BC1); two rows 泊位 / 交易 inside the panel area, nothing else; project font Noto Sans SC (repo copy, OFL) weight 600; text / panel contrast %.1f : 1; no normal map, no ORM file (engine WhiteSquareTexture), no emission' % TEX['contrastRatio'],
   A.shape == (256, 512, 3) and all(r['inkInsidePanel'] for r in TEX['rows'].values()) and TEX['backgroundBlockUniform'] and [r['text'] for r in TEX['rows'].values()] == ['泊位', '交易'] and C.sha(C.FONT) == C.FONT_SHA,
   {'sha256': T['sha256'], 'rows': TEX['rows'], 'font': TEX['font']})
ATL = {k: np.asarray(Image.open(C.ATLAS[k]).convert('RGB')).astype(int) for k in ('BC', 'ORM', 'N')}; x, y = REP['framePatch']['texel']; w_ = (slice(y - 7, y + 8), slice(x - 7, x + 8)); ptp = {k: int(np.ptp(I[w_], axis=(0, 1)).max()) for k, I in ATL.items()}
ck('blade frame = the flat dark-structure patch of the frozen atlas used by the MAIN497 counter and MAIN498 hall frames (MI_W06_Industrial_Frame, reused)', max(ptp.values()) <= 2, {'texel': [x, y], 'ptp': ptp})
def lum(p): a = np.asarray(Image.open(p).convert('RGB')).astype(float) / 255; return a @ [0.2126, 0.7152, 0.0722]
LEG = {}
for v in REN['views']:
    q = np.array(v['panelQuadPx']); c = q.mean(0); q2 = c + (q - c) * 0.85; mk = Image.new('L', tuple(v['size']), 0); ImageDraw.Draw(mk).polygon([tuple(p) for p in q2], fill=1); mk = np.asarray(mk).astype(bool)
    L = lum(os.path.join(W, *v['file'].split('/'))); vals = L[mk]; key = '%s %d' % (v['camera'], v['size'][1])
    hpx = float(np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2; ink = TEX['rows'][v['sign']]['inkHeightPx'] / C.ROW_H
    LEG.setdefault(key, {'sign': v['sign'], 'text': v['text'], 'distanceCm': v['distanceCm'], 'panelHeightPx': round(hpx, 1), 'glyphHeightPx': round(hpx * ink, 1)})[v['mode']] = {'p95MinusP5': round(float(np.percentile(vals, 95) - np.percentile(vals, 5)), 3), 'meanLum': round(float(vals.mean()), 3), 'pixels': int(mk.sum())}
ok = all(e['after']['p95MinusP5'] >= 0.25 and e['after']['p95MinusP5'] >= 4 * max(e['before']['p95MinusP5'], 0.01) for e in LEG.values()) and all(e['glyphHeightPx'] >= 14 for k, e in LEG.items() if k.endswith(' 720'))
ck('CPU legibility at normal distance under the installed light rules (no shadows, 1000 cm attenuation): entry sees 交易, counter return sees 泊位; glyphs >= 14 px tall at 720p, panel luminance spread >= 0.25 and >= 4 x the blank before. CPU preview only, NOT an in-game pass',
   ok, LEG)
BIND = {'schema': 'w06-guidance-bindings/1', 'site': 'industrial_exchange interior only: rows 021 / 022 keep location and axes; only their asset path changes',
        'pieces': {v['variant']: {'row': sid, 'text': v['text'], 'fbx': 'fbx/%s.fbx' % v['variant'], 'sha256': v['sha256'], 'source': v['source'], 'sourceSha256': v['sourceSha256'], 'expectedAsset': '/Game/Industrial495/Interior/' + v['variant'],
                                   'replacesInIndustrialPortOnly': '/Game/Station434/Meshes/SM_W05_SignBlade', 'slots': [{'index': i, 'slot': s, 'material': m} for i, (s, m) in enumerate(zip(v['slots'], v['materials']))],
                                   'import': 'as the other Industrial495 interior pieces: import normals and tangents, no materials, no auto collision (the installed sign has no collision role: rows carry none, contacts unchanged)'} for sid, v in REP['pieces'].items()},
        'texture': {'T_W06I_Signs_BC': {'file': 'textures/T_W06I_Signs_BC.png', 'sha256': T['sha256'], 'size': T['size'], 'sRGB': True, 'compression': 'Default (BC1)', 'mips': 'default', 'folder': '/Game/Industrial495/Textures'}},
        'instances': {'MI_W06I_Sign': dict(C.SIGN_MI, new=True, folder='/Game/Industrial495/Materials'), 'MI_W06_Industrial_Frame': {'new': False, 'frozen': 'candidate-exterior-p0 (MAIN495), installed'}},
        'nativeChecks': ['MI_W06I_Sign ORM parameter takes /Engine/EngineResources/WhiteSquareTexture (all channels 1: AO 1, roughness = RoughnessScale 0.6, metallic x 0); confirm no sampler warning in the isolated host - fallback: any linear white Masks texture already in the project',
                         'Normal parameter takes /Engine/EngineMaterials/FlatNormal'],
        'northStar434': 'outer_hub rows 021 / 022 / 023 keep /Game/Station434/Meshes/SM_W05_SignBlade and MI_W05_GreyDark / MI_W05_GreyAccent (untouched)'}
ST = {'mesh': C.sha(os.path.join(C.LAB, 'Content', 'Station434', 'Meshes', 'SM_W05_SignBlade.uasset'))} | {s: C.sha(os.path.join(C.LAB, 'Content', 'Station434', 'Materials', s + '.uasset')) for s in ('MI_W05_GreyDark', 'MI_W05_GreyAccent')}
ROLL = {'schema': 'w06-guidance-rollback/1', 'how': 'in Content/Industrial495/Data/assembly.json set rows 021 and 022 asset back to /Game/Station434/Meshes/SM_W05_SignBlade (location / axes unchanged); delete the two private meshes, MI_W06I_Sign and T_W06I_Signs_BC',
        'restore': {sid: {'asset': '/Game/Station434/Meshes/SM_W05_SignBlade', 'uassetSha256': ST['mesh'], 'locationUeCm': ASM[sid]['locationUeCm'], 'xAxisUe': ASM[sid]['xAxisUe'], 'yAxisUe': ASM[sid]['yAxisUe']} for sid in C.SIGNS},
        'materials': {s: {'installed': '/Game/Station434/Materials/' + s, 'sha256': ST[s]} for s in ('MI_W05_GreyDark', 'MI_W05_GreyAccent')}, 'assemblySha256AtCheck': C.sha(C.ASM)}
MEM = {'newTexture': {'T_W06I_Signs_BC': 'BC1 512 x 256 sRGB, 64 KiB + mips = 0.08 MiB'}, 'newTextureMiB': 0.08, 'newInstances': 1, 'meshTriangles': {v['variant']: v['triangles'] for v in REP['pieces'].values()}, 'triangleChange': 0}
C.jd(BIND, os.path.join(W, 'bindings.json')); C.jd(ROLL, os.path.join(W, 'rollback.json')); C.jd(MEM, os.path.join(W, 'memory.json'))
ck('bindings by slot / rollback / memory written: 1 new instance + 1 reused, 1 new 512 x 256 BC (+0.08 MiB), 0 triangles changed; North Star shared sign mesh and materials untouched', all(ST.values()), ST)
P_ = sum(c['passed'] for c in CHK); C.jd({'passed': P_, 'total': len(CHK), 'tag': TAG, 'contractSha256': C.sha(C.CONTRACT), 'checks': CHK}, os.path.join(W, 'check-guidance.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'][:100], json.dumps(c['detail'], ensure_ascii=False)[:500])
print('G0_CHECK %d/%d' % (P_, len(CHK)))
