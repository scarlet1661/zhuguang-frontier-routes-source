# ART-GP-006-ROBOT P0-fold checks (CPU, read only, no Blender). Exit 1 if any check fails, 2 if the report path is refused.
# Raw binary FBX in float64 (fbx_raw.py, the reader of Codex-compatible checks): skeletal FBX units / bones / root / materials / budget,
# rigid single-bone weights, degenerate and micro faces (|(P1-P2)x(P0-P2)|^2 < 1e-8 in UE cm float32 reproduces the native drop; every face
# >= 0.01 mm^2), horizontal coplanar overlaps > 1 mm^2; split-parts FBX equal to the skeletal mesh bone by bone (pivots + local vertices);
# fold envelope (parked_folded <= 120 cm target, no overshoot, no frame-to-frame height jump, opening / pipe-clamp references); capsule
# distance diagnostic recomputed from the FBX (E234-01, not a containment claim); rigid-mechanism frames; signed joints and wheel no-slip
# with a wrong-sign counter-example (E234-02); wheel contact and drive constants; reused sources by SHA-256; frozen packages untouched
# (P0 included); nine in-memory negative tests; files and flags.
# Report policy (same as the UI packages): a frozen package (SHA256SUMS.txt present) or --package prints to stdout only; --report must resolve
# outside the checked package and outside every frozen package, otherwise exit 2 and nothing is written. A work dir writes reports/check.json.
# Usage: python r006_check.py <package dir> <游戏 root> [--package] [--report <file outside any package>]
import sys, os, json, hashlib, math, collections
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, os.path.join(KIT, 'source'))
import numpy as np
import fbx_raw as FR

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


if REPORT:
    fa = frozen_ancestor(REPORT)
    if inside(REPORT, KIT) or fa:
        print('REPORT REFUSED: %s resolves inside %s' % (REPORT, KIT if inside(REPORT, KIT) else fa))
        sys.exit(2)
GA = 'Starship-Interior/artifacts/gameplay-art/'
FROZEN_PKGS = [GA + 'ART-GP-006-NPC-engineer-v1/' + s for s in ('staging-p1', 'staging-p1-r2', 'staging-p1-r3')] + \
              [GA + 'ART-GP-007-interceptor-grey-v1/staging-p1', GA + 'ART-GP-007-interceptor-grey-v1/staging-p1-notes', GA + 'ART-GP-007-interceptor-visual-v1/staging-p2',
               GA + 'ART-GP-008-combat-feedback-v1/staging-p1'] + \
              [GA + 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/' + s for s in ('staging-p1', 'staging-p2', 'staging-p2-grey', 'staging-p3', 'staging-p3-grey', 'staging-p4', 'staging-p4-grey')] + \
              [GA + 'ART-UI-01-interface-rebuild-v1/' + s for s in ('staging-b1', 'staging-b2', 'staging-b3')] + \
              [GA + 'ART-UI-02-repair-guidance-proposal/staging-p0', GA + 'ART-UI-02-repair-crew-v1/staging-p1', GA + 'ART-UI-02-repair-crew-v1/staging-p2',
               GA + 'ART-UI-03-flight-guidance-proposal/staging-p0', GA + 'ART-UI-03-flight-guidance-v1/staging-p1', GA + 'ART-GP-006-ROBOT-engineer-v1/staging-p0']
RIG = json.load(open(os.path.join(KIT, 'reports', 'rig.json'), encoding='utf-8'))
BONES = [b['bone'] for b in RIG['bones']]
LIMITS = {'openingWidthCm': 180.0, 'pipeClampsCm': 229.3, 'lod0Triangles': 24000, 'materialSlots': 2, 'lowestCm': -0.05, 'foldTargetCm': 120.0,
          'foldMaxStepCm': 2.5, 'noSlipCmS': 0.05, 'wrongSignMinCmS': 10.0}
SK = os.path.join(KIT, 'fbx', 'SK_RobotA_Greybox.fbx'); SM = os.path.join(KIT, 'fbx', 'SM_RobotA_Parts.fbx')
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]))


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def nm(m):
    return m[1][1].split(b'\x00')[0].decode()


