# ART-GP-010-P1-A checker (Claude): read only, CPU, numpy + the raw FBX reader; exit 1 on any failure, 2 when the report path is refused.
# Recomputes from k01p1_design.py, the frozen staging-p0, the MAIN249-accepted staging-p0-collision-fix, prep-p1, the K-01 MI assets and the
# MAIN248 contract:
#   files; references by SHA; four semantic slots bound to the contract MIs (asset hashes, import-manifest parameters); per-slot faces against
#   the design; the 12 held shells identical to the P0 FBX in every LOD; the barrel_rest chamfer inside its P0 box and still covered by the
#   accepted collision shape within 0.50 cm; LOD chain and triangle budget; pivots / joints / sockets / socket oracle; G1 / G2 planned only;
#   pending-unlock list; decals design-only; collision G4 profile; CPU samples; negative self-tests; frozen packages; flags and report modes.
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python k01p1_check.py <work or package dir> <游戏 root> [--package] [--report <file>]
import sys, os, json, math, hashlib, copy, glob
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
SRC = os.path.join(KIT, 'source') if os.path.isdir(os.path.join(KIT, 'source')) else os.path.join(os.path.dirname(KIT), 'source-p1')
sys.path.insert(0, SRC)
import numpy as np
import k01d_design as D, k01p1_design as P, k01d_hull as H, k01d_fbx as X
GA = 'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/'
P0 = GA + 'staging-p0'; FIX1 = GA + 'staging-p0-collision-fix'
P0_SUMS = 'fa12e7e6da6d1b59d40d1e9bf28aa20a7b8ee94afe8b7f4a4acea02441ac9c96'
FIX1_SUMS = '9a184b660735208334491dcfb3e92cdd7b75062a1d56b4be73276c5990052ffe'  # accepted by MAIN249
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-P1-main248.json'
RECEIPT249 = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-GP-010-K01-defense-collision-main249-review.json'
IMPM = 'Starship-Unreal-Lab/SourceData/import-manifest.json'
OTHER_FROZEN = ['Starship-Interior/artifacts/gameplay-art/' + p for p in ('ART-GP-007-interceptor-grey-v1/staging-p1', 'ART-FUT-TRANSIT-01-concept-r4/staging',
                'ART-GP-006-ROBOT-engineer-v1/staging-p1', 'ART-UI-04-encounter-guidance-v1/staging-p1', 'ART-UI-04-encounter-guidance-v1/staging-p1-fix',
                'ART-UI-04-encounter-guidance-v1/staging-p1-fix2')]
UE = np.array([1.0, -1.0, 1.0]); RES = []
P0D = os.path.join(ROOT, P0); CFXD = os.path.join(ROOT, FIX1)
EXMAX, COVTOL = 0.50, 0.10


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


C = J(ROOT, CONTRACT)
P.SITES(os.path.join(P0D, 'data', 'sites.json'))
LOD = {k: P.lod_parts(k) for k in P.LODS}
FBX = {(pid, k): os.path.join(KIT, 'fbx', 'SM_K01Def_%s_LOD%d.fbx' % (pid, k)) for pid in P.PIDS for k in P.LODS}
DATA = ('material-binding.json', 'parts-lod.json', 'interfaces-p1.json', 'pending-unlock.json', 'hazard-decals.json', 'assembly-p1.json',
        'collision-reference.json', 'build-report-p1.json')
BOARDS = ('previews/K01P1-1-materials-T2-T1.png', 'previews/K01P1-2-parts-lod-decals.png')

# 1 files: data, 18 LOD FBX, editable blend, boards, sources; nothing else exported (no UCX / PhysicsAsset / extra meshes)
need = ['blend/K01Def_P1A.blend'] + ['data/' + f for f in DATA] + [os.path.relpath(f, KIT).replace('\\', '/') for f in FBX.values()]
if FROZEN or PACKAGE:
    need += ['README.md'] + list(BOARDS) + ['source/' + f for f in ('k01p1_design.py', 'k01p1_build.py', 'k01p1_data.py', 'k01p1_render.py', 'k01p1_boards.py',
                                                                      'k01p1_check.py', 'k01d_design.py', 'k01d_fbx.py', 'k01d_hull.py')]
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
extra = [os.path.relpath(f, KIT) for f in glob.glob(os.path.join(KIT, '**', '*.fbx'), recursive=True) if f not in FBX.values()]
ucx = [os.path.relpath(f, KIT) for f in glob.glob(os.path.join(KIT, '**', '*'), recursive=True) if os.path.basename(f).upper().startswith(('UCX_', 'PHYS'))]
check('filesPresent', not mis and not extra and not ucx, missing=mis, unexpectedFbx=extra, collisionAssets=ucx)

