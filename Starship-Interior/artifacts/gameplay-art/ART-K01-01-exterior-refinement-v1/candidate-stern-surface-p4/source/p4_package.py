# ART-K01-01 candidate-stern-surface-p4 (Claude, MAIN577 stern surface): freeze once - the part_02484 FBX (attempt 2) with the appended private slot, the 1024 BC / ORM,
# binding (five original + new slot, private MI, rollback), the array / corner whitelist (build report), Blender read-back, panel metrics measured on the r9 ordinary
# baseline and on the CPU frames, the rear 720p CPU pair (+ attempt-1 frame) and the read-only rock P2 normal-source decomposition (backup).
# Usage: python p4_package.py <attempt-1 work dir> <attempt-2 work dir> <before png>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF; import k1_fbx
W1, W2, BEFORE = sys.argv[1:4]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-stern-surface-main577.json'); CT = jl(CONP); O = CT['output']; PKG = os.path.join(O['root'], O['candidate'])
assert os.path.normcase(os.path.join(O['root'], O['source'])) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN577', '## MAIN578'])
R1, R2 = jl(os.path.join(W1, 'build-report.json')), jl(os.path.join(W2, 'build-report.json')); CHK = jl(os.path.join(W2, 'check-blender.json')); RK = jl(os.path.join(W2, 'backup', 'rock-p2-normal-sources.json'))
assert R1['design'] == 'v1' and R2['design'] == 'v2' and R2['contract']['sha256'] == sha(CONP) and CHK['allPass'] and all(R2['cornerChecks'].values()) and all(R2['unchangedChecks'].values())
assert sha(os.path.join(W2, *R2['fbx']['file'].split('/'))) == R2['fbx']['sha256']
# ---- panel metrics: face-set mask projected with the contract camera; core = eroded interior, edge = outer band, surround = ring outside
mm = k1_fbx.batch_models(CT['sources'][0]['path'], {'part_02484'})['part_02484']; MAN = jl(os.path.join(LAB, 'SourceData', 'import-manifest.json')); P = [p for p in MAN['parts'] if p['id'] == 'part_02484'][0]
Wv = mm['V'] * np.array([100, -100, 100.0]) + np.array(P['origin']); st = mm['starts']; T = np.array([Wv[mm['corners'][st[f]:st[f] + 3]] for f in CT['faceSet']['sourcePolygons']])
cam = CT['camera']; e = np.array(cam['eyeCm']); t = np.array(cam['targetCm']); fw = (t - e) / np.linalg.norm(t - e); rt = np.cross([0, 0, 1.0], fw); rt /= np.linalg.norm(rt); up = np.cross(fw, rt)
def measure(path):
    im = Image.open(path).convert('RGB'); Wd, H = im.size; kf = (Wd / 2) / math.tan(math.radians(cam['horizontalFov'] / 2))
    proj = lambda Pp: np.stack([Wd / 2 + ((Pp - e) @ rt) / ((Pp - e) @ fw) * kf, H / 2 - ((Pp - e) @ up) / ((Pp - e) @ fw) * kf], -1)
    mk = Image.new('L', im.size, 0); dr = ImageDraw.Draw(mk)
    for tr in T: dr.polygon([tuple(x) for x in proj(tr)], fill=255)
    A = np.asarray(im).astype(float); m = np.asarray(mk) > 0; s = 1 if H == 720 else 1.5
    core = np.asarray(mk.filter(ImageFilter.MinFilter(int(13 * s) | 1))) > 0; edge = m & ~(np.asarray(mk.filter(ImageFilter.MinFilter(int(7 * s) | 1))) > 0); ring = (np.asarray(mk.filter(ImageFilter.MaxFilter(15))) > 0) & ~m
    lum = lambda sel: round(float(A[sel].mean()), 1)
    return {'image': os.path.basename(path), 'height': H, 'coreMeanLum': lum(core), 'coreLumP10P90': np.percentile(A[core].mean(1), [10, 90]).round(1).tolist(), 'edgeBandMeanLum': lum(edge), 'surroundMeanLum': lum(ring)}
BL = {b['height']: b for b in CT['baselines']}
for b in BL.values(): assert sha(b['path']) == b['sha256']
MET = {'schema': 'p4-metrics/1', 'rule': 'face set projected with the contract rear camera; core = interior eroded ~6 px (720), edge = outer ~3 px band, surround = 7 px ring outside; mean sRGB luminance',
       'r9OrdinaryBaseline': [measure(BL[720]['path']), measure(BL[1080]['path'])],
       'cpu': {'before': measure(BEFORE), 'attempt1 (v1, 13.5 cm, border 118)': measure(os.path.join(W1, 'views', 'K01SS_after_engRear.png')), 'attempt2 (v2, 15 cm, border 134, delivered)': measure(os.path.join(W2, 'views', 'K01SS_after2_engRear.png'))}}