def load_fbx(path):
    top = FR.parse_fbx(path); objs = FR.find(top, 'Objects')[0][2]
    gs = FR.props70(FR.find(top, 'GlobalSettings')[0])
    models = {nm(m): m for m in FR.find(objs, 'Model')}
    conns = [c[1] for c in FR.find(FR.find(top, 'Connections')[0][2], 'C')]
    return top, objs, gs, models, conns


def skeletal(path):
    top, objs, gs, models, conns = load_fbx(path)
    mesh = FR.model_mesh(path, 'SK_RobotA_Greybox')
    clusters = {}
    for d in FR.find(objs, 'Deformer'):
        if d[1][2].split(b'\x00')[0] == b'Cluster':
            idx = FR.find(d[2], 'Indexes'); w = FR.find(d[2], 'Weights')
            clusters[d[1][0]] = (idx[0][1][0] if idx else [], w[0][1][0] if w else [])
    mid = {m[1][0]: n for n, m in models.items()}
    cl_bone = {c[2]: mid[c[1]] for c in conns if c[1] in mid and c[2] in clusters}      # bone model -> cluster
    return gs, models, mesh, {cl_bone.get(k, '?'): v for k, v in clusters.items()}


def tris_of(mesh):
    V = np.array(mesh['vertices'], dtype=np.float64)
    T = [(p[0], p[i], p[i + 1]) for p in mesh['polygons'] for i in range(1, len(p) - 1)]
    return V, np.array(T, dtype=np.int64)


def micro_faces(V, T):
    v32 = V.astype(np.float32).astype(np.float64)
    p0, p1, p2 = v32[T[:, 0]], v32[T[:, 1]], v32[T[:, 2]]
    cr = np.cross(p1 - p2, p0 - p2); c2 = (cr ** 2).sum(1)
    area_mm2 = np.sqrt(c2) / 2 * 100.0                                   # cm^2 -> mm^2
    return {'dropRule': int((c2 < 1e-8).sum()), 'below0.01mm2': int((area_mm2 < 0.01).sum()), 'minAreaMm2': round(float(area_mm2.min()), 5)}


def coplanar(V, T, min_mm2=1.0):
    def area(p): return .5 * abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) if len(p) > 2 else 0.0
    def ccw(t): return t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else (t[0], t[2], t[1])
    def clip(s, c):                                                      # coplanar_raw.py (MAIN-161), convex clipping in float64
        for i in range(3):
            a, q = c[i], c[(i + 1) % 3]; inp, s = s, []
            if not inp: break
            side = lambda p: (q[0] - a[0]) * (p[1] - a[1]) - (q[1] - a[1]) * (p[0] - a[0])
            for j in range(len(inp)):
                p, r = inp[j], inp[(j + 1) % len(inp)]; sp, sr = side(p), side(r)
                if sr >= 0:
                    if sp < 0: t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
                    s.append(r)
                elif sp >= 0: t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
        return s
    H = []
    for k, t in enumerate(T):
        z = V[t, 2]
        if z.max() - z.min() <= 1e-4:                                    # 1e-6 m in cm
            H.append((k, ccw(tuple((float(V[i, 0]), float(V[i, 1])) for i in t)), float(z.mean())))
    H.sort(key=lambda h: h[2]); hits = []
    for i in range(len(H)):
        for j in range(i + 1, len(H)):
            a, b = H[i], H[j]
            if b[2] - a[2] > 1e-4: break
            A_, B_ = a[1], b[1]
            if max(p[0] for p in A_) <= min(p[0] for p in B_) or max(p[0] for p in B_) <= min(p[0] for p in A_): continue
            if max(p[1] for p in A_) <= min(p[1] for p in B_) or max(p[1] for p in B_) <= min(p[1] for p in A_): continue
            ar = area(clip(list(A_), B_)) * 100.0                        # cm^2 -> mm^2
            if ar > min_mm2:
                hits.append({'triA': a[0], 'triB': b[0], 'heightCm': round(a[2], 3), 'areaMm2': round(ar, 4)})
    return len(H), hits


def weight_problems(clusters, nverts):
    inf = collections.defaultdict(list)
    for bone, (idx, w) in clusters.items():
        for i, x in zip(idx, w):
            if x > 1e-9:
                inf[i].append((bone, x))
    bad = [i for i in range(nverts) if len(inf.get(i, [])) != 1 or abs(inf[i][0][1] - 1.0) > 1e-6]
    return bad, inf