# 2 references by SHA: contract basis (receipt, P0, prep-p1), the accepted collision package and proposal as MAIN249 recorded them
BIND = J(KIT, 'data', 'material-binding.json'); PL = J(KIT, 'data', 'parts-lod.json'); IF = J(KIT, 'data', 'interfaces-p1.json')
PU = J(KIT, 'data', 'pending-unlock.json'); DEC = J(KIT, 'data', 'hazard-decals.json'); A1 = J(KIT, 'data', 'assembly-p1.json')
CR = J(KIT, 'data', 'collision-reference.json'); BR = J(KIT, 'data', 'build-report-p1.json'); R249 = J(ROOT, RECEIPT249)
bad = [p for p, h in C['basis'].items() if sha(os.path.join(ROOT, p)) != h]
bad += [] if sha(os.path.join(P0D, 'SHA256SUMS.txt')) == P0_SUMS else ['P0 SHA256SUMS']
fx1 = sha(os.path.join(CFXD, 'SHA256SUMS.txt'))
bad += [] if CR['sha256sums'] == fx1 == FIX1_SUMS == R249['received']['sha256sums'] else ['accepted collision SHA256SUMS']
bad += [] if CR['proposal']['sha256'] == sha(os.path.join(CFXD, 'data', 'collision-proposal.json')) == R249['sources'][FIX1 + '/data/collision-proposal.json'] else ['accepted proposal']
bad += [] if CR['acceptedBy']['sha256'] == sha(os.path.join(ROOT, RECEIPT249)) and 'E248-01' in R249['authorRepair']['closed'] else ['MAIN249 receipt']
check('referencesBySha', not bad, mismatched=bad, contract=sha(os.path.join(ROOT, CONTRACT))[:16], receipt249=sha(os.path.join(ROOT, RECEIPT249))[:16])


# 3 slots bound to the contract MIs
def slot_problems(bind, fbx_mats):
    pr = []
    cs = C['materialDecision']['slots']
    if [s['slot'] for s in bind['slots']] != list(P.SLOTS) or sorted(cs) != sorted(P.SLOTS):
        pr.append('slot names / order')
    IM = {m['id']: m for m in J(ROOT, IMPM)['materials'] if isinstance(m, dict) and 'id' in m}
    for s in bind['slots']:
        c = cs.get(s['slot'], {})
        if s['asset'] != c.get('asset') or s['sourceHash'] != c.get('sourceHash') or s['k01Name'] != c.get('existingName'):
            pr.append('binding %s differs from the contract' % s['slot'])
        f = os.path.join(ROOT, s['sourceFile'])
        if not os.path.isfile(f) or sha(f) != c.get('sourceHash') or s['sourceFile'] != 'Starship-Unreal-Lab/Content' + c.get('asset', '')[5:] + '.uasset':
            pr.append('MI asset %s missing or changed' % s['sourceFile'])
        m = IM.get(s['importId'], {}); cp = s['cpuSample']
        if m.get('name') != s['k01Name'] or any(abs(a - b) > 1e-5 for a, b in zip(cp['baseColor'], [m['color'][c_] for c_ in 'rgb'])) or \
                abs(cp['metallic'] - m['metallic']) > 1e-5 or abs(cp['roughness'] - m['roughness']) > 1e-5:
            pr.append('cpu sample parameters of %s differ from the import manifest' % s['slot'])
    for (pid, k), mats in fbx_mats.items():
        if [m for m in mats if m not in P.SLOTS] or mats != [s for s in P.SLOTS if s in mats]:
            pr.append('FBX %s LOD%d materials %s' % (pid, k, mats))
    for key in ('T1', 'T2'):
        u = {m for (pid, k), mats in fbx_mats.items() if pid in ('base_' + key, 'yaw', 'arm', 'carrier', 'barrels') for m in mats}
        if len(u) > C['G4']['opaqueMaterialSlotsMax']:
            pr.append('%s uses %d slots' % (key, len(u)))
    if bind['hazard'].get('slot') is not False or bind['hazard'].get('existingAsset') != C['materialDecision']['hazard']['existingAsset']:
        pr.append('hazard must stay a design-only decal')
    return pr


