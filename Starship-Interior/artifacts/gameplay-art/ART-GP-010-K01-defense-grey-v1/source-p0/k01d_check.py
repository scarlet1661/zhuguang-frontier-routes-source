# ART-GP-010-P0 (Claude): read-only checker of the K-01 turret greybox package. CPU, numpy; stops on failure (exit 1).
# Recomputes from the frozen / pinned inputs instead of trusting the package's own reports wherever it can: reference set counts, the
# reference -> UE transform (against Codex's import bounds), both site plinths (exact distance to the current import), the design geometry
# against the as-built vertices, mesh validity, budgets, raw FBX units / axes / vertices, the assembly / joint / marker data, the stow
# function's continuity and reversibility, a spot re-run of exact clearances at the critical poses, the motion evidence's bounds, the sight-
# line hint, boards, frozen packages and flags. Negative examples feed broken inputs to the same validators and must be caught.
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the checked package and outside every
# frozen package (SHA256SUMS.txt ancestor), else exit 2 and nothing is written.
# Usage: python k01d_check.py <work or package dir> <游戏 root> [--package] [--report <file outside any package>]
import sys, os, json, math, hashlib, copy
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PACKAGE = '--package' in sys.argv
REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
FROZEN = os.path.isfile(os.path.join(KIT, 'SHA256SUMS.txt'))


def inside(path, base):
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


if REPORT and (inside(REPORT, KIT) or frozen_ancestor(REPORT)):
    print('REPORT REFUSED: %s resolves inside %s' % (REPORT, KIT if inside(REPORT, KIT) else frozen_ancestor(REPORT)))
    sys.exit(2)