# 1 skeletal FBX: units, bones, root, materials, budget
gs, models, mesh, clusters = skeletal(SK)
usf = gs.get('UnitScaleFactor', [None])[-1]
limbs = sorted(n for n, m in models.items() if m[1][2].split(b'\x00')[0] == b'LimbNode')
root_lcl = FR.props70(models['root']) if 'root' in models else {}
root_ok = all(abs(float(x)) < 1e-6 for k in ('Lcl Translation', 'Lcl Rotation') for x in (root_lcl.get(k, [0, 0, 0])[-3:]))
V, T = tris_of(mesh)
fu = {'unitScaleFactor': usf, 'bones': len(limbs), 'missingBones': sorted(set(BONES) - set(limbs)), 'extraBones': sorted(set(limbs) - set(BONES)), 'rootRestIdentity': root_ok,
      'materials': mesh['materials'], 'triangles': int(len(T)), 'vertices': int(len(V))}
check('fbxUnitsSkeletonBudget', usf == 1.0 and not fu['missingBones'] and not fu['extraBones'] and root_ok and len(mesh['materials']) <= LIMITS['materialSlots']
      and len(T) <= LIMITS['lod0Triangles'], **fu)

# 2 rigid weights: every vertex exactly one bone at weight 1
bad, inf = weight_problems(clusters, len(V))
check('rigidSingleBoneWeights', not bad, vertices=len(V), clusters=len(clusters), bonesUsed=len({b for v in inf.values() for b, _ in v}), badVertices=bad[:10])

# 3 micro / degenerate faces and horizontal coplanar overlaps (raw float64)
mf = micro_faces(V, T)
nh, hits = coplanar(V, T)
check('microAndCoplanar', mf['dropRule'] == 0 and mf['below0.01mm2'] == 0 and not hits, micro=mf, horizontalTriangles=nh, coplanarOverlaps=hits[:8],
      rule='native drop |(P1-P2)x(P0-P2)|^2 < 1e-8 (UE cm, float32); faces >= 0.01 mm^2; horizontal coplanar overlap <= 1 mm^2 (MAIN-159 / 161 / 195)')


# 4 split-parts FBX equals the skeletal mesh bone by bone
def bone_vertex_sets(V, inf):
    out = collections.defaultdict(list)
    for i, lst in inf.items():
        out[lst[0][0]].append(V[i])
    return {b: np.array(sorted(map(tuple, np.round(np.array(v), 3)))) for b, v in out.items()}


def parts_problems(path, ref_sets, ref_tris):
    top, objs, gs2, mods, conns = load_fbx(path)
    ids = {m[1][0]: n for n, m in mods.items()}; parent = {ids[c[1]]: ids[c[2]] for c in conns if c[0] == b'OO' and c[1] in ids and c[2] in ids}
    prob, tris = [], 0
    if gs2.get('UnitScaleFactor', [None])[-1] != 1.0:
        prob.append('UnitScaleFactor')
    for b in BONES:
        n = 'SM_RobotA_' + b
        if n not in mods:
            prob.append('missing ' + n); continue
        t = FR.props70(mods[n]).get('Lcl Translation', [0, 0, 0])[-3:]
        piv, p = np.array(t, dtype=np.float64) if parent.get(n) else np.zeros(3), parent.get(n)
        while p and parent.get(p):                                       # the top node carries only the axis conversion
            piv = piv + np.array(FR.props70(mods[p]).get('Lcl Translation', [0, 0, 0])[-3:], dtype=np.float64); p = parent.get(p)
        geo = [c for c in conns if c[2] == mods[n][1][0]]
        has_geo = any(g[1][0] == c[1] for c in geo for g in FR.find(objs, 'Geometry'))
        if b not in ref_sets:
            if has_geo:
                prob.append('unexpected geometry ' + n)
            continue
        if not has_geo:
            prob.append('no geometry ' + n); continue
        m = FR.model_mesh(path, n); Vp, Tp = tris_of(m); tris += len(Tp)
        if len(m['materials']) > LIMITS['materialSlots']:
            prob.append('materials ' + n)
        got = np.array(sorted(map(tuple, np.round(Vp + piv, 3))))
        if got.shape != ref_sets[b].shape or np.abs(got - ref_sets[b]).max() > 2e-3:
            prob.append('vertices differ ' + n)
    if tris != ref_tris:
        prob.append('triangles %d != %d' % (tris, ref_tris))
    return prob, tris