COMP = {key: X.component(f) for key, f in FBX.items() if os.path.isfile(f)}
FM = {key: c['materials'] for key, c in COMP.items()}
p3 = slot_problems(BIND, FM)
check('slotsBoundToK01Materials', not p3 and len(FM) == len(FBX), problems=p3, perTurret={k: v['slots'] for k, v in BIND['perAssembledTurret'].items()})


# 4 per-slot faces against the design (triangle count and area per slot)
def tri_area(T):
    return 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)


def design_slots(shells):
    out = {}
    for s in shells:
        for f, r in zip(s.F, P.face_roles(s)):
            T = s.V[np.array([(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)])]
            o = out.setdefault(r, [0, 0.0]); o[0] += len(T); o[1] += float(tri_area(T).sum())
    return out


def fbx_slots(c):
    T = c['vertices'][c['triangles']]; a = tri_area(T); out = {}
    for i, m in enumerate(c['triMaterial']):
        o = out.setdefault(m, [0, 0.0]); o[0] += 1; o[1] += float(a[i])
    return out


p4 = []
for (pid, k), c in COMP.items():
    d, f = design_slots(LOD[k][pid]), fbx_slots(c)
    if sorted(d) != sorted(f) or any(d[r][0] != f[r][0] or abs(d[r][1] - f[r][1]) > 1e-4 * max(1.0, d[r][1]) for r in d):
        p4.append({'part': pid, 'lod': k, 'design': d, 'fbx': f})
check('faceRolesMatchDesign', not p4, problems=p4[:4])


# 5 held shells: P1 FBX triangles equal the P0 FBX triangles in every LOD (only the yaw LOD0 rest differs, inside the P0 box)
def tri_keys(c):
    T = np.round(c['vertices'][c['triangles']], 4)
    return [tuple(sorted(tuple(r) for r in t)) for t in T.tolist()]


def multiset_diff(a, b):
    from collections import Counter
    ca, cb = Counter(a), Counter(b)
    return list((ca - cb).elements()), list((cb - ca).elements())


(bx0, bx1), (by0, by1), (bz0, bz1) = P.rest_box()


def in_rest_box(pts, off=0.0):
    p = np.array(pts) - np.array([0, 0, off])
    return bool(((p[..., 0] >= bx0 - 1e-6) & (p[..., 0] <= bx1 + 1e-6) & (p[..., 1] >= by0 - 1e-6) & (p[..., 1] <= by1 + 1e-6) &
                 (p[..., 2] >= bz0 - 1e-6) & (p[..., 2] <= bz1 + 1e-6)).all())


def held_problems(comp):
    pr = []
    for (pid, k), c in comp.items():
        p0 = X.component(os.path.join(P0D, 'fbx', 'SM_K01Def_%s.fbx' % pid))
        only0, only1 = multiset_diff(tri_keys(p0), tri_keys(c))
        if pid == 'yaw' and k == 0:
            if len(only0) != 12 or not in_rest_box(only0) or not in_rest_box(only1) or len(only1) != P.triangles([P.chamfered_rest()]):
                pr.append({'part': pid, 'lod': k, 'p0Only': len(only0), 'p1Only': len(only1)})
        elif only0 or only1:
            pr.append({'part': pid, 'lod': k, 'p0Only': len(only0), 'p1Only': len(only1)})
    return pr


p5 = held_problems(COMP)
check('heldShellsKeepP0Geometry', not p5 and len(COMP) == 18, problems=p5[:6], compared=len(COMP))


