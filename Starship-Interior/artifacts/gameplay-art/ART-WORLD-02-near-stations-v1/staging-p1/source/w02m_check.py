# ART-WORLD-02 P1 validator (Claude): read only, CPU; exit 1 on any failure, 2 when the report path is refused.
#   files              required files, every manifest / FILELIST entry present; frozen mode: SHA256SUMS complete and matching
#   inputs             MAIN262 contract / review, MAIN263 camera contract and run, MAIN262 native run, StellarEnvironment168, P0 package,
#                      game setting v0.1, material source manifests at their recorded SHA
#   sourceReuse        P0 sources byte-identical to staging-p0/source; exact_hull.py / fbx_raw.py identical to their origins
#   fbxReadBack        every FBX: UnitScaleFactor 1, accepted axes (-X coord / +Y front / +Z up, Lcl Rotation 0 0 180), one mesh model named
#                      as the file, no UCX / UBX, triangles, slot order = assembly, polygon slots = OBJ usemtl, vertices = OBJ (5e-5 m),
#                      UV0 + normals + tangents
#   assembly           12 / 13 MAIN262 logical pieces (+ crown supports), pivots = contract, matrices, UE pivots, bounds / triangles = OBJ
#   geometry (x10)     w02m_verify on the OBJ: budgets, slots, chunks, degenerate, coplanar, reserves, mounts, contacts, proposals, coverage
#   textures           <= 2048, RGB, SHA = metadata, base colour / roughness means = MI_AGP006_HullPanel
#   views              keyframes re-derived from the two native runs, 8 keyframes 1600 x 900, 6 diagnostics, 2 boards
#   frozen             P0, WORLD-01 P1, r4, 006A, 006B, 006C, FLIGHT-01 match their SHA256SUMS
#   flagsAndModes      flags false; report modes and mutated packages (package / frozen mode)
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python w02m_check.py <staging dir> <游戏 root> [--package] [--report <file>]
import sys, os, json, math, re, hashlib
sys.dont_write_bytecode = True
import numpy as np
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PACKAGE = '--package' in sys.argv; REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
FROZEN = os.path.isfile(os.path.join(KIT, 'SHA256SUMS.txt'))


def inside_dir(path, base):
    path, base = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(base))
    return path == base or path.startswith(base.rstrip('\\/') + os.sep)


def frozen_ancestor(path):
    d = os.path.dirname(os.path.realpath(path))
    while True:
        if os.path.isfile(os.path.join(d, 'SHA256SUMS.txt')):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            return None
        d = nd


if REPORT and (inside_dir(REPORT, KIT) or frozen_ancestor(REPORT)):
    print('REPORT REFUSED: %s resolves inside %s' % (REPORT, KIT if inside_dir(REPORT, KIT) else frozen_ancestor(REPORT)))
    sys.exit(2)
SRC = os.path.join(KIT, 'source'); sys.path.insert(0, SRC)
import w02m_verify as VF, w02m_fbxread as FX
RES = []
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
J = lambda *p: json.load(open(os.path.join(*p), encoding='utf-8'))


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def sums_of(d):
    return {l[66:]: l[:64] for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()}


GA = 'Starship-Interior/artifacts/gameplay-art/'; P0R = GA + 'ART-WORLD-02-near-stations-v1/staging-p0'
M = J(KIT, 'manifest.json'); A = J(KIT, 'data', 'assembly.json')
# 1 files
need = ['README.md', 'manifest.json', 'data/assembly.json', 'data/collision_meadow.json', 'data/collision_relay.json', 'data/collision_meadow.obj', 'data/collision_relay.obj',
        'data/mounts.json', 'data/materials.json', 'data/reuse.json', 'data/keyframes.json', 'textures/textures.json', 'blend/ART-WORLD-02_P1_near_modules.blend',
        'boards/W02P1-1-keyframes.png', 'boards/W02P1-2-modules.png', 'reports/check-modes.json', 'reports/selfcheck.json']