REFSETS = bone_vertex_sets(V, inf)
pp, ptris = parts_problems(SM, REFSETS, len(T))
check('partsFbxMatchesSkeletal', not pp, parts=len(BONES), partTriangles=ptris, problems=pp[:10], rule='one node per bone, pivot = bone head, vertices + pivot = skeletal vertices of that bone')

# 5 fold envelope: parked_folded <= 120 cm, no overshoot and no height jump in the fold clips, width / lowest / pipe clamps for every state
env = json.load(open(os.path.join(KIT, 'reports', 'envelope.json'), encoding='utf-8'))
A = env['objects']['SK_RobotA_Greybox']


def fold_problems(A):
    ep = []; S_ = A['states']
    if S_['parked_folded']['maxHeightCm'] > LIMITS['foldTargetCm']:
        ep.append(['parked_folded above the target', S_['parked_folded']['maxHeightCm']])
    if S_['deploying_stowing']['maxHeightCm'] > S_['ready_idle']['maxHeightCm'] + 0.01:
        ep.append(['fold clips overshoot the ready height', S_['deploying_stowing']['maxHeightCm']])
    for an, ser in A['series'].items():
        jump = max(abs(ser[i + 1][1] - ser[i][1]) for i in range(len(ser) - 1))
        if jump > LIMITS['foldMaxStepCm']:
            ep.append([an, 'height jump between frames', round(jump, 3)])
    for st, s in S_.items():
        if s['maxWidthCm'] > LIMITS['openingWidthCm'] or s['lowestCm'] < LIMITS['lowestCm']:
            ep.append([st, 'width / lowest', s['maxWidthCm'], s['lowestCm']])
    if S_['working']['maxHeightCm'] > LIMITS['pipeClampsCm']:
        ep.append(['working above the pipe clamps', S_['working']['maxHeightCm']])
    return ep


ep = fold_problems(A)
fbx_h = float(V[:, 2].max()); fbx_low = float(V[:, 2].min())
if abs(fbx_h - A['states']['ready_idle']['maxHeightCm']) > 0.01 or fbx_low < -1e-6:
    ep.append(['fbx bind pose (ready)', fbx_h, fbx_low])
if A['triangles'] != len(T):
    ep.append(['measure vs fbx triangles', A['triangles'], len(T)])
check('foldEnvelope', not ep, limits=LIMITS, states={k: {x: v[x] for x in ('maxRadialCm', 'maxWidthCm', 'maxDepthCm', 'maxHeightCm', 'lowestCm')} for k, v in A['states'].items()},
      fbxBindHeightCm=round(fbx_h, 3), problems=ep)

# 6 capsule distance diagnostic (E234-01): recomputed from the skeletal FBX bind pose and equal to reports/capsule.json; outside vertices
#   only in the lower cap for every state that keeps the existing capsule; the README states plainly that this is not containment
cap = json.load(open(os.path.join(KIT, 'reports', 'capsule.json'), encoding='utf-8'))


def capsule_counts(P):
    z = np.clip(P[:, 2], 32.0, 146.0); dd = np.sqrt(P[:, 0] ** 2 + P[:, 1] ** 2 + (P[:, 2] - z) ** 2) - 32.0; o = dd > 1e-3
    reg = np.where(P[:, 2] < 32.0, 0, np.where(P[:, 2] > 146.0, 2, 1))
    return int(o.sum()), float(dd.max()), int((o & (reg == 1)).sum()), int((o & (reg == 2)).sum())


def capsule_problems(P, capj, readme):
    n_out, dmax, side, up = capsule_counts(P); bp = capj['bindPose']; cp = []
    if n_out != bp['outsideVertices'] or abs(dmax - bp['maxOutsideCm']) > 1e-3 or side != bp['sideVertices'] or up != bp['upperCapVertices']:
        cp.append(['bind pose recount differs', n_out, round(dmax, 4), bp['outsideVertices'], bp['maxOutsideCm']])
    for st in ('parked_folded', 'deploying_stowing', 'ready_idle', 'moving', 'waiting'):
        for an, a in capj['states'][st]['actions'].items():
            if a['side']['maxVertices'] or a['upperCap']['maxVertices']:
                cp.append([st, an, 'outside the side band or the upper cap'])
    if '不是完整胶囊包含' not in readme:
        cp.append('README lacks the explicit non-containment statement')
    return cp, (n_out, dmax)