# 6 barrel_rest chamfer inside the P0 box; the accepted collision shape still covers it within 0.50 cm
def rest_problems(sh, col):
    pr = []
    if not in_rest_box(sh.V) or not np.allclose(sh.V.min(0), [bx0, by0, bz0]) or not np.allclose(sh.V.max(0), [bx1, by1, bz1]):
        pr.append('chamfered rest leaves or shrinks the P0 box')
    if not D.signed_volume(sh.V, sh.F) < (bx1 - bx0) * (by1 - by0) * (bz1 - bz0):
        pr.append('volume')
    rs = [s for s in col['shapes'] if s['id'] == 'barrel_rest']
    if len(rs) != 1:
        return pr + ['collision shape barrel_rest missing'], -1, math.inf
    V = P.shape_vertices(rs[0]); _, F, N, Dd = H.hull(V)
    Tr = sh.V[D.tris_of(sh.F)]; Wt = np.array([(i / 8, j / 8, 1 - (i + j) / 8) for i in range(9) for j in range(9 - i)]); Q = np.einsum('kw,twc->tkc', Wt, Tr).reshape(-1, 3)
    unc = int((~H.inside(Q, N, Dd, COVTOL)).sum())
    pl = [(n, d) for n, d, _ in P.rest_planes()]
    ex = 0.0
    for v in V:                                                          # convex solid: the hull's farthest point from it is a hull vertex
        if any(n @ v > d + 1e-9 for n, d in pl):
            ex = max(ex, float(np.min([pt_tri(v, *sh.V[[f[0], f[i], f[i + 1]]]) for f in sh.F for i in range(1, len(f) - 1)])))
    if unc or ex > EXMAX:
        pr.append({'uncovered': unc, 'excessCm': round(ex, 4)})
    return pr, unc, ex


def pt_tri(p, a, b, c):
    ab, ac, ap = b - a, c - a, p - a; d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0:
        return np.linalg.norm(p - a)
    bp = p - b; d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3:
        return np.linalg.norm(p - b)
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        return np.linalg.norm(p - (a + ab * d1 / (d1 - d3)))
    cp = p - c; d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6:
        return np.linalg.norm(p - c)
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        return np.linalg.norm(p - (a + ac * d2 / (d2 - d6)))
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        return np.linalg.norm(p - (b + (c - b) * (d4 - d3) / ((d4 - d3) + (d5 - d6))))
    den = 1.0 / (va + vb + vc); return np.linalg.norm(p - (a + ab * vb * den + ac * vc * den))


COL = J(CFXD, 'data', 'collision-proposal.json')
REST = P.chamfered_rest()
r6 = rest_problems(REST, COL)
rec = CR['p1Change']
ok6 = not r6[0] and rec['lod0LatticeUncoveredTol0.10'] == r6[1] and abs(rec['maxOutwardExcessCm'] - r6[2]) < 1e-3
check('restChamferInsideEnvelope', ok6, problems=r6[0], uncovered=r6[1], excessCm=round(r6[2], 4), recorded=rec)


# 7 LOD chain and triangle budget; held shells honestly labelled as reused P0
def lod_problems(totals, pl):
    pr = []
    for key in ('T1', 'T2'):
        for k, lim in zip(P.LODS, C['G4']['totalTrianglesPerAssembledTurret']):
            if totals[key]['LOD%d' % k] > lim:
                pr.append('%s LOD%d %d > %d' % (key, k, totals[key]['LOD%d' % k], lim))
    for part in pl['parts']:
        for s in part['shells']:
            if s['held'] != (s['shell'] in C['heldShells']) or (s['held'] and any('not final' not in v for v in s['lod'].values())):
                pr.append('label %s' % s['shell'])
    return pr


tot = {key: {'LOD%d' % k: sum(P.triangles(LOD[k][pid]) for pid in ('base_' + key, 'yaw', 'arm', 'carrier', 'barrels')) for k in P.LODS} for key in ('T1', 'T2')}
p7 = lod_problems(tot, PL)
p7 += [] if PL['totalsPerAssembledTurret'] == tot else ['recorded totals differ']
p7 += [] if all(sorted(tri_keys(COMP[(pid, 1)])) == sorted(tri_keys(COMP[(pid, 2)])) for pid in P.PIDS) else ['LOD1 / LOD2 differ (no reduction is allowed on held shells)']
p7 += [] if len(C['G4']['totalTrianglesPerAssembledTurret']) == PL['lodCount'] == 3 else ['lodCount']
readme = open(os.path.join(KIT if os.path.isfile(os.path.join(KIT, 'README.md')) else SRC, 'README.md'), encoding='utf-8').read()
p7 += [] if ('尚未精模' in readme and 'P0' in readme) else ['README must say the held shells are not final art']
check('lodChainAndBudget', not p7, problems=p7, totals=tot, limits=C['G4']['totalTrianglesPerAssembledTurret'])


