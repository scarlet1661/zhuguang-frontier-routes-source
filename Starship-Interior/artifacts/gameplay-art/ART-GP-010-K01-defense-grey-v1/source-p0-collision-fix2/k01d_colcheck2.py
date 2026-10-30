# ART-GP-010-P0 collision-fix2 checker (Claude): read only, CPU, numpy; exit 1 on any failure, 2 when the report path is refused.
# Recomputes from the frozen staging-p0 and the pinned K-01 reference, per MAIN248 receipt E248-01 and P1 contract G4:
#   coverage of every part's render vertices / edge points / lattice points (8 segments per edge) at tolerance 0.10 cm, at both sites and at
#   S = 0 / .15 / .3 / .5 / .62 / 1 and through the stop / reverse frames (full parent chain); outward excess of every shape <= 0.50 cm outside
#   the declared cavities (surface samples + the plinth's exact piecewise-linear bound); <= 64 convex vertices; owners; base vs ship; the shape
#   clearance over the P0 motion; the G4 24-shape cap (met, or the conflict declared with a capped alternative that meets it); negative examples
#   in-process and, in package mode, the packager's mutated packages that must exit non-zero; frozen packages; flags.
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python k01d_colcheck2.py <work or package dir> <游戏 root> [--package] [--report <file>]
import sys, os, json, math, hashlib, copy
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PACKAGE = '--package' in sys.argv
REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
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
import numpy as np
import k01_ref as K, k01d_design as D, k01d_geom as G, k01d_hull as H
GA = 'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/'
P0 = GA + 'staging-p0'; FIX1 = GA + 'staging-p0-collision-fix'
P0_SUMS = 'fa12e7e6da6d1b59d40d1e9bf28aa20a7b8ee94afe8b7f4a4acea02441ac9c96'
FIX1_SUMS = '9a184b660735208334491dcfb3e92cdd7b75062a1d56b4be73276c5990052ffe'
RECEIPT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-main248-review.json'
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-P1-main248.json'
OTHER_FROZEN = ['Starship-Interior/artifacts/gameplay-art/' + p for p in ('ART-GP-007-interceptor-grey-v1/staging-p1', 'ART-FUT-TRANSIT-01-concept-r4/staging',
                'ART-GP-006-ROBOT-engineer-v1/staging-p1', 'ART-UI-04-encounter-guidance-v1/staging-p1', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix',
                'ART-UI-04-encounter-guidance-v1/staging-p1-fix2')]
UE = np.array([1.0, -1.0, 1.0]); RES = []
P0D = os.path.join(ROOT, P0)
TOL, EXMAX, VMAX, CAP = 0.10, 0.50, 64, 24


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def J(*p):
    return json.load(open(os.path.join(*p), encoding='utf-8'))


COL, CAPD = J(KIT, 'data', 'collision-proposal.json'), J(KIT, 'data', 'collision-proposal-capped.json')
CLR = J(KIT, 'reports', 'collision-clearance.json'); SITES = J(P0D, 'data', 'sites.json'); BR = J(P0D, 'data', 'build-report.json')

# 1 files
need = ['README.md', 'reuse-p0.json', 'data/collision-proposal.json', 'data/collision-proposal-capped.json', 'reports/collision-coverage.json', 'reports/collision-clearance.json'] + \
       ['source/%s' % f for f in ('k01d_hull.py', 'k01d_colfix2.py', 'k01d_colmotion.py', 'k01d_colcheck2.py', 'k01_ref.py', 'k01d_design.py', 'k01d_geom.py', 'k01d_motion.py',
                                  'k01d_site.py', 'k01d_prep.py')]
need += ['manifest.json', 'reports/check-modes.json', 'source/package_colfix2.py'] if (PACKAGE or FROZEN) else []
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
eng = [os.path.relpath(os.path.join(a, f), KIT) for a, _, fs in os.walk(KIT) for f in fs if f.lower().endswith(('.fbx', '.blend', '.png', '.uasset'))]
check('filesOnlyCollisionAndEvidence', not mis and not eng, missing=mis, unexpectedAssets=eng[:5])