README = open(os.path.join(KIT, 'README.md'), encoding='utf-8').read() if os.path.isfile(os.path.join(KIT, 'README.md')) else ''
cp, (n_out, dmax) = capsule_problems(V, cap, README)
check('capsuleDiagnostic', not cp, bindOutsideVertices=n_out, bindMaxOutsideCm=round(dmax, 4), codexP0=cap['bindPose'].get('codexP0'), problems=cp)

# 7 rigid mechanism: no intersection between parts on non-adjacent bones in any fold / move / work frame
jr = json.load(open(os.path.join(KIT, 'reports', 'joints.json'), encoding='utf-8'))['objects']['SK_RobotA_Greybox']
check('rigidMechanismFrames', jr['pass'] and jr['framesChecked'] >= 800, framesChecked=jr['framesChecked'], overlaps=jr['overlapPairs'][:6])

# 8 signed joints and wheel no-slip (E234-02): every moving joint has a measured endpoint; six body motions give ~0 contact velocity and
#   the wrong spin sign fails clearly; the demonstration clips satisfy the same kinematics
sg = json.load(open(os.path.join(KIT, 'reports', 'rig-signed.json'), encoding='utf-8'))


def signed_problems(sg):
    sp = [e['bone'] for e in sg['joints'] if e['joint'] != 'fixed' and 'test' not in e]
    for t in sg['wheelTests']:
        if t['maxResidualCmS'] > LIMITS['noSlipCmS'] or t['minWrongSignResidualCmS'] < LIMITS['wrongSignMinCmS']:
            sp.append([t['case'], t['maxResidualCmS'], t['minWrongSignResidualCmS']])
    if {t['case'] for t in sg['wheelTests']} != {'forward', 'backward', 'right', 'left', 'yawRight', 'yawLeft'}:
        sp.append('missing cases')
    for an, c in sg['clipChecks'].items():
        if 'residualCmS' in c and max(c['residualCmS'].values()) > LIMITS['noSlipCmS']:
            sp.append([an, c['residualCmS']])
    return sp


sp = signed_problems(sg)
check('signedJointsAndWheels', not sp, joints=len(sg['joints']), wheelCases=len(sg['wheelTests']),
      maxResidualCmS=max(t['maxResidualCmS'] for t in sg['wheelTests']), problems=sp)

# 9 wheel contact and drive constants
dr = RIG['drive']; wc = A.get('wheelContact', {}); dp = []
if len(wc) != 4 or min(v['minCm'] for v in wc.values()) < LIMITS['lowestCm'] or max(v['maxCm'] for v in wc.values()) > 0.2:
    dp.append(['wheel contact', wc])
if abs(dr['straightOmegaRadS'] - dr['refSpeedCmS'] / dr['wheelRadiusCm']) > 1e-3:
    dp.append(['omega', dr['straightOmegaRadS']])
if A['rigidVsBlenderMaxErrCm'] > 1e-3:
    dp.append(['rigid vs Blender', A['rigidVsBlenderMaxErrCm']])
check('wheelContactAndDrive', not dp, wheelContact=wc, straightOmegaRadS=dr['straightOmegaRadS'], rigidVsBlenderMaxErrCm=A['rigidVsBlenderMaxErrCm'], problems=dp)

# 10 reused sources by SHA-256 (frozen r3 source, engineer contract, fonts) - read, never edited
reuse = json.load(open(os.path.join(KIT, 'source', 'r006_reuse.json'), encoding='utf-8'))
rp = [r['path'] for r in reuse['files'] if not os.path.isfile(os.path.join(ROOT, r['path'])) or sha(os.path.join(ROOT, r['path'])) != r['sha256']]
check('reusedSourcesBySha', not rp, files=len(reuse['files']), mismatches=rp)