r9, cb = MET['r9OrdinaryBaseline'][0], MET['cpu']['before']
MET['equivalence'] = {'shader': 'before = mat_0237 HullGraphite rebuilt by k1_mat.industrial (the M_Industrial maths of import_ship.py: raw tint as linear, broad noise, tex_011 detail on UV1, roughness clamps) - equivalent inputs to the native shared MI, unlike the URP-Lit slot of the rejected casing task',
                      'exposure': 'the CPU frame is darker than the ordinary capture by a near-constant factor (surround %.1f vs %.1f, core %.1f vs %.1f: x%.2f / x%.2f); the core / surround ratio matches (CPU %.2f, r9 %.2f)' % (cb['surroundMeanLum'], r9['surroundMeanLum'], cb['coreMeanLum'], r9['coreMeanLum'], r9['surroundMeanLum'] / cb['surroundMeanLum'], r9['coreMeanLum'] / cb['coreMeanLum'], cb['coreMeanLum'] / cb['surroundMeanLum'], r9['coreMeanLum'] / r9['surroundMeanLum']),
                      'remainingApproximation': 'Blender Perlin noise for the shader value noise; Cycles path-traced occlusion (ORM R not multiplied); hangar lights / reflections of the client not reproduced - absolute levels are not native',
                      'expectedOrdinary': 'scaled by the measured factor, the delivered border band would sit near %.0f against the existing rim %.0f and field %.0f in the r9 720 capture (estimate, not a capture)' % (MET['cpu']['attempt2 (v2, 15 cm, border 134, delivered)']['edgeBandMeanLum'] * r9['surroundMeanLum'] / cb['surroundMeanLum'], r9['edgeBandMeanLum'], r9['coreMeanLum'])}
MET['decision'] = 'two attempts used; attempt 2 delivered (border at the 15 cm limit, field unchanged in brightness: no brighter ship)'
json.dump(MET, open(os.path.join(W2, 'metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
binding = {'schema': 'p4-binding/1', 'task': 'MAIN577 stern surface', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'part': 'part_02484', 'source': R2['source'], 'fbx': R2['fbx']['file'], 'fbxSha256': R2['fbx']['sha256'],
           'slots': [{'index': i, 'slot': s, 'material': 'unchanged (as installed r8)' if i < 5 else 'MI_K01Stern (private, new)'} for i, s in enumerate(R2['fbx']['slots'])],
           'privateInstance': {'MI_K01Stern': {'parent': '/Game/Exterior408/Materials/M_K01_Surface', 'BaseColor': 'T_K01Stern_BC', 'ORM': 'T_K01Stern_ORM', 'MetallicScale': 1, 'RoughnessScale': 1, 'normal': None, 'emission': None}},
           'textures': {'T_K01Stern_BC': {'file': 'textures/T_K01Stern_BC.png', 'sha256': R2['textures']['bc']['sha256'], 'settings': CT['textureSettings']['BaseColor']}, 'T_K01Stern_ORM': {'file': 'textures/T_K01Stern_ORM.png', 'sha256': R2['textures']['orm']['sha256'], 'settings': CT['textureSettings']['ORM']}},
           'faces': {'count': 160, 'polygons': CT['faceSet']['sourcePolygons'], 'from': 'mat_0237 (slot 0)', 'to': 'mat_k01stern (slot 5)'},
           'rollback': 'point part_02484 back to the installed r8 asset (the engineering-corrected large-panel mesh, source %s) with its five slots; delete MI_K01Stern / T_K01Stern_*' % R2['source']['sha256'][:12]}
json.dump(binding, open(os.path.join(W2, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'binding.json': os.path.join(W2, 'binding.json'), 'fbx/part_02484.fbx': os.path.join(W2, 'fbx', 'part_02484.fbx'), 'textures/T_K01Stern_BC.png': os.path.join(W2, 'textures', 'T_K01Stern_BC.png'), 'textures/T_K01Stern_ORM.png': os.path.join(W2, 'textures', 'T_K01Stern_ORM.png'),
         'reports/build-report.json': os.path.join(W2, 'build-report.json'), 'reports/attempt1-build-report.json': os.path.join(W1, 'build-report.json'), 'reports/check-blender.json': os.path.join(W2, 'check-blender.json'), 'reports/metrics.json': os.path.join(W2, 'metrics.json'),
         'views/K01SS_engRear_before_720.png': BEFORE, 'views/K01SS_engRear_after_720.png': os.path.join(W2, 'views', 'K01SS_after2_engRear.png'), 'views/K01SS_engRear_attempt1_after_720.png': os.path.join(W1, 'views', 'K01SS_after_engRear.png'),
         'backup/rock-p2-normal-sources.json': os.path.join(W2, 'backup', 'rock-p2-normal-sources.json')}
SRC = ['p4_build.py', 'p4_check_bl.py', 'p4_rock_decomp.py', 'p4_package.py', 'h1_scene.py', 'k1_fbx.py', 'k1_mat.py', 'k6_views.json', 'k6_fbxio.py', 'w6_freeze.py', 'p4_README_stern_surface.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-K01-01-exterior-refinement-v1/' + O['candidate'], 'task': 'MAIN577 stern surface (Claude) + read-only rock P2 normal-source backup', 'attempts': '2 of 2 (attempt 2 delivered)', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourceDirectory': 'ART-K01-01-exterior-refinement-v1/' + O['source'], 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'metrics': MET,
       'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'p4_README_stern_surface.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n); print(json.dumps(MET['cpu'], ensure_ascii=False)); print(MET['equivalence']['exposure']); print(MET['equivalence']['expectedOrdinary'])