# 8 pivots / joints unchanged; sockets in the barrels LOD0 file; socket oracle from the full parent chain
def socket_nodes(path):
    top, ver = X.parse_fbx(path); objs = X.find(top, 'Objects')[0][2]
    models = {m[1][0]: m for m in X.find(objs, 'Model')}
    conns = [c[1] for c in X.find(X.find(top, 'Connections')[0][2], 'C')]
    mesh = [i for i, m in models.items() if m[1][2] == b'Mesh'][0]; out = {}
    for i, m in models.items():
        if m[1][2] == b'Null':
            p = X.props70(m); par = [c[2] for c in conns if c[1] == i]
            out[m[1][1].split(b'\x00')[0].decode()] = {'t': p.get('Lcl Translation'), 'r': p.get('Lcl Rotation'), 'parentIsMesh': par == [mesh]}
    return out


def socket_problems(nodes_by_lod):
    pr = []
    mz = D.muzzles()
    for k, nodes in nodes_by_lod.items():
        if k == 0:
            if sorted(nodes) != ['SOCKET_muzzle_l', 'SOCKET_muzzle_r']:
                pr.append('LOD0 sockets %s' % sorted(nodes))
            for n, v in nodes.items():                                   # MAIN250: file Lcl Rotation (0, 0, +-180) so the native socket faces +X
                p = mz.get(n[len('SOCKET_'):]); r = v['r'] or [0.0, 0.0, 0.0]
                if p is None or v['t'] is None or not np.allclose(v['t'], p, atol=1e-4) or not np.allclose(r[:2], 0, atol=1e-6) or \
                        abs(abs(r[2]) - 180.0) > 1e-4 or not v['parentIsMesh']:
                    pr.append('socket %s %s' % (n, v))
        elif nodes:
            pr.append('LOD%d carries nodes %s' % (k, sorted(nodes)))
    return pr


SN = {k: socket_nodes(FBX[('barrels', k)]) for k in P.LODS}
p8 = socket_problems(SN)
A0 = J(P0D, 'data', 'assembly.json')
for a, b in zip(A0['parts'], A1['parts']):
    if any(a[f] != b[f] for f in ('partId', 'parent', 'translationCm', 'rotationDegrees', 'scale', 'pivot', 'jointToParent')):
        p8.append('assembly part %s changed' % a['partId'])
p8 += [] if len(A0['parts']) == len(A1['parts']) and A0['coordinates'] == A1['coordinates'] else ['assembly coordinates / part count']
for case in IF['oracle']['cases']:
    j = D.stow_joints(case['stowS'], tuple(case['heldAim'])); W = D.world(j); R, t = W['barrels']; o = np.array(P.SITES()[case['site']]['originUeCm'])
    for name, p in D.muzzles().items():
        pos = o + (R @ p + t) * UE; dr = (R @ np.array([1.0, 0, 0])) * UE
        if not np.allclose(pos, case['muzzles'][name]['positionCm'], atol=1e-3) or not np.allclose(dr, case['muzzles'][name]['directionUE'], atol=1e-5):
            p8.append('oracle %s %s S %s' % (case['site'], name, case['stowS']))
check('pivotsJointsSocketsUnchanged', not p8, problems=p8[:6], sockets=SN[0],
      socketScope='file-level only: native socket orientation is NOT verified by this check (MAIN250 E250-01: a file-local identity faced -X in '
                  'Unreal); the native result is pending (Codex), see k01p1_sockcheck.py for the calibrated prediction')