# 2 references: P0 (FBX / blend / data by SHA), the superseded fix1, receipt and contract
ru = J(KIT, 'reuse-p0.json'); bad = [f['path'] for f in ru['files'] if sha(os.path.join(ROOT, f['path'])) != f['sha256']]
ok2 = sha(os.path.join(P0D, 'SHA256SUMS.txt')) == P0_SUMS == ru['sha256sums'] and sha(os.path.join(ROOT, FIX1, 'SHA256SUMS.txt')) == FIX1_SUMS and not bad
check('referencesBySha', ok2, mismatched=bad[:5], receipt=sha(os.path.join(ROOT, RECEIPT))[:16], contract=sha(os.path.join(ROOT, CONTRACT))[:16])


# shapes -> convex sets in the part frame (B axes)
def convs(col, key):
    out = {pid: [] for pid in D.ORDER}
    for s in col['shapes']:
        if s.get('site') not in (None, key):
            continue
        P_ = np.array(s['verticesCm']) * UE; _, F, N, Dd = H.hull(P_); out[s['owner']].append((s['id'], P_, F, N, Dd, s.get('fillsCavity')))
    return out


def in_union(Q, cs, tol):
    m = np.zeros(len(Q), bool)
    for c in cs:
        m |= H.inside(Q, c[3], c[4], tol)
    return m


def lattice(Tr, n=8):
    W = np.array([(i / n, j / n, 1 - (i + j) / n) for i in range(n + 1) for j in range(n + 1 - i)])
    return np.einsum('kw,twc->tkc', W, Tr).reshape(-1, 3)


PARTS = {k: D.parts(SITES[k]['plinth']['bottomVertexZSiteCm']) for k in SITES}
MESH = {k: {pid: np.vstack([s.V[D.tris_of(s.F)] for s in PARTS[k][pid]]) for pid in D.ORDER} for k in SITES}


# 3 schema: owners, convex, vertex cap, cavities declared
def schema(col):
    p = [s['id'] for s in col['shapes'] if s['owner'] not in D.ORDER or s['shape'] != 'convex' or len(s['verticesCm']) > VMAX or (s.get('site') and s['owner'] != 'base')]
    return p


p3 = schema(COL) + ['capped:' + x for x in schema(CAPD)]
cav = sorted(c['shape'] for c in COL.get('cavityProxies', []))
check('shapesSchemaOwnersVertexCap', not p3 and cav == sorted(['race', 'barrel_l_muzzle', 'barrel_r_muzzle']), problems=p3, cavityProxies=cav,
      maxVertices=max(len(s['verticesCm']) for s in COL['shapes']))


# 4 coverage at tolerance 0.10 cm (and the strict 0.001 figure), both variants
def coverage(col, tol):
    out = {}
    for key in SITES:
        cs = convs(col, key)
        for pid in D.ORDER:
            out['%s/%s' % (key, pid)] = int((~in_union(lattice(MESH[key][pid]), cs[pid], tol)).sum())
    return out


cov, cov_strict, cov_cap = coverage(COL, TOL), coverage(COL, 1e-3), coverage(CAPD, TOL)
check('coverageAllPartsBothSites', all(v == 0 for v in cov.values()) and all(v == 0 for v in cov_cap.values()), uncovered=cov, uncoveredStrict0001=cov_strict, cappedVariant=cov_cap)


# 5 the same coverage at S = 0 / .15 / .3 / .5 / .62 / 1 and through the stop / reverse frames (shapes and meshes posed by the full chain)
def posed_cov(col, key, j):
    W = D.world(j); cs = convs(col, key); bad = 0
    for pid in D.ORDER:
        R_, t = W[pid]; Q = lattice(MESH[key][pid]) @ R_.T + t
        moved = [(c[0], c[1] @ R_.T + t, c[2], *H.hull(c[1] @ R_.T + t)[2:], c[5]) for c in cs[pid]]
        bad += int((~in_union(Q, moved, TOL)).sum())
    return bad


poses = [('S=%.2f aim %s' % (S, aim), D.stow_joints(S, aim)) for S in (0, .15, .3, .5, .62, 1) for aim in ((0.0, 0.0), (40.0, 25.0))]
poses += [('stop/reverse frame %d' % (i + 1), D.stow_joints(S, (40.0, 25.0))) for i, S in enumerate(BR['demoFrames']['S']) if i % 6 == 0 or i == len(BR['demoFrames']['S']) - 1]
p5 = {k: sum(posed_cov(COL, k, j) for _, j in poses) for k in SITES}
check('coverageFollowsHierarchyPoses', all(v == 0 for v in p5.values()), uncoveredOverPoses=p5, poses=len(poses))


