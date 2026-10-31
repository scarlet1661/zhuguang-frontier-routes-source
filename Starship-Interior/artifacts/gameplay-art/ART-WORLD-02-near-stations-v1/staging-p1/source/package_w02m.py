# ART-WORLD-02 P1 (Claude): assemble staging-p1 from work-p1m/ and source-p1/ - FBX / OBJ per unit and LOD, shared textures, collision
# proposals (+ review OBJ), assembly / mounts / materials / reuse data, editable .blend, 8 keyframes, 6 diagnostics, 2 boards, sources,
# README. Freezing as in the other packagers: report modes on a synthetic copy, three mutated packages that must exit 1 on the expected
# check, the package check with its report outside, manifest / FILELIST / SHA256SUMS, retried rename, re-verification, frozen inputs
# unchanged. Usage: python package_w02m.py <kit dir> <游戏 root> <scratch dir outside every package>
import sys, os, json, shutil, hashlib, glob, subprocess, platform, time, math
import numpy as np
sys.dont_write_bytecode = True
KIT, ROOT, SCR = sys.argv[1:4]
S_ = os.path.join(KIT, 'staging-p1'); T = S_ + '.partial'; W = os.path.join(KIT, 'work-p1m'); SRC = os.path.join(KIT, 'source-p1')
sys.path.insert(0, SRC)
import w02m_materials as MT, w02m_fbxread as FX
GA = 'Starship-Interior/artifacts/gameplay-art/'; LAB = 'Starship-Unreal-Lab/'
FROZEN = [GA + 'ART-WORLD-02-near-stations-v1/staging-p0', GA + 'ART-WORLD-01-system-foundation-v1/staging-p1', 'Starship-Interior/artifacts/stellar-concepts-main165-r4',
          GA + 'ART-GP-006-main173-closeout/staging/ART-GP-006A-haven-r4', GA + 'ART-GP-006-main173-closeout/staging/ART-GP-006B-haven-ring-r3', GA + 'ART-GP-006C-qinghe/staging-near',
          GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1']


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def tree(d):
    return {os.path.relpath(p, d).replace('\\', '/'): sha(p) for p in glob.glob(os.path.join(d, '**', '*'), recursive=True) if os.path.isfile(p)}


def frozen_state():
    out = {}
    for rel in FROZEN:
        d = os.path.join(ROOT, rel); lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()]
        out[rel] = {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS.txt')), 'entries': len(lines), 'mismatches': sum(1 for l in lines if sha(os.path.join(d, l[66:])) != l[:64])}
    return out


def run_check(kit, *extra):
    r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(kit, 'source', 'w02m_check.py'), kit, ROOT] + list(extra), capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