need += [L[k] for u in A['units'] for L in u['lods'] for k in ('fbx', 'obj')]
need += ['source/' + f for f in ('w02m_kit.py', 'w02m_pieces.py', 'w02m_build.py', 'w02m_verify.py', 'w02m_geom.py', 'w02m_selfcheck.py', 'w02m_textures.py', 'w02m_materials.py',
                                 'w02m_export.py', 'w02m_frames.py', 'w02m_render.py', 'w02m_boards.py', 'w02m_fbxread.py', 'w02m_check.py', 'package_w02m.py', 'exact_hull.py', 'fbx_raw.py')]
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
mf = [f['path'] for f in (M.get('files') or []) if not os.path.isfile(os.path.join(KIT, f['path'])) or (FROZEN and sha(os.path.join(KIT, f['path'])) != f['sha256'])]
sb = []
if FROZEN:
    S_ = sums_of(KIT); sb = [r for r, h in S_.items() if not os.path.isfile(os.path.join(KIT, r)) or sha(os.path.join(KIT, r)) != h]
    present = {os.path.relpath(os.path.join(dp, f), KIT).replace('\\', '/') for dp, _, fs in os.walk(KIT) for f in fs}
    sb += sorted(present - set(S_) - {'SHA256SUMS.txt'})
check('filesPresent', not mis and not mf and not sb, missing=mis[:8], manifestMismatch=mf[:5], sumsProblems=sb[:5], required=len(need))
# 2 inputs at their recorded SHA
bad = [i['path'] for i in M['inputs'] if not os.path.isfile(os.path.join(ROOT, i['path'])) or sha(os.path.join(ROOT, i['path'])) != i['sha256']]
pins = {'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json': '1e9539d9edc9dc3a8783487540b2f100e5701a3ee728749ffb803517964a03ff',
        P0R + '/SHA256SUMS.txt': '689bfb9ffedb2370727dbee4e3eb3fc017b5ecf69d8a9226a78870f2349f5a60'}