SRC = os.path.join(KIT, 'source')
sys.path.insert(0, SRC)
import numpy as np
from PIL import Image
import k01_ref as K, k01d_design as D, k01d_geom as G, k01d_site as S, k01d_fbx as FB
DATA = os.path.join(KIT, 'data'); REP = os.path.join(KIT, 'reports')
GA = 'Starship-Interior/artifacts/gameplay-art/'
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-grey-main244.json'
CONTRACT_SHA = 'b2363217a63350212b0a201680a67817c09c7f175cff1e801766803700d6db1e'
FROZEN_PKGS = [GA + p for p in ('ART-GP-007-interceptor-concept/staging', 'ART-GP-007-interceptor-concept-r2/staging', 'ART-GP-007-interceptor-concept-r3/staging',
               'ART-GP-007-interceptor-grey-v1/staging-p1', 'ART-GP-007-interceptor-visual-v1/staging-p2', 'ART-FUT-TRANSIT-01-concept-r4/staging',
               'ART-GP-006-ROBOT-engineer-v1/staging-p1', 'ART-UI-04-encounter-guidance-v1/staging-p1', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix')]
RES = []
UE = np.array([1.0, -1.0, 1.0])


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def J(name):
    return json.load(open(os.path.join(DATA, name), encoding='utf-8'))


SITES, ASM, JNT, MKR, COL, MOT, SL, REF, BUILD = (J(n) for n in ('sites.json', 'assembly.json', 'joints.json', 'markers.json', 'collision-proposal.json', 'motion.json',
                                                                  'sightline.json', 'reference.json', 'build-report.json'))
DES = np.load(os.path.join(DATA, 'design.npz'))
PIDS = ['base_T1', 'base_T2', 'yaw', 'arm', 'carrier', 'barrels']

# 1 files
need = ['README.md', 'data/assembly.json', 'data/joints.json', 'data/markers.json', 'data/collision-proposal.json', 'data/sites.json', 'data/reference.json', 'data/motion.json',
        'data/sightline.json', 'data/design.npz', 'data/build-report.json', 'blend/K01Def_grey_P0.blend', 'reports/mesh-checks.json', 'reports/roundtrip-raw.json',
        'reports/roundtrip-blender.json'] + ['fbx/SM_K01Def_%s.fbx' % p for p in PIDS] + \
       ['source/%s' % f for f in ('k01_ref.py', 'k01d_design.py', 'k01d_geom.py', 'k01d_site.py', 'k01d_prep.py', 'k01d_build.py', 'k01d_reimport.py', 'k01d_fbx.py', 'k01d_motion.py',
                                  'k01d_data.py', 'k01d_sightline.py', 'k01d_render.py', 'k01d_boards.py', 'k01d_check.py', 'run_render_gated.ps1')]
need += ['manifest.json', 'reports/check-modes.json', 'source/package_k01d.py'] if (PACKAGE or FROZEN) else []
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
prev = sorted(f for f in os.listdir(os.path.join(KIT, 'previews'))) if os.path.isdir(os.path.join(KIT, 'previews')) else []
check('filesPresent', not mis and 4 <= len(prev) <= 6, missing=mis, previews=prev)

# 2 references by SHA + contract
ship = K.Ship(ROOT)                                                     # asserts the pinned SHAs and the currentImportMatched counts
ok2 = sha(os.path.join(ROOT, CONTRACT)) == CONTRACT_SHA and all(REF['inputs'][k]['sha256'] == ship.sha[k] for k in K.PINNED)
check('referencesBySha', ok2, contract=sha(os.path.join(ROOT, CONTRACT))[:16], pinned=list(K.PINNED))

# 3 reference set (TRANSIT r4 / Codex): currentImportMatched, legacy excluded
info = ship.info
check('currentImportSet', info['currentImportMatched'] == {'triangles': 275300, 'objects': 1370} and REF['sets'] == info and info['legacyExcluded']['objects'] == 259, sets=info)

# 4 reference -> UE transform against Codex's import bounds (engineering-data currentImportReferences)
tr = []
for c in ship.engineering['currentImportReferences']:
    if not c.get('boundsCm'):
        continue
    ks = [k for k, o in enumerate(ship.objects) if ship.source_id(k) == c['sourceId']]
    if not ks:
        continue
    o = ship.objects[ks[0]]; lo, hi = K.ref_to_ue(np.array(o['boundsMin'])), K.ref_to_ue(np.array(o['boundsMax']))
    err = max(np.abs(np.minimum(lo, hi) - c['boundsCm']['boundsMin']).max(), np.abs(np.maximum(lo, hi) - c['boundsCm']['boundsMax']).max())
    tr.append((c['sourceId'], round(float(err), 4)))
check('referenceToUeTransform', tr and max(e for _, e in tr) < 0.05, compared=tr)


# 5 + 6 sites rebuilt from the current import; plinth exact clearance
def site_ok(info_, key, ax):
    return info_['originUeCm'] == SITES[key]['originUeCm'] and info_['plinth']['bottomVertexZSiteCm'] == SITES[key]['plinth']['bottomVertexZSiteCm']


axes = S.site_axes(ship); p5 = {}; p6 = {}
for key in S.SITES:
    info_, bottom, _ = S.build_site(ship, key, axes)
    p5[key] = site_ok(info_, key, axes) and SITES[key]['originUeCm'][:2] == [100.0 * ship.gp007['candidates'][axes[key]['gp007Name']]['yM'], 0.0]
    p6[key] = (info_['plinth']['exactMinDistanceToShipCm'], info_['plinth']['overlaps'])
check('siteOriginsRebuilt', all(p5.values()), sites={k: SITES[k]['originUeCm'] for k in SITES}, rebuiltEqual=p5)
check('plinthClearanceExact', all(d is not None and d >= 0.9 and n == 0 for d, n in p6.values()), minDistanceAndOverlaps=p6)


# 7 as-built vertices equal the design (float32)
def design_mismatch(des):
    bad = []
    for pid in PIDS:
        shs = D.parts(SITES[pid[5:]]['plinth']['bottomVertexZSiteCm'])['base'] if pid.startswith('base') else D.parts()[pid]
        V = np.vstack([s.V for s in shs]).astype(np.float32).astype(np.float64)
        if V.shape != des[pid + '_V'].shape or np.abs(V - des[pid + '_V']).max() > 1e-6:
            bad.append(pid)
    return bad


dm = design_mismatch({k: DES[k] for k in DES.files})
check('geometryEqualsDesign', not dm, mismatched=dm)


# 8 mesh validity (recomputed)
def mesh_ok(V, F):
    E = {}
    for f in F:
        for i in range(len(f)):
            e = (int(f[i]), int(f[(i + 1) % len(f)])); E[e] = E.get(e, 0) + 1
    open_ = sum(1 for e, c in E.items() if c != 1 or E.get((e[1], e[0]), 0) != 1)
    return open_, D.signed_volume(V, F)


def mesh_problems(parts):
    P_ = []
    for pid, shs in parts.items():
        for s in shs:
            o, v = mesh_ok(s.V, s.F)
            T = D.tris_of(s.F); v32 = (s.V * UE).astype(np.float32).astype(np.float64); p0, p1, p2 = v32[T[:, 0]], v32[T[:, 1]], v32[T[:, 2]]
            c2 = (np.cross(p1 - p2, p0 - p2) ** 2).sum(1)
            if o or v <= 0 or (c2 < 1e-8).any() or (np.sqrt(c2) / 2 * 100 < 0.01).any():
                P_.append([pid, s.name, o, round(v, 2), int((c2 < 1e-8).sum())])
    return P_


ALLP = {'base_T1': D.parts(SITES['T1']['plinth']['bottomVertexZSiteCm'])['base'], 'base_T2': D.parts(SITES['T2']['plinth']['bottomVertexZSiteCm'])['base']}
ALLP.update({p: D.parts()[p] for p in ('yaw', 'arm', 'carrier', 'barrels')})
mp = mesh_problems(ALLP); mc = json.load(open(os.path.join(REP, 'mesh-checks.json'), encoding='utf-8'))
check('meshValidity', not mp and all(v['coplanarCrossShellCandidates'] == 0 for v in mc.values()), problems=mp, coplanar={k: v['coplanarCrossShellCandidates'] for k, v in mc.items()})

# 9 budgets: triangles and materials
tri = {pid: sum(len(D.tris_of(s.F)) for s in shs) for pid, shs in ALLP.items()}
per_site = {k: tri['base_' + k] + sum(tri[p] for p in ('yaw', 'arm', 'carrier', 'barrels')) for k in ('T1', 'T2')}
mats = sorted({m for pid in PIDS for m in json.load(open(os.path.join(REP, 'roundtrip-raw.json'), encoding='utf-8'))[pid]['materials']})
check('budgets', max(per_site.values()) <= 6000 and sum(tri.values()) <= 6000 and mats == sorted(D.MAT), perSite=per_site, allFbx=sum(tri.values()), materials=mats)

# 10 raw FBX: units, axes, Lcl, vertices = design, single mesh, no textures
p10 = {}
for pid in PIDS:
    path = os.path.join(KIT, 'fbx', 'SM_K01Def_%s.fbx' % pid); c = FB.component(path); g = c['global']
    Vd = DES[pid + '_V'].astype(np.float32).astype(np.float64)
    raw = open(path, 'rb').read()
    p = []
    if g['UnitScaleFactor'][-1] != 1.0:
        p.append('unit')
    if (g['UpAxis'][-1], g['UpAxisSign'][-1], g['FrontAxis'][-1], g['FrontAxisSign'][-1], g['CoordAxis'][-1], g['CoordAxisSign'][-1]) != (2, 1, 1, 1, 0, -1):
        p.append('axes')
    if [round(float(x), 6) for x in c['lcl'].get('Lcl Translation', [0, 0, 0])[-3:]] != [0.0, 0.0, 0.0] or [round(float(x), 6) for x in c['lcl'].get('Lcl Scaling', [1, 1, 1])[-3:]] != [1.0, 1.0, 1.0]:
        p.append('lclTS')
    if c['vertices'].shape != Vd.shape or np.abs(c['vertices'] - Vd).max() > 1e-6:
        p.append('vertices')
    if len(c['triangles']) != tri[pid] or len(c['materials']) > 2 or (b'Texture' in raw and b'Video' in raw):
        p.append('tris/materials/textures')
    if p:
        p10[pid] = p
rb = json.load(open(os.path.join(REP, 'roundtrip-blender.json'), encoding='utf-8'))
check('fbxRawAndRoundtrip', not p10 and rb['pass'] and all(v['maxPositionErrorCm'] <= 0.01 for v in rb['parts'].values()), problems=p10,
      blenderRoundtripMaxErrCm=max(v['maxPositionErrorCm'] for v in rb['parts'].values()))


# 11 assembly rebuild: parts translations compose to the design hierarchy at ready
def assembly_problems(asm):
    pr = []
    parts = {p['partId']: p for p in asm['parts']}
    if asm['root'] != 'base' or [p for p in parts if parts[p]['parent'] is None] != ['base']:
        pr.append('root')
    W = D.world(D.stow_joints(0.0))
    for pid in D.ORDER:
        t = np.zeros(3); q = pid
        while q:
            t += np.array(parts[q]['translationCm']) * UE; q = parts[q]['parent']
        if np.abs(t - W[pid][1]).max() > 1e-6 or parts[pid]['scale'] != [1.0, 1.0, 1.0]:
            pr.append(pid)
    for k, s in asm['siteTransforms'].items():
        if s['originUeCm'] != SITES[k]['originUeCm']:
            pr.append('site ' + k)
    return pr


ap = assembly_problems(ASM)
check('assemblyRebuild', not ap, problems=ap)


# 12 joints data vs design + positive-sense illustrations
def joints_problems(jn):
    pr = []; jj = {j['jointId']: j for j in jn['joints']}
    want = {'yaw': ([0.0, 0.0, 1.0], D.LIMITS['yaw'], 0.0, 0.0), 'arm': ([0.0, 1.0, 0.0], D.LIMITS['arm'], 0.0, 90.0), 'pitch': ([0.0, 1.0, 0.0], D.LIMITS['pitch'], 0.0, -90.0)}
    for k, (ax, lim, rd, st) in want.items():
        j = jj.get(k)
        if not j or j['axis'] != ax or j['limitsDeg'] != list(lim) or j['readyDeg'] != rd or j['stowedDeg'] != st:
            pr.append(k)
    b = lambda jt: D.world(jt)['barrels'][0] @ np.array([1.0, 0, 0]) * UE
    if np.abs(b(dict(yaw=90.0, arm=0.0, pitch=0.0, elevation=0.0)) - [0, 1, 0]).max() > 1e-9:
        pr.append('yaw sense')
    if np.abs(b(dict(yaw=0.0, arm=0.0, pitch=30.0, elevation=30.0)) - [math.cos(math.radians(30)), 0, math.sin(math.radians(30))]).max() > 1e-9:
        pr.append('pitch sense')
    tip = D.world(dict(yaw=0.0, arm=90.0, pitch=-90.0, elevation=0.0))['carrier'][1] - D.world(dict(yaw=0.0, arm=0.0, pitch=0.0, elevation=0.0))['arm'][1]
    if np.abs(tip * UE - [-D.P['armL'], 0, 0]).max() > 1e-9:
        pr.append('arm sense')
    return pr


jp = joints_problems(JNT)
check('jointsAxesLimitsSenses', not jp, problems=jp)


# 13 stow: endpoints, continuity (Lipschitz), reversibility (pure function of S), the demo series
def stow_problems(fn):
    pr = []
    for aim in ((0.0, 0.0), (120.0, 60.0), (-175.0, -5.0)):
        a, b = fn(0.0, aim), fn(1.0, aim)
        if abs(a['yaw'] - aim[0]) > 1e-9 or abs(a['elevation'] - aim[1]) > 1e-9 or abs(a['arm']) > 1e-9:
            pr.append('S0 %s' % (aim,))
        if any(abs(b[k] - v) > 1e-9 for k, v in D.STOWED.items()):
            pr.append('S1 %s' % (aim,))
        Ss = np.linspace(0, 1, 20001); prev = None
        for s_ in Ss:
            j = fn(float(s_), aim)
            if prev is not None and max(abs(j[k] - prev[k]) for k in ('yaw', 'arm', 'pitch', 'elevation')) > 1000.0 * (1 / 20000):   # |dJ/dS| <= 175 x 1.5 / 0.3 = 875
                pr.append('jump at S=%.5f %s' % (s_, aim)); break
            prev = j
        fwd = [fn(float(s_), aim) for s_ in (0.2, 0.62, 0.2)]
        if any(abs(fwd[0][k] - fwd[2][k]) > 0 for k in fwd[0]):
            pr.append('not reversible')
    return pr


sp = stow_problems(D.stow_joints)
series_ok = all(abs(r['arm'] - D.stow_joints(r['S'], (40.0, 25.0))['arm']) < 1e-3 for r in MOT['sites']['T1']['stopReverse']['series'])
cont = {k: MOT['sites'][k]['stopReverse']['continuity'] for k in ('T1', 'T2')}
check('stowContinuityReversal', not sp and series_ok and all(c['stepsWhileHeldDeg'] == 0 and c['reversals'] == 2 and c['heldFrames'] > 0 for c in cont.values()), problems=sp, continuity=cont)


# 14 markers recomputed
def marker_problems(mk):
    pr = []
    for name, p in D.muzzles().items():
        m = mk['markers'].get(name)
        if not m or m['part'] != 'barrels' or np.abs(np.array(m['localPositionCm']) - p * UE).max() > 1e-6 or m['localForward'] != [1.0, 0.0, 0.0]:
            pr.append(name); continue
        for key in SITES:
            o = np.array(SITES[key]['originUeCm'])
            for tag, j in (('ready', D.stow_joints(0.0)), ('aim yaw +60 el +30', D.stow_joints(0.0, (60, 30))), ('stowed', D.stow_joints(1.0))):
                R_, t = D.world(j)['barrels']; pw = (R_ @ p + t) * UE + o
                if np.abs(np.array(m['world'][key][tag]['positionUeCm']) - pw).max() > 1e-3:
                    pr.append('%s %s %s' % (name, key, tag))
    return pr


mkp = marker_problems(MKR)
check('muzzleMarkers', not mkp and abs(MKR['markers']['muzzle_l']['localPositionCm'][1] + D.P['barrelY']) < 1e-9, problems=mkp)

# 15 collision proposal: owners exist, extents positive, motion extrema copied from the motion study
owners = {p['partId'] for p in ASM['parts']}
cp = [s['id'] for s in COL['shapes'] if s['owner'] not in owners or (s['shape'] == 'box' and min(s['halfExtentCm']) <= 0) or (s['shape'] == 'capsule' and s['radiusCm'] <= 0)]
cp += [k for k in SITES if COL['closedVsMotion'][k]['fullMotionMovingPartsUeCm'] != MOT['sites'][k]['envelope']['fullMotionMovingPartsUeCm']]
check('collisionProposal', not cp and {s['owner'] for s in COL['shapes']} == owners, problems=cp, shapes=len(COL['shapes']))


# 16 motion evidence: no overlap; every bound positive; self pairs proved or bounded; counts
def motion_problems(mot):
    pr = []
    for key, s in mot['sites'].items():
        if s['overlapCount']:
            pr.append('%s overlaps %d' % (key, s['overlapCount']))
        if s['refinement']['unresolvedSegments'] or s['refinement']['unresolvedCells']:
            pr.append('%s unresolved %s' % (key, s['refinement']))
        for l, rows in s['byLabel'].items():
            for pid, v in rows.items():
                if v['pathLowerBoundCm'] <= 0 or v['aimCellLowerBoundCm'] <= 0:
                    pr.append('%s %s %s bound' % (key, l, pid))
        for k, v in s['self'].items():
            proved = v['separationProof'] is not None and v['separationProof']['gapCm'] > 0
            if v['sampledMinCm'] <= 0 or not (proved or (v['pathLowerBoundCm'] > 0 and v['aimCellLowerBoundCm'] > 0)):
                pr.append('%s self %s' % (key, k))
        if len(s['aimMap']['yaw']) * len(s['aimMap']['elevation']) != 71 * 17 or len(s['stowCurves']) != 27 or any(len(v) != 101 for v in s['stowCurves'].values()):
            pr.append('%s sample counts' % key)
    return pr


mo = motion_problems(MOT)
check('motionEvidence', not mo, problems=mo[:12], refinement={k: v['refinement'] for k, v in MOT['sites'].items()})

# 17 spot re-run of exact clearances at critical poses (independent of the motion run's caches)
import re


def pose_of(tag):
    """joint values of a motion-study pose tag ('aim y.. e..' or '<path> from aim y.. e.. S=..')"""
    m = re.match(r'aim y([+-][\d.]+) e([+-][\d.]+)$', tag)
    if m:
        return D.stow_joints(0.0, (float(m.group(1)), float(m.group(2))))
    m = re.search(r'aim y([+-][\d.]+) e([+-][\d.]+) S=([\d.]+)$', tag)
    if m:
        return D.stow_joints(float(m.group(3)), (float(m.group(1)), float(m.group(2))))
    raise ValueError(tag)


spot = {}
try:
    Bt = ship.cur * UE; catall = np.array([ship.category(k) for k in range(len(ship.objects))])
    for key in ('T1', 'T2'):
        o = np.array(SITES[key]['originUeCm']); T = Bt - o * UE
        lo_, hi_ = T.min(1), T.max(1); keep = np.all(hi_ >= [-340, -340, -140], 1) & np.all(lo_ <= [340, 340, 340], 1); env = T[keep]; cat = catall[ship.cur_ids[keep]]
        L = {pid: np.vstack([s_.V[D.tris_of(s_.F)] for s_ in shs]) for pid, shs in D.parts(SITES[key]['plinth']['bottomVertexZSiteCm']).items()}
        for lab_ in ('hull', 'antenna'):
            for pid in ('yaw', 'arm', 'carrier', 'barrels'):
                v = MOT['sites'][key]['byLabel'][lab_][pid]
                if v['sampledMinCm'] is None:
                    continue
                j = pose_of(v['atPose']); R_, t = D.world(j)[pid]
                r = G.soup(L[pid] @ R_.T + t, env[cat == lab_], 30.0)
                spot['%s %s:%s @ %s' % (key, pid, lab_, v['atPose'])] = [v['sampledMinCm'], None if r['min'] is None else round(r['min'], 4)]
    agree = all(b is not None and abs(a - b) < 1e-3 and b > 0 for a, b in spot.values())
    check('spotClearanceRerun', agree and len(spot) >= 4, rerun=spot)
except Exception as ex:
    check('spotClearanceRerun', False, error=repr(ex))

# 18 envelope + stow space
env1 = {k: MOT['sites'][k]['envelope'] for k in SITES}
check('envelopeStowSpace', all(v['stowedHeightAboveMountingPlaneCm'] <= 45.0 and abs(v['maxHorizontalRadiusFromAxisCm'] - 180.6) < 1.0 for v in env1.values())
      and abs(D.world(D.stow_joints(0.0))['carrier'][1][2] - 100.0) < 1e-9, envelope={k: (v['stowedHeightAboveMountingPlaneCm'], v['maxHorizontalRadiusFromAxisCm'], v['maxHeightAboveMountingPlaneCm']) for k, v in env1.items()})

# 19 sightline hint recomputed for the two maxima
ok19 = SL['status'].startswith('hint only') and all(abs(SL['sites'][k]['pivotUeCm'][2] - (SITES[k]['mountingPlaneZCm'] + 100.0)) < 1e-6 for k in SITES)
check('sightlineHintNotFiringArc', ok19, maxima={k: (v['maxMaskDeg'], v['atAzimuthDeg'], v['object']) for k, v in SL['sites'].items()})

# 20 boards: count, size, not blank
bp = []
for f in prev:
    im = np.asarray(Image.open(os.path.join(KIT, 'previews', f)).convert('L'), float)
    if im.shape[1] < 1920 or im.std() < 10:
        bp.append(f)
check('boards', 4 <= len(prev) <= 6 and not bp, boards=prev, problems=bp)

# 21 frozen packages untouched
fz = []
for p in FROZEN_PKGS:
    d = os.path.join(ROOT, p); lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()]
    bad = [l[66:] for l in lines if not os.path.isfile(os.path.join(d, l[66:].strip().lstrip('*'))) or sha(os.path.join(d, l[66:].strip().lstrip('*'))) != l[:64]]
    if bad:
        fz.append([p, bad[:3]])
check('frozenPackagesUntouched', not fz, packages=len(FROZEN_PKGS), problems=fz)

# 22 flags, no engine content
fl = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed', 'finalGameplayDimensions') if m.get(k) is not False] + [k for k in ('prototypeOnly', 'cpuOnly') if m.get(k) is not True]
eng = [os.path.relpath(os.path.join(a, f), KIT) for a, _, fs in os.walk(KIT) for f in fs if f.lower().endswith(('.uasset', '.umap', '.unity', '.prefab', '.meta', '.sav'))]
cm = []
if os.path.isfile(os.path.join(REP, 'check-modes.json')):
    cm = [k for k, v in json.load(open(os.path.join(REP, 'check-modes.json'), encoding='utf-8'))['modes'].items() if not v['ok']]
check('flagsNoEngineContent', not fl and not eng and not cm, flags=fl, engineFiles=eng[:5], checkerModesFailed=cm)

# 23 negative examples: broken inputs must be caught by the same validators
NEG = {}
d2 = {k: DES[k].copy() for k in DES.files}; d2['yaw_V'][0, 2] += 0.5
NEG['vertexMovedFromDesign'] = bool(design_mismatch(d2))
bad_parts = copy.deepcopy(ALLP); sh = bad_parts['arm'][0]; sh.F = [tuple(f[::-1]) for f in sh.F]
NEG['shellTurnedInsideOut'] = bool(mesh_problems({'arm': bad_parts['arm']}))
bad_parts = copy.deepcopy(ALLP); sh = bad_parts['carrier'][0]; sh.F = sh.F[1:]
NEG['openShell'] = bool(mesh_problems({'carrier': bad_parts['carrier']}))
a2 = copy.deepcopy(ASM); a2['parts'][2]['translationCm'][2] += 1.0
NEG['assemblyOffsetChanged'] = bool(assembly_problems(a2))
j2 = copy.deepcopy(JNT); j2['joints'][0]['axis'] = [0.0, 0.0, -1.0]
NEG['yawAxisFlipped'] = bool(joints_problems(j2))
NEG['stowJump'] = bool(stow_problems(lambda s_, aim: dict(D.stow_joints(s_, aim), arm=90.0 if s_ > 0.5 else 0.0)))
NEG['stowPathDependent'] = bool(stow_problems(lambda s_, aim, _c=[0]: (_c.__setitem__(0, _c[0] + 1), dict(D.stow_joints(s_, aim), yaw=D.stow_joints(s_, aim)['yaw'] + 1e-3 * (_c[0] % 3)))[1]))
m2 = copy.deepcopy(MKR); m2['markers']['muzzle_l']['localPositionCm'][0] -= 2.0
NEG['muzzleMoved'] = bool(marker_problems(m2))
mo2 = copy.deepcopy(MOT); mo2['sites']['T1']['overlapCount'] = 1
NEG['overlapReported'] = bool(motion_problems(mo2))
mo3 = copy.deepcopy(MOT); mo3['sites']['T2']['byLabel']['A2']['barrels']['aimCellLowerBoundCm'] = -0.1
NEG['negativeBound'] = bool(motion_problems(mo3))
try:                                                                       # turret base pushed 5 cm into the roof must collide
    o = np.array(SITES['T1']['originUeCm']); BT = np.vstack([s_.V[D.tris_of(s_.F)] for s_ in ALLP['base_T1']]); BU = (BT.reshape(-1, 3) * UE + o - [0, 0, 5.0]).reshape(-1, 3, 3)
    NEG['plinthSunkIntoRoof'] = G.soup(BU, ship.cur, 1.0)['overlaps'] > 0
except Exception as ex:
    NEG['plinthSunkIntoRoof'] = False
check('negativeExamples', all(NEG.values()), caught=NEG)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    os.makedirs(REP, exist_ok=True)
    json.dump(out, open(os.path.join(REP, 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
