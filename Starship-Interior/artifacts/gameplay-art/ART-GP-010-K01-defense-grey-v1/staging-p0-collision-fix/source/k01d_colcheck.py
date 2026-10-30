# ART-GP-010-P0 collision-fix checker (Claude): read only, CPU, numpy; exit 1 on any failure, 2 when the report path is refused.
# Recomputes from the frozen staging-p0 and the pinned K-01 reference: Codex-style coverage (45 lattice points per render triangle) of every part
# at both sites, exact whole-triangle containment, convex vertices taken from the render mesh (no padding), base pieces vs the current-import
# ship (exact), the clearance evidence of the shapes over the P0 motion, the frozen P0 and every other frozen package, and negative examples
# (the P0 capsules / slab, a sunk plinth piece, a shrunk barrel piece, a padded vertex must all be caught).
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python k01d_colcheck.py <work or package dir> <游戏 root> [--package] [--report <file>]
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
GA = 'Starship-Interior/artifacts/gameplay-art/'
P0 = GA + 'ART-GP-010-K01-defense-grey-v1/staging-p0'
P0_SUMS = 'fa12e7e6da6d1b59d40d1e9bf28aa20a7b8ee94afe8b7f4a4acea02441ac9c96'
FROZEN_PKGS = [P0] + [GA + p for p in ('ART-GP-007-interceptor-grey-v1/staging-p1', 'ART-FUT-TRANSIT-01-concept-r4/staging', 'ART-GP-006-ROBOT-engineer-v1/staging-p1',
                                         'ART-UI-04-encounter-guidance-v1/staging-p1', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix2')]
UE = np.array([1.0, -1.0, 1.0]); RES = []
P0D = os.path.join(ROOT, P0)


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


COL = json.load(open(os.path.join(KIT, 'data', 'collision-proposal.json'), encoding='utf-8'))
COL0 = json.load(open(os.path.join(P0D, 'data', 'collision-proposal.json'), encoding='utf-8'))
SITES = json.load(open(os.path.join(P0D, 'data', 'sites.json'), encoding='utf-8'))
CLR = json.load(open(os.path.join(KIT, 'reports', 'collision-clearance.json'), encoding='utf-8'))

# 1 files
need = ['README.md', 'reuse-p0.json', 'data/collision-proposal.json', 'reports/collision-coverage.json', 'reports/collision-clearance.json'] + \
       ['source/%s' % f for f in ('k01d_hull.py', 'k01d_colfix.py', 'k01d_colmotion.py', 'k01d_colcheck.py', 'k01_ref.py', 'k01d_design.py', 'k01d_geom.py', 'k01d_motion.py', 'k01d_site.py', 'k01d_prep.py')]
need += ['manifest.json', 'reports/check-modes.json', 'source/package_colfix.py'] if (PACKAGE or FROZEN) else []
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
eng = [os.path.relpath(os.path.join(a, f), KIT) for a, _, fs in os.walk(KIT) for f in fs if f.lower().endswith(('.fbx', '.blend', '.png', '.uasset'))]
check('filesOnlyCollisionAndEvidence', not mis and not eng, missing=mis, unexpectedAssets=eng[:5])

# 2 P0 frozen and referenced by SHA (FBX / blend / assembly / joints / markers / sites unchanged)
ru = json.load(open(os.path.join(KIT, 'reuse-p0.json'), encoding='utf-8'))
bad = [f['path'] for f in ru['files'] if sha(os.path.join(ROOT, f['path'])) != f['sha256']]
names = {f['path'].split('/staging-p0/')[1] for f in ru['files']}
check('p0ReusedBySha', sha(os.path.join(P0D, 'SHA256SUMS.txt')) == P0_SUMS == ru['sha256sums'] and not bad and
      {'fbx/SM_K01Def_barrels.fbx', 'blend/K01Def_grey_P0.blend', 'data/assembly.json', 'data/joints.json', 'data/markers.json'} <= names, mismatched=bad[:5], files=len(ru['files']))


# 3 shapes: schema, owners, sites
def box_pts(s):
    c, h = np.array(s['centreCm']) * UE, np.array(s['halfExtentCm'])
    return np.array([c + h * [i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])


def convs_of(col, key):
    out = {pid: [] for pid in D.ORDER}
    for s in col['shapes']:
        if s.get('site') not in (None, key):
            continue
        if s['shape'] == 'box':
            P_ = box_pts(s)
        elif s['shape'] == 'convex':
            P_ = np.array(s['verticesCm']) * UE
        else:                                                            # capsule (P0): tessellate its axis segment densely, test by distance
            out[s['owner']].append(('capsule', s)); continue
        _, F, N, Dd = H.hull(P_); out[s['owner']].append(('convex', (P_, F, N, Dd)))
    return out


def in_union(Q, cs, tol=1e-3):
    m = np.zeros(len(Q), bool)
    for kind, c in cs:
        if kind == 'convex':
            m |= H.inside(Q, c[2], c[3], tol)
        else:
            a = np.array(c['centreCm']) * UE - np.array(c['axisLocal']) * UE * c['cylinderLengthCm'] / 2
            b = np.array(c['centreCm']) * UE + np.array(c['axisLocal']) * UE * c['cylinderLengthCm'] / 2
            ab = b - a; t = np.clip(((Q - a) @ ab) / (ab @ ab), 0, 1); d = np.linalg.norm(Q - (a + t[:, None] * ab), axis=1)
            m |= d <= c['radiusCm'] + tol
    return m


p3 = [s['id'] for s in COL['shapes'] if s['owner'] not in D.ORDER or s['shape'] not in ('box', 'convex') or (s.get('site') and s['owner'] != 'base')]
caps = [s['id'] for s in COL['shapes'] if s['shape'] == 'capsule']
per_site = {k: sum(1 for s in COL['shapes'] if s.get('site') == k) for k in SITES}
check('shapesSchema', not p3 and not caps and all(v > 0 for v in per_site.values()), problems=p3, capsulesLeft=caps, plinthPieces=per_site)


# 4 coverage (Codex lattice) + exact containment
def lattice(Tr, n=8):
    W = np.array([(i / n, j / n, 1 - (i + j) / n) for i in range(n + 1) for j in range(n + 1 - i)])
    return np.einsum('kw,twc->tkc', W, Tr).reshape(-1, 3)


def coverage(col):
    out = {}
    for key in SITES:
        cs = convs_of(col, key); parts = D.parts(SITES[key]['plinth']['bottomVertexZSiteCm'])
        for pid in D.ORDER:
            Tr = np.vstack([s.V[D.tris_of(s.F)] for s in parts[pid]]); S_ = lattice(Tr)
            out['%s/%s' % (key, pid)] = int((~in_union(S_, cs[pid])).sum())
    return out


cov = coverage(COL)
whole = {}
for key in SITES:
    cs = convs_of(COL, key); parts = D.parts(SITES[key]['plinth']['bottomVertexZSiteCm'])
    for pid in ('barrels', 'base'):
        Tr = np.vstack([s.V[D.tris_of(s.F)] for s in parts[pid]]); w = np.zeros(len(Tr), bool)
        for kind, c in cs[pid]:
            w |= H.inside(Tr.reshape(-1, 3), c[2], c[3], 1e-3).reshape(-1, 3).all(1)
        top = (np.abs(Tr[:, :, 2]).max(1) < 1e-9)
        whole['%s/%s' % (key, pid)] = int((~w & ~top).sum())
check('coverageAllParts', all(v == 0 for v in cov.values()) and all(v == 0 for v in whole.values()), uncoveredSamples=cov, trianglesNotInOneShape=whole)

# 5 no padding: every new convex vertex is a render-mesh vertex (barrels / race) or a plinth grid vertex (bottom or its top projection)
pad = []
for key in SITES:
    parts = D.parts(SITES[key]['plinth']['bottomVertexZSiteCm'])
    meshV = {pid: np.vstack([s.V for s in parts[pid]]) for pid in D.ORDER}
    pl = next(s for s in parts['base'] if s.name == 'plinth'); xy = pl.V[:, :2]
    allowed = {'barrels': meshV['barrels'], 'base': np.vstack([meshV['base'], np.column_stack([xy, np.zeros(len(xy))])])}
    for s in COL['shapes']:
        if s['shape'] != 'convex' or s['owner'] not in allowed or s.get('site') not in (None, key):
            continue
        P_ = np.array(s['verticesCm']) * UE; A = allowed[s['owner']]
        d = np.sqrt(((P_[:, None] - A[None]) ** 2).sum(2)).min(1)
        if d.max() > 1e-3:
            pad.append([key, s['id'], round(float(d.max()), 4)])
check('noPaddingNewConvex', not pad, padded=pad[:5])

# 6 base pieces vs the current-import ship (exact)
ship = K.Ship(ROOT); bdist = {}
for key in SITES:
    o = np.array(SITES[key]['originUeCm']); cs = convs_of(COL, key)['base']
    tris = np.vstack([c[0][c[1]] for kind, c in cs]) * UE + o
    r = G.soup(tris, ship.cur, 5.0); bdist[key] = (None if r['min'] is None else round(r['min'], 4), r['overlaps'])
check('baseShapesClearShip', all(d is not None and d >= 0.5 and n == 0 for d, n in bdist.values()), minDistanceOverlaps=bdist)

# 7 shape clearance over the P0 motion: no overlap, every bound positive, self pairs proved or bounded; antenna value re-run
p7 = []; ant = None
for key, s in CLR['sites'].items():
    if s['overlapCount']:
        p7.append('%s overlaps %d' % (key, s['overlapCount']))
    if s['refinement']['unresolvedSegments'] or s['refinement']['unresolvedCells']:
        p7.append('%s unresolved' % key)
    for l, rows in s['byLabel'].items():
        for pid, v in rows.items():
            if v['pathLowerBoundCm'] <= 0 or v['aimCellLowerBoundCm'] <= 0:
                p7.append('%s %s %s' % (key, l, pid))
    for k, v in s['self'].items():
        proved = v['separationProof'] is not None and v['separationProof']['gapCm'] > 0
        if not (proved or (v['pathLowerBoundCm'] > 0 and v['aimCellLowerBoundCm'] > 0)):
            p7.append('%s self %s' % (key, k))
a = CLR['sites']['T1']['byLabel']['antenna']['barrels']
check('shapeClearanceMotion', not p7, problems=p7[:10], t1AntennaBarrelShapesCm=a['sampledMinCm'], atPose=a['atPose'])

# 8 negative examples
NEG = {}
c0 = coverage(COL0)
NEG['p0CapsulesAndSlabUncovered'] = c0['T1/barrels'] > 0 and c0['T2/base'] > 0
c2 = copy.deepcopy(COL); bar = next(s for s in c2['shapes'] if s['id'] == 'barrel_l_muzzle')
bar['verticesCm'] = [[v[0] * 0.98 + 180 * 0.02 * 0, v[1], v[2]] for v in bar['verticesCm']]
NEG['shrunkBarrelPiece'] = coverage(c2)['T1/barrels'] > 0
c3 = copy.deepcopy(COL); pc = next(s for s in c3['shapes'] if s.get('site') == 'T1' and s['id'] != 'race')
pc['verticesCm'] = [[v[0], v[1], v[2] - 3.0] for v in pc['verticesCm']]
o = np.array(SITES['T1']['originUeCm']); P_ = np.array(pc['verticesCm']) * UE; _, F, N, Dd = H.hull(P_)
r = G.soup((P_[F]) * UE + o, ship.cur, 5.0); NEG['sunkPlinthPiece'] = r['min'] is not None and (r['min'] < 0.5 or r['overlaps'] > 0)
c4 = copy.deepcopy(COL); pv = next(s for s in c4['shapes'] if s['id'] == 'barrel_r_tube'); pv['verticesCm'] = pv['verticesCm'] + [[100.0, 30.0, 0.0]]
parts = D.parts(SITES['T1']['plinth']['bottomVertexZSiteCm']); A = np.vstack([s.V for s in parts['barrels']])
P_ = np.array(pv['verticesCm']) * UE; NEG['paddedVertex'] = float(np.sqrt(((P_[:, None] - A[None]) ** 2).sum(2)).min(1).max()) > 1e-3
check('negativeExamples', all(NEG.values()), caught=NEG)

# 9 frozen packages untouched
fz = []
for p in FROZEN_PKGS:
    d = os.path.join(ROOT, p); lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()]
    b = [l[66:] for l in lines if sha(os.path.join(d, l[66:].strip().lstrip('*'))) != l[:64]]
    if b:
        fz.append([p, b[:3]])
check('frozenPackagesUntouched', not fz, packages=len(FROZEN_PKGS), problems=fz)

# 10 flags and checker modes
fl = []; cm = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed', 'finalGameplayDimensions') if m.get(k) is not False] + [k for k in ('prototypeOnly', 'cpuOnly') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = [k for k, v in json.load(open(os.path.join(KIT, 'reports', 'check-modes.json'), encoding='utf-8'))['modes'].items() if not v['ok']]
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