bad += [p for p, h in pins.items() if sha(os.path.join(ROOT, p)) != h or not any(i['path'] == p and i['sha256'] == h for i in M['inputs'])]
check('inputsAtSha', not bad and len(M['inputs']) >= 10, problems=bad[:6], inputs=len(M['inputs']))
C262 = J(ROOT, 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json')
# 3 source reuse
p0src = sorted(os.listdir(os.path.join(ROOT, P0R, 'source')))
p3 = [f for f in p0src if not os.path.isfile(os.path.join(SRC, f)) or sha(os.path.join(SRC, f)) != sha(os.path.join(ROOT, P0R, 'source', f))]
for f, origin in (('exact_hull.py', GA + 'ART-GP-006-main173-closeout/source/exact_hull.py'), ('fbx_raw.py', GA + 'ART-GP-006-ROBOT-engineer-v1/source-p1/fbx_raw.py')):
    if sha(os.path.join(SRC, f)) != sha(os.path.join(ROOT, origin)):
        p3.append(f)
check('sourceReuse', not p3, problems=p3, p0Sources=len(p0src))


# 4 FBX read-back against the package OBJ
def read_obj(path, slots, enames):
    V, F, S, E = [], [], [], []; s = e = 0
    for line in open(path, encoding='utf-8'):
        if line.startswith('v '):
            V.append([float(t) for t in line.split()[1:4]])
        elif line.startswith('g '):
            e = enames.index(line[2:].strip())
        elif line.startswith('usemtl '):
            s = slots.index(line[7:].strip())
        elif line.startswith('f '):
            F.append([int(t) - 1 for t in line.split()[1:4]]); S.append(s); E.append(e)
    return np.array(V, float), np.array(F, int).reshape(-1, 3), np.array(S, int), np.array(E, int)


units, fb = [], []
for u in A['units']:
    lods = []
    for L in u['lods']:
        V, F, S, E = read_obj(os.path.join(KIT, L['obj']), u['slots'], u['elementNames']); lods.append({'V': V, 'F': F, 'S': S, 'E': E})
        r = FX.read(os.path.join(KIT, L['fbx'])); prob = []; name = os.path.splitext(os.path.basename(L['fbx']))[0]
        if r['unitScale'] != 1.0 or r['axes'] != {'UpAxis': 2, 'UpAxisSign': 1, 'FrontAxis': 1, 'FrontAxisSign': 1, 'CoordAxis': 0, 'CoordAxisSign': -1}:
            prob.append('units / axes')
        rot = r['lcl'].get('Lcl Rotation', [0, 0, 0])
        if abs(rot[0]) > 1e-6 or abs(rot[1]) > 1e-6 or abs(rot[2] - 180.0) > 1e-4:
            prob.append(('Lcl Rotation', rot))
        if r['models'] != [name] or any(n.startswith(('UCX_', 'UBX_', 'USP_', 'UCP_')) for n in r['models']):
            prob.append(('models', r['models']))
        if r['materials'] != u['slots']:
            prob.append(('slots', r['materials']))
        if r['tris'] is None or len(r['tris']) != len(F):
            prob.append('triangles')
        else:
            if np.abs(np.array(u['pivotSiteM']) + r['V'][r['tris']] / 100.0 - V[F]).max() > 5e-5:
                prob.append('positions')
            pm = r['polyMaterial']
            if pm is None or not (np.array_equal(pm, S) or (len(pm) == 1 and np.all(S == pm[0]))):
                prob.append('polygon slots')
        if r['uvLayers'] != ['UV0'] or r['normalLayers'] < 1 or r['tangentLayers'] < 1:
            prob.append('layers')
        if prob:
            fb.append([name, prob])
    units.append(dict(u, lods=lods))
check('fbxReadBack', not fb and len(units) >= 38, problems=fb[:6], fbx=sum(len(u['lods']) for u in units))
# 5 assembly vs MAIN262 pieces
pa = []
for st in ('meadow', 'relay'):
    want = {q['id']: q for q in C262['pieces'][st]}; got = {u['logical'] for u in A['units'] if u['station'] == st}
    if got != set(want):
        pa.append([st, 'logical pieces', sorted(set(want) ^ got)])
    for u in [x for x in units if x['station'] == st]:
        q = want[u['logical']]; pv = np.array(q['proposedPivotSiteM'], float); Mx = np.array(u['sourceToSiteMatrix'], float)
        if u['pivotSiteM'] != q['proposedPivotSiteM'] or not np.allclose(Mx, [[0.01, 0, 0, pv[0]], [0, 0.01, 0, pv[1]], [0, 0, 0.01, pv[2]], [0, 0, 0, 1]]) or \
                not np.allclose(u['pivotUeCm'], [100 * pv[1], 100 * pv[0], 100 * pv[2]]):
            pa.append([u['unit'], 'pivot / matrix'])
        for L, LL in zip(u['lods'], [x for x in A['units'] if x['unit'] == u['unit']][0]['lods']):
            if LL['triangles'] != len(L['F']) or not np.allclose(LL['boundsSiteM'], [L['V'].min(0), L['V'].max(0)], atol=1e-9):
                pa.append([u['unit'], LL['lod'], 'triangles / bounds'])
    if sum(1 for u in A['units'] if u['station'] == st and u['piece'] == 'ApproachCrownSupport') != 1:
        pa.append([st, 'crown support sub-piece'])
check('assembly', not pa, problems=pa[:6])
# 6 geometry (MAIN262 rules) on the delivered OBJ
prop = {st: J(KIT, 'data', 'collision_%s.json' % st)['proposals'] for st in ('meadow', 'relay')}
R, D = VF.run(units, prop, C262, VF.load_reserves(ROOT, C262))
for r in R:
    check('geometry.' + r['check'], r['ok'], **{k: v for k, v in r.items() if k not in ('check', 'ok')})
# 7 textures
TJ = J(KIT, 'textures', 'textures.json'); tp = []
from PIL import Image
for fn, meta in TJ['files'].items():
    p = os.path.join(KIT, 'textures', fn); im = Image.open(p)
    if sha(p) != meta['sha256'] or im.size[0] > 2048 or im.size[1] > 2048 or im.mode != 'RGB':
        tp.append(fn)
bc = np.asarray(Image.open(os.path.join(KIT, 'textures', 'T_W02_HullPanel_BaseColor.png')), float) / 255.0
lin = np.where(bc <= 0.04045, bc / 12.92, ((bc + 0.055) / 1.055) ** 2.4).reshape(-1, 3).mean(0)
orm = np.asarray(Image.open(os.path.join(KIT, 'textures', 'T_W02_HullPanel_ORM.png')), float) / 255.0
if np.abs(lin - np.array([0.5029, 0.5089, 0.491])).max() > 0.004 or abs(orm[..., 1].mean() - 0.55) > 0.006 or orm[..., 2].max() > 0:
    tp.append('means')
check('textures', not tp, problems=tp, files=len(TJ['files']))
# 8 views: keyframes re-derived from the native runs
KF = J(KIT, 'data', 'keyframes.json'); vp = []
N = J(ROOT, KF['sources']['default']['path']); Cm = J(ROOT, KF['sources']['chase']['path'])
site = lambda u: [float(u[1]) / 100, float(u[0]) / 100, float(u[2]) / 100]
for f in KF['frames']:
    st = f['station']
    if f['mode'] == 'current-default':
        fr = next(s for s in N['stations'] if s['id'] == st)['arrivalFrames'][f['index']]
        ok = np.allclose(site(fr['cameraSiteUEcm']), f['cameraSiteM'], atol=1e-6) and np.allclose(site(fr['positionUEcm']), f['shipSiteM'], atol=1e-6)
    else:
        g = next(r for r in Cm['routes'] if r['id'] == st)['frames'][f['index']]; c, e, a = np.array(g['cameraSiteUEcm']), np.array(g['eyeCm']), g['yaw']
        s = c - np.array([math.cos(a) * e[0] + math.sin(a) * e[1], -math.sin(a) * e[0] + math.cos(a) * e[1], e[2]])
        ok = np.allclose(site(c), f['cameraSiteM'], atol=1e-6) and np.allclose(site(s), f['shipSiteM'], atol=1e-6) and abs(math.hypot(s[0], s[1]) / 100 - g['distance']) < 0.01
    png = os.path.join(KIT, 'previews', f['id'] + '.png')
    if not ok or not os.path.isfile(png) or Image.open(png).size != (1600, 900):
        vp.append(f['id'])
nk = len([p for p in os.listdir(os.path.join(KIT, 'previews')) if p.endswith('.png')]); nd = len([p for p in os.listdir(os.path.join(KIT, 'diagnostic')) if p.endswith('.png')])
check('views', not vp and nk == len(KF['frames']) <= 8 and nd == 6, problems=vp, keyframes=nk, diagnostics=nd)
# 9 frozen packages
pk = [P0R, GA + 'ART-WORLD-01-system-foundation-v1/staging-p1', 'Starship-Interior/artifacts/stellar-concepts-main165-r4', GA + 'ART-GP-006-main173-closeout/staging/ART-GP-006A-haven-r4',
      GA + 'ART-GP-006-main173-closeout/staging/ART-GP-006B-haven-ring-r3', GA + 'ART-GP-006C-qinghe/staging-near', GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1']; fz = []
for rel in pk:
    d = os.path.join(ROOT, rel)
    if not os.path.isfile(os.path.join(d, 'SHA256SUMS.txt')):
        fz.append([rel, 'no SHA256SUMS']); continue
    b = [r for r, h in sums_of(d).items() if not os.path.isfile(os.path.join(d, r)) or sha(os.path.join(d, r)) != h]
    if b:
        fz.append([rel, b[:3]])
check('frozenPackagesUntouched', not fz, problems=fz, packages=len(pk))
# 10 flags and modes
fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if M.get(k) is not False] + [k for k in ('cpuOnly',) if M.get(k) is not True]
cm = J(KIT, 'reports', 'check-modes.json'); cmf = [k for k, v in cm.get('modes', {}).items() if not v['ok']]; mx = cm.get('negativeExits', {})
neg_ok = (not (FROZEN or PACKAGE)) or (len(mx) >= 3 and all(v.get('exit') == 1 and v.get('expectedFailure') in v.get('failedChecks', []) for v in mx.values()))
check('flagsAndModes', not fl and not cmf and neg_ok, flags=fl, checkerModesFailed=cmf, mutatedPackages=mx)
out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work',
       'scope': 'CPU only (raw FBX float64, site OBJ, json, PNG); no Unreal import, no GPU, no engine collision or sweep', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str); print('report written outside the package:', REPORT)
else:
    print('stdout only (use --report <file outside the package>)')
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