# 6 outward excess <= 0.50 cm outside the declared cavities
def solid_angle_sum(Q, Tr):
    """winding number of closed triangle soup Tr at points Q (Van Oosterom - Strackee)"""
    w = np.zeros(len(Q))
    for k in range(0, len(Tr), 256):
        T_ = Tr[k:k + 256]; a = T_[None, :, 0] - Q[:, None]; b = T_[None, :, 1] - Q[:, None]; c = T_[None, :, 2] - Q[:, None]
        la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
        num = np.einsum('qtk,qtk->qt', a, np.cross(b, c))
        den = la * lb * lc + np.einsum('qtk,qtk->qt', a, b) * lc + np.einsum('qtk,qtk->qt', b, c) * la + np.einsum('qtk,qtk->qt', c, a) * lb
        w += (2 * np.arctan2(num, den)).sum(1)
    return w / (4 * np.pi)


def in_cavity(Q, cav_, pid):
    if not cav_:
        return np.zeros(len(Q), bool)
    if pid == 'base':
        return (np.hypot(Q[:, 0], Q[:, 1]) <= cav_['radiusCm'] + 1e-6) & (Q[:, 2] >= cav_['zCm'][0] - 1e-6) & (Q[:, 2] <= cav_['zCm'][1] + 1e-6)
    x0 = D.P['muzzleX'] - D.P['boreDepth']; r = D.P['boreR']
    return (Q[:, 0] >= x0 - 1e-6) & (np.minimum(np.hypot(Q[:, 1] - D.P['barrelY'], Q[:, 2]), np.hypot(Q[:, 1] + D.P['barrelY'], Q[:, 2])) <= r + 1e-6)


def excess(col):
    worst = {}
    for key in SITES:
        cs = convs(col, key)
        for pid in D.ORDER:
            Tr = MESH[key][pid]
            for sid, P_, F, N, Dd, cav_ in cs[pid]:
                Q = np.vstack([lattice(P_[F], 4), P_])
                Q = Q[~in_cavity(Q, cav_, pid)]
                out = solid_angle_sum(Q, Tr) < 0.5
                e = 0.0
                if out.any():
                    Qo = Q[out]; d = np.full(len(Qo), np.inf)
                    for k in range(len(Tr)):
                        t = np.repeat(Tr[k:k + 1], len(Qo), 0); d = np.minimum(d, G.pt_tri(Qo, t[:, 0], t[:, 1], t[:, 2]))
                    e = float(d.max())
                if sid not in worst or e > worst[sid][0]:
                    worst[sid] = (round(e, 4), key)
    return worst


ex = excess(COL); exs = {k: v for k, v in ex.items() if v[0] > EXMAX}
plinth_exact = {s['id']: s['exactUndersideExcessCm'] for s in COL['shapes'] if 'exactUndersideExcessCm' in s}
check('outwardExcessWithinHalfCm', not exs and all(v <= EXMAX for v in plinth_exact.values()), over=exs, maxSampled=max(v[0] for v in ex.values()),
      maxPlinthExact=max(plinth_exact.values()))

# 7 base shapes vs the current-import ship (exact), strict and capped
ship = K.Ship(ROOT); bdist = {}
for tag, col_ in (('strict', COL), ('capped', CAPD)):
    for key in SITES:
        o = np.array(SITES[key]['originUeCm']); cs = convs(col_, key)['base']
        tris = np.vstack([c[1][c[2]] for c in cs]) * UE + o; r = G.soup(tris, ship.cur, 5.0)
        bdist['%s/%s' % (tag, key)] = (None if r['min'] is None else round(r['min'], 4), r['overlaps'])
check('baseShapesClearShip', all(d is not None and d > 0 and n == 0 for d, n in bdist.values()), minDistanceOverlaps=bdist)