def sums(d):
    with open(os.path.join(d, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
        for rel, h in sorted(tree(d).items()):
            if rel != 'SHA256SUMS.txt':
                fh.write('%s  %s\n' % (h, rel))


if os.path.exists(S_):
    sys.exit('staging-p1 exists - delivered packages are frozen; refusing')
if os.path.exists(T):
    sys.exit('staging-p1.partial exists from an earlier failed run; inspect and remove it first')
if os.path.normcase(os.path.realpath(SCR)).startswith(os.path.normcase(os.path.realpath(KIT))):
    sys.exit('scratch dir must be outside the kit')
before = frozen_state()
for d in ('fbx', 'obj', 'textures', 'data', 'blend', 'previews', 'diagnostic', 'boards', 'reports/logs', 'source'):
    os.makedirs(os.path.join(T, d), exist_ok=True)
for sub, pat in (('fbx', '*.fbx'), ('obj', '*.obj'), ('textures', '*.png'), ('textures', 'textures.json'), ('previews', '*.png'), ('diagnostic', '*.png'), ('boards', '*.png')):
    for p in glob.glob(os.path.join(W, sub, pat)):
        shutil.copy2(p, os.path.join(T, sub, os.path.basename(p)))
shutil.copy2(os.path.join(W, 'blend', 'ART-WORLD-02_P1_near_modules.blend'), os.path.join(T, 'blend'))
for f in ('collision_meadow.json', 'collision_relay.json', 'keyframes.json'):
    shutil.copy2(os.path.join(W, 'data', f), os.path.join(T, 'data', f))
shutil.copy2(os.path.join(W, 'reports', 'selfcheck.json'), os.path.join(T, 'reports', 'selfcheck.json'))
for f in ('export.log', 'render.log'):
    shutil.copy2(os.path.join(W, f), os.path.join(T, 'reports', 'logs', f))
shutil.copy2(os.path.join(SRC, 'README-p1.md'), os.path.join(T, 'README.md'))
for p in glob.glob(os.path.join(SRC, '*.py')):
    shutil.copy2(p, os.path.join(T, 'source', os.path.basename(p)))
BJ = json.load(open(os.path.join(W, 'data', 'build.json'), encoding='utf-8')); C262 = json.load(open(os.path.join(ROOT, LAB + 'Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json'), encoding='utf-8'))
COLL = {st: json.load(open(os.path.join(T, 'data', 'collision_%s.json' % st), encoding='utf-8')) for st in ('meadow', 'relay')}
# ---- collision review OBJ
for st, c in COLL.items():
    with open(os.path.join(T, 'data', 'collision_%s.obj' % st), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('# %s collision proposals - site metres (station165); boxes as 12 triangles, convex hulls as their exact faces\n' % st); base = 1
        for r in c['proposals']:
            if r['shape'] == 'box':
                cc, h, ax, az = np.array(r['centre']), np.array(r['half']), np.array(r['axisX']), np.array(r['axisZ']); Ax = np.array([ax, np.cross(az, ax), az])
                P_ = [cc + sx * h[0] * Ax[0] + sy * h[1] * Ax[1] + sz * h[2] * Ax[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
                F_ = [t for a, b, c_, d in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)] for t in ((a, b, c_), (a, c_, d))]
            else:
                P_, F_ = r['pointsSiteM'], r['hullFaces']
            fh.write('o %s\n' % r['id'])
            for p in P_:
                fh.write('v %r %r %r\n' % tuple(float(x) for x in p))
            for f in F_:
                fh.write('f %d %d %d\n' % tuple(base + int(i) for i in f))
            base += len(P_)
# ---- assembly
units = []
for u in BJ['units']:
    pv = np.array(u['pivotSiteM'], float); rec = {k: u[k] for k in ('unit', 'station', 'piece', 'logical', 'child', 'chunk', 'pivotSiteM', 'slots', 'elementNames', 'elements')}
    rec['logical'] = u['logical']; rec['pivotUeCm'] = [100 * pv[1], 100 * pv[0], 100 * pv[2]]
    rec['sourceToSiteMatrix'] = [[0.01, 0, 0, pv[0]], [0, 0.01, 0, pv[1]], [0, 0, 0.01, pv[2]], [0, 0, 0, 1]]
    rec['collisionIds'] = [r['id'] for r in COLL[u['station']]['proposals'] if u['unit'] in r['partIds']]
    roles = {e['role'] for e in u['elements']}; rec['collisionRole'] = 'solid' if 'solid' in roles else 'decoration'
    if rec['collisionRole'] == 'decoration':
        rec['noCollisionReason'] = sorted({e['reason'] for e in u['elements'] if e['reason']})
    rec['lods'] = []
    for L in u['lods']:
        fn = '%s_LOD%d' % (u['unit'], L['lod'])
        rec['lods'].append({'lod': L['lod'], 'fbx': 'fbx/%s.fbx' % fn, 'fbxSha256': sha(os.path.join(T, 'fbx', fn + '.fbx')), 'obj': 'obj/%s.obj' % fn,
                            'objSha256': sha(os.path.join(T, 'obj', fn + '.obj')), 'triangles': L['triangles'], 'boundsSiteM': L['boundsSiteM']})
    r0 = FX.read(os.path.join(T, rec['lods'][0]['fbx'])); Vs = pv + r0['V'] / 100.0; wit = []
    for ax in range(3):                                                  # axis witnesses: raw FBX value -> site m -> UE cm
        i = int(np.argmax(Vs[:, ax])); s_ = Vs[i]
        wit.append({'extreme': '+%s' % 'xyz'[ax], 'rawFbxCm': [float(x) for x in r0['V'][i]], 'siteM': [float(x) for x in s_], 'ueCm': [100 * s_[1], 100 * s_[0], 100 * s_[2]]})
    rec['axisWitnesses'] = wit; units.append(rec)
json.dump({'schema': 'w02-p1-assembly/1', 'coordinateContract': {'path': LAB + 'SourceData/StellarEnvironment168/contract.json', 'revision': 2,
                                                                 'sha256': sha(os.path.join(ROOT, LAB + 'SourceData/StellarEnvironment168/contract.json'))},
           'contract': {'path': LAB + 'Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json', 'sha256': sha(os.path.join(ROOT, LAB + 'Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json'))},
           'siteToUnrealCm': C262['coordinates']['siteToUnrealCm'],
           'fbxConvention': 'raw FBX vertices are native centimetres relative to the pivot in Blender axes (site axes); UnitScaleFactor 1; the exporter writes the accepted 005 / 006 / '
                            'FLIGHT-01 node convention (GlobalSettings Coord -X / Front +Y / Up +Z, model Lcl Rotation 0 0 180). site m = pivotSiteM + raw / 100. Place each unit at '
                            'pivotUeCm with the importer that took 006A / 006B; the station conversion is already in pivotUeCm - do not apply it twice (axisWitnesses per unit).',
           'sourceToSiteMatrixNote': 'row-major, column vectors: editable .blend object-local centimetres -> site metres (scale 0.01 + pivot; no rotation)',
           'uv': 'UV0 box projection in site metres, 4 m per UV unit (006A / 006B); normals smooth with sharp edges above 35 degrees; tangents exported',
           'lodNote': 'every LOD keeps the unit pivot, placement and the same ordered slot list; switch distances are engineering-owned (MAIN262 loadingAndLod)',
           'chunks': 'Hub (2), Mast (4), MastPods (2), MastBeacons (4): spatial children <= 160 m along the long axis, same pivot as their logical piece',
           'children': 'Glass: translucent glazing kept apart from the opaque piece (MAIN262 materials.slots)', 'units': units},
          open(os.path.join(T, 'data', 'assembly.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---- mounts realised
mounts = {'contract': {'path': LAB + 'Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json', 'sha256': sha(os.path.join(ROOT, LAB + 'Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json')),
                       'sections': ['mounts', 'crown', 'signsAndBeacons']}, 'stations': {}}
for st in ('meadow', 'relay'):
    xf = 21.55 if st == 'meadow' else 23.55
    mounts['stations'][st] = {
        'contractMounts': C262['mounts'][st],
        'signFace': {'piece': 'SM_W02_%s_BerthSigns' % st.capitalize(), 'mount': 'sign.front', 'plateCentreSiteM': [0.0, 48.725, 18.3], 'plateSizeM': [16.0, 2.4], 'depthSiteY': [48.705, 48.75],
                     'normalSite': [0, 1, 0], 'upSite': [0, 0, 1], 'collision': 'NoCollision', 'identityToken': {'meadow': 'wheat ear', 'relay': 'dish'}[st] + ' (raised 1-2.4 cm, x -7.0 .. -6.2)',
                     'runtimeTextField': {'centreSiteM': [1.0, 48.75, 18.3], 'sizeM': [13.2, 1.8], 'normalSite': [0, 1, 0], 'note': 'blank: wording / numbers are runtime-drawn and depth-tested by engineering'}},
        'beacons': [{'mount': 'beacon.front.left', 'slot': 'MI_MK_Emissive_PortAmber', 'lensCentreSiteM': [-20.0, 48.7275, 20.5], 'lensSizeM': [0.36, 0.76], 'depthSiteY': [48.705, 48.75]},
                    {'mount': 'beacon.front.right', 'slot': 'MI_MK_Emissive_StarboardTeal', 'lensCentreSiteM': [20.0, 48.7275, 20.5], 'lensSizeM': [0.36, 0.76], 'depthSiteY': [48.705, 48.75]}],
        'crownSupports': {'piece': 'SM_W02_%s_ApproachCrownSupport' % st.capitalize(), 'logicalOwner': 'ApproachCrown', 'roofTopM': 23.1, 'footPlateBottomM': 23.1025, 'footPlateSizeM': [0.9, 0.9, 0.25],
                          'struts': [{'from': [s * 16.15, y, 23.42], 'to': [s * (xf + 0.1), yp, 29.12], 'sectionM': 0.5} for s in (-1, 1)
                                     for y, yp in zip((38.5, 41.0), ((38.5, 41.0) if st == 'meadow' else (38.55, 40.95)))],
                          'exceptionPrisms': C262['crown']['limitedReserveException']['prismsSiteM'], 'collisionIds': [r['id'] for r in COLL[st]['proposals'] if r['piece'] == 'ApproachCrownSupport'],
                          'note': 'optional with the crown: disabling ApproachCrown + ApproachCrownSupport leaves hangar access and every other module unchanged'}}
json.dump(mounts, open(os.path.join(T, 'data', 'mounts.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---- materials
TJ = json.load(open(os.path.join(T, 'textures', 'textures.json'), encoding='utf-8'))
mats = {'note': 'reused 006 / FLIGHT-01 slots keep their names and values; MI_W02_* fill identified gaps; emission strength values are preview-only (engineering owns them)',
        'sources': {k: {'path': p, 'sha256': sha(os.path.join(ROOT, p))} for k, (p, _) in MT.SRC.items()}, 'materials': MT.MATERIALS,
        'textures': {'binding': 'optional on MI_AGP006_HullPanel (averages equal the approved parameters)', 'files': TJ['files'], 'selfTest': TJ['selfTest']},
        'usage': {m: sorted({u['unit'] for u in BJ['units'] if m in u['slots']}) for m in MT.MATERIALS}}
json.dump(mats, open(os.path.join(T, 'data', 'materials.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---- reuse / replace table and inputs
REUSE = [(GA + 'ART-WORLD-02-near-stations-v1/staging-p0/SHA256SUMS.txt', 'replaced', 'P0 greybox (frozen): pieces, sizes and pivots carried over; P1 units replace its OBJ for production'),
         ('Starship-Interior/artifacts/stellar-concepts-main165-r4/data/meadow_mesh.obj', 'reference', 'r4 concept dimensions kept (silhouettes)'),
         ('Starship-Interior/artifacts/stellar-concepts-main165-r4/data/relay_mesh.obj', 'reference', 'r4 concept dimensions kept (silhouettes)'),
         ('Starship-Interior/artifacts/stellar-concepts-main165-r4/data/meadow_collision-map.json', 'replaced', 'r4 baseline 84 proposals: rebuilt (visual solids changed: collars, spokes, stacks, supports)'),
         ('Starship-Interior/artifacts/stellar-concepts-main165-r4/data/relay_collision-map.json', 'replaced', 'r4 baseline 77 proposals: rebuilt (visual solids changed: dishes closed, collars, brackets)'),
         (MT.SRC['006A'][0], 'reused', 'MI_AGP006_* slot names and parameters'), (MT.SRC['006C'][0], 'reused', 'MI_AGP006_GreenhouseGlass / TurbineWhite'),
         (MT.SRC['FLIGHT01'][0], 'reused', 'beacon family colours (portSideLinear amber / starboardSideLinear teal)'),
         (GA + 'ART-GP-006-main173-closeout/source/exact_hull.py', 'reused', 'exact convex hull (copied unchanged to source/)'),
         (GA + 'ART-GP-006-ROBOT-engineer-v1/source-p1/fbx_raw.py', 'reused', 'raw FBX reader (copied unchanged to source/)'),
         ('Starship-Interior/artifacts/stellar-concepts-main165/work/current-world.blend', 'reference', 'shared hangar context, linked read-only in the .blend and the CPU renders'),
         (GA + 'ART-WORLD-02-near-stations-v1/work/ship-current-B.npz', 'reference', 'K-01 reference hull for the CPU renders (P0 work data)'),
         (LAB + 'Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json', 'reference', 'sun direction per station (renders)')]
reuse = [{'path': p, 'sha256': sha(os.path.join(ROOT, p)), 'status': s, 'role': r} for p, s, r in REUSE]
json.dump({'schema': 'w02-p1-reuse/1', 'note': 'reused / replaced / reference inputs; none is modified or re-exported', 'files': reuse},
          open(os.path.join(T, 'data', 'reuse.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
INPUTS = [(LAB + 'Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json', 'P1 production contract'), (LAB + 'Docs/ArtContracts/ART-WORLD-02-P0-main262-review.json', 'P0 review'),
          (LAB + 'Docs/ArtContracts/flight-camera-main263.json', 'chase camera candidate contract'),
          (LAB + 'Automation/Evidence/Camera263-20261031/runtime-20261031-143504-c864e81e/camera263-native.json', 'chase candidate native frames'),
          (LAB + 'Automation/Evidence/World262-20261031/runtime-20261031-140854-716984e2/world262-native.json', 'current-default native frames, installed hangar bounds'),
          (LAB + 'SourceData/StellarEnvironment168/contract.json', 'reserves, frames'), (GA + 'ART-WORLD-02-near-stations-v1/staging-p0/SHA256SUMS.txt', 'P0 package'),
          (LAB + 'Docs/游戏设定.md', 'game setting v0.1 (MAIN267): station roles'), (MT.SRC['006A'][0], 'materials'), (MT.SRC['006C'][0], 'materials'), (MT.SRC['FLIGHT01'][0], 'beacon colours'),
          (LAB + 'Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json', 'sun direction')]
inputs = [{'path': p, 'sha256': sha(os.path.join(ROOT, p)), 'role': r} for p, r in INPUTS]
SC = json.load(open(os.path.join(T, 'reports', 'selfcheck.json'), encoding='utf-8'))


def manifest(check=None, files=None):
    tri = {st: [sum(L['triangles'] for u in units if u['station'] == st for L in u['lods'] if L['lod'] == l) for l in range(3)] for st in ('meadow', 'relay')}
    return {'schemaVersion': 1, 'deliveryId': 'ART-WORLD-02-near-stations-P1', 'author': 'Claude', 'date': '2026-10-31', 'status': 'review-only',
            'request': 'user 2026-10-31; ArtRequests MAIN262 (contract), MAIN263 - MAIN267', 'coordinateContractSha256': sha(os.path.join(ROOT, LAB + 'SourceData/StellarEnvironment168/contract.json')),
            'sites': {st: {'sourceFrame': 'station165', 'pieces': sorted({u['logical'] for u in units if u['station'] == st}), 'units': len([u for u in units if u['station'] == st]),
                           'trianglesPerLod': tri[st], 'budget': C262['loadingAndLod']['lodBudgetsTriangles'][st], 'collisionProposals': COLL[st]['count']} for st in ('meadow', 'relay')},
            'parts': 'data/assembly.json', 'materials': 'data/materials.json', 'textures': sorted(TJ['files']), 'mounts': 'data/mounts.json', 'reuse': 'data/reuse.json',
            'collisionProposals': {st: {'file': 'data/collision_%s.json' % st, 'obj': 'data/collision_%s.obj' % st, 'count': COLL[st]['count'], 'budget': 128} for st in ('meadow', 'relay')},
            'sourceFiles': sorted('source/' + os.path.basename(p) for p in glob.glob(os.path.join(T, 'source', '*.py'))) + ['blend/ART-WORLD-02_P1_near_modules.blend'],
            'views': {'keyframes': sorted(os.path.basename(p) for p in glob.glob(os.path.join(T, 'previews', '*.png'))), 'diagnostic': sorted(os.path.basename(p) for p in glob.glob(os.path.join(T, 'diagnostic', '*.png'))),
                      'boards': sorted(os.path.basename(p) for p in glob.glob(os.path.join(T, 'boards', '*.png')))},
            'inputs': inputs, 'buildSelfCheck': {r['check']: r['ok'] for r in SC['results']},
            'verificationScope': {'cpu': 'raw FBX float64, site OBJ, exact hulls, reserves / mounts / contacts / coverage, Blender Cycles CPU previews',
                                  'nativeImport': 'none', 'gpu': 'none', 'engineCollisionOrSweep': 'none'},
            'cpuOnly': True, 'unrealVerified': False, 'gpuVerified': False, 'installed': False,
            'tools': {'python': platform.python_version(), 'blender': '5.2 (background, CPU, via run_bl.ps1)'}, 'frozenInputsChecked': before, 'checks': check, 'files': files}


json.dump(manifest(), open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'modes': {}}, open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'))
syn = os.path.join(SCR, 'w02m-synthetic-package')
if os.path.exists(syn):
    shutil.rmtree(syn)
shutil.copytree(T, syn); sums(syn)
modes = {}
t0 = tree(syn); code, log = run_check(syn); t1 = tree(syn)
modes['default'] = {'exit': code, 'unchanged': t0 == t1, 'stdoutOnly': 'stdout only' in log, 'ok': t0 == t1 and 'stdout only' in log and code in (0, 1)}
outside = os.path.join(SCR, 'w02m-synthetic-report.json')
if os.path.exists(outside):
    os.remove(outside)
code, log = run_check(syn, '--report', outside); t2 = tree(syn)
modes['reportOutside'] = {'exit': code, 'unchanged': t1 == t2, 'written': os.path.isfile(outside), 'ok': t1 == t2 and os.path.isfile(outside) and code in (0, 1)}
inside_p = os.path.join(syn, 'reports', 'evil.json')
code, log = run_check(syn, '--report', inside_p); t3 = tree(syn)
modes['reportInsideRefused'] = {'exit': code, 'unchanged': t2 == t3, 'written': os.path.exists(inside_p), 'ok': code == 2 and t2 == t3 and not os.path.exists(inside_p)}
link = os.path.join(SCR, 'w02m-link-into-package')
try:
    import _winapi
    if os.path.exists(link):
        os.rmdir(link)
    _winapi.CreateJunction(os.path.join(syn, 'reports'), link)
    code, log = run_check(syn, '--report', os.path.join(link, 'evil2.json')); t4 = tree(syn)
    modes['reportViaLinkRefused'] = {'exit': code, 'unchanged': t3 == t4, 'written': os.path.exists(os.path.join(syn, 'reports', 'evil2.json')),
                                     'ok': code == 2 and t3 == t4 and not os.path.exists(os.path.join(syn, 'reports', 'evil2.json'))}
    os.rmdir(link)
except Exception as ex:
    modes['reportViaLinkRefused'] = {'ok': False, 'error': repr(ex)}
shutil.rmtree(syn)
if os.path.exists(outside):
    os.remove(outside)


def mut_obj_vertex(d):                                                   # a delivered OBJ no longer matches its FBX
    p = os.path.join(d, 'obj', 'SM_W02_Meadow_Hub_C0_LOD0.obj'); L = open(p, encoding='utf-8').read().splitlines(True)
    i = next(k for k, l in enumerate(L) if l.startswith('v ')); x = [float(t) for t in L[i].split()[1:]]; L[i] = 'v %r %r %r\n' % (x[0] + 0.3, x[1], x[2])
    open(p, 'w', encoding='utf-8', newline='\n').write(''.join(L))


def mut_proposal(d):                                                     # a hangar-link proposal pushed into original-assembly-preserve
    p = os.path.join(d, 'data', 'collision_relay.json'); c = json.load(open(p, encoding='utf-8'))
    r = next(r for r in c['proposals'] if r['piece'] == 'HangarLink' and r['shape'] == 'convex'); r['pointsSiteM'] = [[q[0] - 1.0, q[1], q[2]] for q in r['pointsSiteM']]
    json.dump(c, open(p, 'w', encoding='utf-8'), indent=1)


def mut_sign(d):                                                         # the sign plate pushed 3 cm out of the 5 cm mouth layer
    p = os.path.join(d, 'obj', 'SM_W02_Meadow_BerthSigns_LOD0.obj'); L = open(p, encoding='utf-8').read().splitlines(True)
    for k, l in enumerate(L):
        if l.startswith('v '):
            x = [float(t) for t in l.split()[1:]]; L[k] = 'v %r %r %r\n' % (x[0], x[1] + 0.03, x[2])
    open(p, 'w', encoding='utf-8', newline='\n').write(''.join(L))


neg = {}
for name, fn, expect in (('objVertexTampered', mut_obj_vertex, 'fbxReadBack'), ('proposalIntoPreserve', mut_proposal, 'geometry.collisionProposals'),
                         ('signBeyondMouthLayer', mut_sign, 'geometry.reserves')):
    d = os.path.join(SCR, 'w02m-negative-' + name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(T, d); fn(d); sums(d)
    code, log = run_check(d)
    neg[name] = {'exit': code, 'expectedFailure': expect, 'failedChecks': sorted({l.split()[2] for l in log.splitlines() if l.startswith('CHECK FAIL')})}
    shutil.rmtree(d)
json.dump({'note': 'w02m_check.py report modes on an independent synthetic frozen copy; negativeExits: mutated synthetic packages that must exit 1 with the expected check failing',
           'files': len(t0), 'modes': modes, 'negativeExits': neg}, open(os.path.join(T, 'reports', 'check-modes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if not all(v['ok'] for v in modes.values()) or not all(v['exit'] == 1 and v['expectedFailure'] in v['failedChecks'] for v in neg.values()):
    print(json.dumps({'modes': modes, 'neg': neg}, ensure_ascii=False, indent=1)); sys.exit('checker modes / negative exits failed; %s left for inspection' % T)
rep = os.path.join(SCR, 'w02m-package-check.json')
code, log = run_check(T, '--package', '--report', rep)
open(os.path.join(T, 'reports', 'logs', 'check-package.log'), 'w', encoding='utf-8').write(log)
if code:
    print(log[-4000:]); sys.exit('package check failed (exit %d); %s left for inspection' % (code, T))
shutil.copy2(rep, os.path.join(T, 'reports', 'check.json')); os.remove(rep)
CK = json.load(open(os.path.join(T, 'reports', 'check.json'), encoding='utf-8'))
for d in glob.glob(os.path.join(T, '**', '__pycache__'), recursive=True):
    shutil.rmtree(d)
FILES = sorted(os.path.relpath(p, T).replace('\\', '/') for p in glob.glob(os.path.join(T, '**', '*'), recursive=True) if os.path.isfile(p))
FILES = [f for f in FILES if f not in ('manifest.json', 'FILELIST.txt', 'SHA256SUMS.txt')]
json.dump(manifest({'passed': '%d/%d' % (CK['passed'], CK['total']), 'criteria': {c['check']: c['ok'] for c in CK['checks']}, 'checkerModes': {k: v['ok'] for k, v in modes.items()},
                    'negativeExits': neg}, [{'path': f, 'bytes': os.path.getsize(os.path.join(T, f)), 'sha256': sha(os.path.join(T, f))} for f in FILES]),
          open(os.path.join(T, 'manifest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ALL = FILES + ['manifest.json']
with open(os.path.join(T, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n') as fh:
    for f in ALL:
        fh.write('%s\t%d\n' % (f, os.path.getsize(os.path.join(T, f))))
with open(os.path.join(T, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as fh:
    for f in ALL + ['FILELIST.txt']:
        fh.write('%s  %s\n' % (sha(os.path.join(T, f)), f))
for attempt in range(6):
    try:
        os.rename(T, S_); break
    except PermissionError:
        time.sleep(3)
else:
    sys.exit('rename failed 6 times; partial left for inspection')
lines = open(os.path.join(S_, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()
bad = [l for l in lines if sha(os.path.join(S_, l[66:])) != l[:64]]
listed2 = set(l[66:] for l in lines) | {'SHA256SUMS.txt'}
present = set(os.path.relpath(p, S_).replace('\\', '/') for p in glob.glob(os.path.join(S_, '**', '*'), recursive=True) if os.path.isfile(p))
after = frozen_state()
print('PACKAGE_W02M', 'files', len(present), 'sums', len(lines), 'mismatches', len(bad), 'unlisted', sorted(present - listed2)[:5],
      'SHA256SUMS', sha(os.path.join(S_, 'SHA256SUMS.txt')), 'checks', '%d/%d' % (CK['passed'], CK['total']), 'modes', {k: v['ok'] for k, v in modes.items()},
      'negativeExits', {k: v['exit'] for k, v in neg.items()}, 'frozen untouched', after == before, flush=True)
sys.exit(1 if bad or present != listed2 or after != before or any(v['mismatches'] for v in after.values()) else 0)