# 9 G1 / G2 planned only
p9 = []
p9 += [] if IF['G1']['fields'] == sorted(C['G1']['fields']) else ['G1 fields']
p9 += [] if IF['G2']['payload'] == sorted(C['G2']['payload']) else ['G2 payload']
p9 += [] if IF['enabled'] is False and IF['G2']['enabled'] is False and C['G2']['enabled'] is False else ['enabled']
p9 += [] if IF['G1']['status'].startswith('planned') and IF['G2']['status'].startswith('planned') else ['status']
p9 += [] if sorted(v['socket'] for v in IF['G2']['muzzleSockets'].values()) == ['SOCKET_muzzle_l', 'SOCKET_muzzle_r'] else ['muzzle sockets']
check('interfacesPlannedOnly', not p9, problems=p9)

# 10 pending-unlock list complete
ids = {it['id'] for it in PU['items']}
p10 = sorted({'D5', 'D7', 'cable', 'actuator', 'feed', 'calibre', 'arc'} - ids)
p10 += [] if PU['heldShells'] == C['heldShells'] == list(P.HELD) else ['heldShells differ from the contract']
p10 += [] if sorted(PU['heldShellsCovered']) == sorted(P.HELD) else ['held shells without a pending item']
p10 += [it['id'] for it in PU['items'] if it['id'] in C['engineeringDecisions'] and it['contractDecision'] != C['engineeringDecisions'][it['id']]]
check('pendingUnlockComplete', not p10, problems=p10)

# 11 decals: design only, on their shell faces, not exported
p11 = []
yawsh = {s.name: s for s in D.parts()['yaw']}
yawsh['barrel_rest'] = REST
for d in DEC['decals']:
    s = yawsh.get(d['shell']); n = np.array(d['normalB']); c = np.array(d['centreB'])

    def fn(f):
        v = np.cross(s.V[f[1]] - s.V[f[0]], s.V[f[2]] - s.V[f[0]]); return v / np.linalg.norm(v)
    on = s is not None and any(abs(s.V[f[0]] @ n - c @ n) < 1e-6 and fn(f) @ n > 0.999999 for f in s.F)
    if not on:
        p11.append('decal %s not on a %s face' % (d['id'], d['shell']))
p11 += [] if len(DEC['decals']) <= 4 and DEC['asset'] == C['materialDecision']['hazard']['existingAsset'] else ['count / asset']
p11 += [k for k, c in COMP.items() if any('decal' in m.lower() or 'orange' in m.lower() for m in c['materials'])]
check('decalsDesignOnly', not p11, problems=p11, decals=[d['id'] for d in DEC['decals']])

# 12 collision: G4 profile, accepted package, T2 (primary) within the shape budget, T1 comparison only, convex vertex cap
def extreme_count(V):
    """true corners of a point set: the joggled hull can keep a coplanar redundant point, so drop any kept point inside the hull of the others"""
    n = H.hull(V)[0]
    if len(n) <= C['G4']['collision']['maxConvexVerticesPerShape']:
        return len(n)
    scale = max(1.0, float(np.abs(V).max())); keep = list(n); changed = True
    while changed:
        changed = False
        for v in list(keep):
            rest = [k for k in keep if k != v]
            try:
                _, F, N, Dd = H.hull(V[rest])
            except AssertionError:
                continue
            if (V[v] @ N.T - Dd).max() <= 1e-6 * scale:
                keep = rest; changed = True
    return len(keep)


p12 = []
cnt = {key: sum(1 for s in COL['shapes'] if s.get('site') in (None, key)) for key in ('T1', 'T2')}
vmax = max(extreme_count(P.shape_vertices(s)) for s in COL['shapes'])
p12 += [] if CR['g4Profile'] == C['G4']['collision'] else ['g4Profile']
p12 += [] if CR['package'] == FIX1 and CR['proposal']['shapeCount'] == cnt else ['package / shape count']
p12 += [] if cnt['T2'] <= C['G4']['collision']['maxShapesPerSelectedSite'] == CR['budget']['T2']['max'] else ['T2 over the shape budget']
p12 += [] if 'comparison only' in CR['budget']['T1']['status'] else ['T1 must be labelled comparison only']
p12 += [] if vmax <= C['G4']['collision']['maxConvexVerticesPerShape'] else ['convex vertices %d' % vmax]
check('collisionReferenceG4', not p12, problems=p12, shapes=cnt, maxHullVertices=vmax)