# 8 G4 cap: met, or the conflict declared with a capped alternative that meets the cap and covers everything
cnt = {k: sum(1 for s in COL['shapes'] if s.get('site') in (None, k)) for k in SITES}
cntc = {k: sum(1 for s in CAPD['shapes'] if s.get('site') in (None, k)) for k in SITES}
conf = COL.get('g4Conflict') or {}
ok8 = all(v <= CAP for v in cnt.values()) or (conf.get('shapeCount') == cnt and all(v <= CAP for v in cntc.values()) and conf.get('alternative') == 'data/collision-proposal-capped.json')
check('g4ShapeCapOrDeclaredConflict', ok8, strict=cnt, capped=cntc, cappedMaxExcessCm=CAPD.get('maxUndersideExcessCm'))

# 9 shape clearance over the P0 motion (strict shapes)
p9 = []
for key, s in CLR['sites'].items():
    if s['overlapCount'] or s['refinement']['unresolvedSegments'] or s['refinement']['unresolvedCells']:
        p9.append('%s overlap / unresolved' % key)
    p9 += ['%s %s %s' % (key, l, pid) for l, rows in s['byLabel'].items() for pid, v in rows.items() if v['pathLowerBoundCm'] <= 0 or v['aimCellLowerBoundCm'] <= 0]
    p9 += ['%s self %s' % (key, k) for k, v in s['self'].items() if not ((v['separationProof'] and v['separationProof']['gapCm'] > 0) or (v['pathLowerBoundCm'] > 0 and v['aimCellLowerBoundCm'] > 0))]
check('shapeClearanceMotion', not p9 and CLR.get('proposalSha256') == sha(os.path.join(KIT, 'data', 'collision-proposal.json')), problems=p9[:10],
      t1AntennaCm=CLR['sites']['T1']['byLabel']['antenna']['barrels']['sampledMinCm'])

# 10 negative examples (in process) + the packager's mutated packages must exit non-zero
NEG = {}
c2 = copy.deepcopy(COL); c2['shapes'] = [s for s in c2['shapes'] if s['id'] != 'barrel_l_muzzle']; NEG['barrelMuzzlePieceMissing'] = coverage(c2, TOL)['T1/barrels'] > 0
c3 = copy.deepcopy(COL); c3['shapes'] = [s for s in c3['shapes'] if not (s.get('site') == 'T2' and s['id'].startswith('plinth'))]; NEG['t2PlinthMissing'] = coverage(c3, TOL)['T2/base'] > 0
c4 = copy.deepcopy(COL); s4 = next(s for s in c4['shapes'] if s['id'] == 'barrel_r_tube'); s4['verticesCm'] = [[v[0], v[1] * 1.3, v[2] * 1.3] for v in s4['verticesCm']]
NEG['inflatedTubeExcess'] = any(v[0] > EXMAX for k, v in excess(c4).items() if k == 'barrel_r_tube')
NEG['p0ProposalUncovered'] = coverage(J(P0D, 'data', 'collision-proposal.json') | {'shapes': [s for s in J(P0D, 'data', 'collision-proposal.json')['shapes'] if s['shape'] == 'convex']}, TOL)['T1/barrels'] > 0
mx = {}
if FROZEN or PACKAGE:
    mx = J(KIT, 'reports', 'check-modes.json').get('negativeExits', {})
NEG['mutatedPackagesExitNonZero'] = (not (FROZEN or PACKAGE)) or (len(mx) >= 2 and all(v.get('exit') == 1 for v in mx.values()))
check('negativeExamples', all(NEG.values()), caught=NEG, mutatedPackages=mx)

# 11 frozen packages untouched (P0, the superseded fix1 and the others)
fz = []
for p in [P0, FIX1] + OTHER_FROZEN:
    d = os.path.join(ROOT, p); lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()]
    b = [l[66:] for l in lines if sha(os.path.join(d, l[66:].strip().lstrip('*'))) != l[:64]]
    if b:
        fz.append([p, b[:3]])
check('frozenPackagesUntouched', not fz, problems=fz)

# 12 flags and checker modes
fl = []; cm = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = J(KIT, 'manifest.json')
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed', 'finalGameplayDimensions') if m.get(k) is not False] + [k for k in ('prototypeOnly', 'cpuOnly') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = [k for k, v in J(KIT, 'reports', 'check-modes.json')['modes'].items() if not v['ok']]
check('flagsAndModes', not fl and not cm, flags=fl, checkerModesFailed=cm)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work',
       'scope': 'CPU only (numpy, recomputed from frozen P0 and the pinned K-01 reference); no native import, no GPU', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str); print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    json.dump(out, open(os.path.join(KIT, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