# 11 frozen packages untouched (including the P0 this revision is built from)
fz, counted = [], {}
for p in FROZEN_PKGS:
    d = os.path.join(ROOT, p); s = os.path.join(d, 'SHA256SUMS.txt')
    if not os.path.isfile(s):
        fz.append([p, 'no SHA256SUMS.txt']); continue
    listed = {}
    for ln in open(s, encoding='utf-8-sig').read().splitlines():
        if ln.strip():
            h, f = ln.split(None, 1); listed[f.strip().lstrip('*').replace('\\', '/')] = h
    actual = {os.path.relpath(os.path.join(a, f), d).replace('\\', '/') for a, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS.txt'}
    badf = [f for f, h in listed.items() if not os.path.isfile(os.path.join(d, f)) or sha(os.path.join(d, f)) != h]
    counted[p.split('/', 3)[-1]] = len(listed)
    if badf or actual - set(listed):
        fz.append([p, badf[:3], sorted(actual - set(listed))[:3]])
check('frozenPackagesUntouched', not fz, packages=len(counted), problems=fz)

# 12 negative tests (in memory): each injected fault must be caught by the same functions
NEG = {}
V2 = np.vstack([V, [[0, 0, 0], [1e-5, 0, 0], [0, 1e-5, 0]]]); T2 = np.vstack([T, [[len(V), len(V) + 1, len(V) + 2]]])
NEG['degenerateFace'] = micro_faces(V2, T2)['dropRule'] > 0
V3 = np.vstack([V, [[300, 300, 50], [310, 300, 50], [300, 310, 50], [302, 302, 50], [312, 302, 50], [302, 312, 50]]]); n = len(V)
NEG['coplanarOverlap'] = len(coplanar(V3, np.vstack([T, [[n, n + 1, n + 2], [n + 3, n + 4, n + 5]]]))[1]) > 0
c2 = {k: (list(v[0]), list(v[1])) for k, v in clusters.items()}; kb = next(k for k, v in c2.items() if v[1]); c2[kb][1][0] = 0.5
NEG['splitWeight'] = len(weight_problems(c2, len(V))[0]) > 0
A2 = json.loads(json.dumps(A)); s2 = A2['series']['A_fold_interrupt']; s2[40][1] += 6.0
NEG['foldJump'] = len(fold_problems(A2)) > 0
V4 = V.copy(); V4[int(np.argmax(V4[:, 2]))] += [40.0, 0.0, 0.0]
NEG['capsuleRecount'] = len(capsule_problems(V4, cap, README)[0]) > 0
NEG['containmentClaim'] = len(capsule_problems(V, cap, README.replace('不是完整胶囊包含', ''))[0]) > 0
sg2 = json.loads(json.dumps(sg)); sg2['wheelTests'][4]['maxResidualCmS'] = 1.8
NEG['wheelSlip'] = len(signed_problems(sg2)) > 0
R2 = {k: v.copy() for k, v in REFSETS.items()}; kb = sorted(R2)[3]; R2[kb][0, 0] += 0.5
NEG['partOffset'] = len(parts_problems(SM, R2, len(T))[0]) > 0
check('negativeTests', all(NEG.values()), caught=NEG)

# 13 files and flags
need = ['README.md', 'fbx/SK_RobotA_Greybox.fbx', 'fbx/SM_RobotA_Parts.fbx', 'source/Robot_fold_source.blend', 'source/r006_model.py', 'source/r006_measure.py',
        'source/r006_render.py', 'source/r006_export.py', 'source/r006_boards.py', 'source/r006_check.py', 'source/fbx_raw.py', 'source/r006_reuse.json',
        'source/package_r006.py', 'reports/envelope.json', 'reports/joints.json', 'reports/parts.json', 'reports/rig.json', 'reports/capsule.json', 'reports/rig-signed.json',
        'previews/F1-fold-mechanism.png', 'previews/F2-deploy-stop-reverse.png', 'previews/F3-signed-joints-wheels.png'] + \
       (['manifest.json', 'reports/check-modes.json'] if PACKAGE or FROZEN else [])
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
blend1 = [f for a, _, fs in os.walk(KIT) for f in fs if f.endswith('.blend1')]
fl, cm = [], []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = [k for k, v in json.load(open(os.path.join(KIT, 'reports', 'check-modes.json'), encoding='utf-8'))['modes'].items() if not v['ok']]
check('filesAndFlags', not mis and not blend1 and not fl and not cm, missing=mis, blend1=blend1, flags=fl, checkerModesFailed=cm)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    json.dump(out, open(os.path.join(KIT, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