# 13 CPU samples (package): boards present and labelled as CPU
p13 = []
if FROZEN or PACKAGE:
    from PIL import Image
    for b in BOARDS:
        im = Image.open(os.path.join(KIT, b)); p13 += [] if im.size[0] >= 1600 and im.size[1] >= 900 else ['%s size %s' % (b, im.size)]
    p13 += [] if 'CPU' in readme and 'GPU' in readme else ['README scope']
check('cpuSamples', not p13, problems=p13)

# 14 negative self-tests (in process): each mutation must be caught by the matching check function
NEG = {}
c1 = dict(COMP); key = ('arm', 1); cm = dict(c1[key]); v = cm['vertices'].copy(); v[0] += 0.01; cm['vertices'] = v; c1 = {key: cm}
NEG['heldVertexMoved'] = bool(held_problems(c1))
fm = dict(FM); fm[('arm', 0)] = ['armour', 'WorldGridMaterial']; NEG['foreignSlot'] = bool(slot_problems(BIND, fm))
fm = dict(FM); fm[('arm', 0)] = ['armour', 'hazard']; NEG['fifthSlot'] = bool(slot_problems(BIND, fm))
b2 = copy.deepcopy(BIND); b2['slots'][0]['asset'] = '/Game/Wayfarer/Materials/Instances/MI_mat_0240'; NEG['wrongMI'] = bool(slot_problems(b2, FM))
r2 = copy.deepcopy(REST); r2.V = r2.V.copy(); r2.V[0] += [2.0, 0, 0]; NEG['restOutsideBox'] = bool(rest_problems(r2, COL)[0])
t2 = copy.deepcopy(tot); t2['T2']['LOD2'] = 2401; NEG['lodBudget'] = bool(lod_problems(t2, PL))
pl2 = copy.deepcopy(PL); pl2['parts'][0]['shells'][0]['lod']['LOD2'] = 'final'; NEG['heldLabelledFinal'] = bool(lod_problems(tot, pl2))
s2 = copy.deepcopy(SN); s2[0]['SOCKET_muzzle_l']['t'] = [180.0, 9.5, 1.0]; NEG['socketMoved'] = bool(socket_problems(s2))
s4 = copy.deepcopy(SN); s4[0]['SOCKET_muzzle_r']['r'] = None; NEG['socketFacesMinusX'] = bool(socket_problems(s4))   # the frozen P1 file (MAIN250)
s3 = copy.deepcopy(SN); s3[0].pop('SOCKET_muzzle_r'); NEG['socketMissing'] = bool(socket_problems(s3))
mx = J(KIT, 'reports', 'check-modes.json').get('negativeExits', {}) if (FROZEN or PACKAGE) else {}
NEG['mutatedPackagesExitNonZero'] = (not (FROZEN or PACKAGE)) or (len(mx) >= 2 and all(v.get('exit') == 1 for v in mx.values()))
check('negativeSelfTests', all(NEG.values()), caught=NEG, mutatedPackages=mx)

# 15 frozen packages untouched
fz = []
for p in [P0, FIX1] + OTHER_FROZEN:
    d = os.path.join(ROOT, p)
    if not os.path.isfile(os.path.join(d, 'SHA256SUMS.txt')):
        fz.append([p, 'not frozen']); continue
    lines = [l for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()]
    b = [l[66:] for l in lines if sha(os.path.join(d, l[66:].strip().lstrip('*'))) != l[:64]]
    if b:
        fz.append([p, b[:3]])
check('frozenPackagesUntouched', not fz, problems=fz)

# 16 flags and checker modes
fl = []; cmf = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = J(KIT, 'manifest.json')
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed', 'finalGameplayDimensions') if m.get(k) is not False] + [k for k in ('prototypeOnly', 'cpuOnly') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cmf = [k for k, v in J(KIT, 'reports', 'check-modes.json')['modes'].items() if not v['ok']]
check('flagsAndModes', not fl and not cmf, flags=fl, checkerModesFailed=cmf)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work',
       'scope': 'CPU only (numpy + raw FBX reader, recomputed from the design module, the frozen P0 / collision-fix2 and the K-01 MI assets); no native import, no GPU',
       'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str); print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    os.makedirs(os.path.join(KIT, 'reports'), exist_ok=True)
    json.dump(out, open(os.path.join(KIT, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
