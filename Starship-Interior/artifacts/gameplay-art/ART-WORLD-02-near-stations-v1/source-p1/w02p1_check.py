# ART-WORLD-02 P1 prep validator (Claude): read only, CPU; exit 1 on any failure, 2 when the report path is refused.
#   1 files              plan json / md / board (+ README, manifest, sources in package mode)
#   2 inputs             P0 staging-p0, WORLD-01 prep-p1 index, MAIN260, StellarEnvironment168 at their pinned / recorded SHA; every haven
#                        reference FBX at its SHA and in the frozen index
#   3 p0Source           P0 sources byte-identical to staging-p0/source
#   4 structure          exact triangle distances re-run from the P0 OBJ (edges, hangar-mount distances, unreachable nearest) equal the
#                        plan; the distance functions pass 7 closed-form cases; no vertex pair is closer than a recorded edge distance
#   5 planConsistent     each P0 piece once, reuse class follows its kit, build order covers every piece once, parents exist, interfaces
#                        I-01..I-10 with touches inside the piece lists, none blocks authoring, piece gates = touched interfaces with residuals;
#                        LOD / load / collision values only as copied from MAIN262
#   6 frozen             P0, WORLD-01 prep-p1, r4 concept, 006A, 006B, FLIGHT-01 match their SHA256SUMS
#   7 flagsAndModes      flags false, report modes and mutated packages (frozen / package mode)
#   8 main262            re-derived from MAIN262, the native run and the P0 OBJ: contract pieces = P0, 14 mounts on their header / roof
#                        bounds, crown struts inside the exception prisms, budgets, chunks, r4 baseline = 84 / 77, camera frames, reserve
#                        lower bounds; every structural gap has a fix and every author-owned fix region misses all reserves
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python w02p1_check.py <prep or work dir> <游戏 root> [--package] [--report <file>]
import sys, os, json, csv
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
SRC = os.path.join(KIT, 'source') if os.path.isdir(os.path.join(KIT, 'source')) else os.path.join(os.path.dirname(KIT), 'source-p1')
sys.path.insert(0, SRC)
import w02_spec as S
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def sums_of(d):
    return {l[66:]: l[:64] for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()}


PL = json.load(open(os.path.join(KIT, 'data', 'p1-plan.json'), encoding='utf-8'))
P0R = S.GA + 'ART-WORLD-02-near-stations-v1/staging-p0'; P0 = os.path.join(ROOT, P0R); W1 = S.GA + 'ART-WORLD-01-system-foundation-v1/prep-p1'
P0_SUMS, W1_SUMS = '689bfb9ffedb2370727dbee4e3eb3fc017b5ecf69d8a9226a78870f2349f5a60', '00e3e9550ba5ed32a23c5308580e8ded6ff7cc39c0e0de6e448f191b9389aa38'
# 1 files
P0SRC = sorted(f for f in os.listdir(os.path.join(P0, 'source')))
need = ['data/p1-plan.json', 'data/p1-plan.md', 'boards/W02P1-structure.png', 'boards/W02P1-mounts.png']
if FROZEN or PACKAGE:
    need += ['README.md', 'manifest.json', 'reports/check-modes.json'] + ['source/' + f for f in P0SRC + ['w02p1_plan.py', 'w02p1_check.py', 'package_w02p1.py']]
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
check('filesPresent', not mis, missing=mis[:8], required=len(need))
# 2 inputs
p2 = [] if S.sha(os.path.join(P0, 'SHA256SUMS.txt')) == P0_SUMS == PL['inputs']['p0']['sha256SumsSha256'] else ['P0']
p2 += [] if S.sha(os.path.join(ROOT, W1, 'SHA256SUMS.txt')) == W1_SUMS == PL['inputs']['world01PrepIndex']['packageSha256Sums'] else ['WORLD-01 prep-p1']
p2 += [] if S.sha(os.path.join(ROOT, S.MAIN260[0])) == S.MAIN260[1] == PL['inputs']['main260']['sha256'] else ['MAIN260']
p2 += [] if S.sha(os.path.join(ROOT, S.SE168, 'contract.json')) == PL['inputs']['stellarEnvironment168']['sha256'] else ['StellarEnvironment168']
PIN262 = {'main262': '1e9539d9edc9dc3a8783487540b2f100e5701a3ee728749ffb803517964a03ff', 'main262Review': 'e65c5805c8a8a2fb83dee2476abaf5368e9d33813bb5cb65781f65cd3c3cc196',
          'main262Native': '07182eb11371a66e125922615d85175201828357df0f0bb146956e7989f1ce7a'}
p2 += [k for k, h in PIN262.items() if not (S.sha(os.path.join(ROOT, PL['inputs'][k]['path'])) == h == PL['inputs'][k]['sha256'])]
p2 += ['r4 map ' + st for st in S.STATIONS if S.sha(os.path.join(ROOT, PL['inputs']['r4CollisionMaps'][st]['path'])) != PL['inputs']['r4CollisionMaps'][st]['sha256']]
idx = {r['file']: r['sha256'] for r in csv.DictReader(open(os.path.join(ROOT, W1, 'data', 'p1-file-index.csv'), encoding='utf-8-sig'))}
refs = [r for st in S.STATIONS for p in PL['stations'][st]['pieces'] for r in p['havenReferences']]
p2 += [r['file'] for r in refs if idx.get(r['file']) != r['sha256'] or S.sha(os.path.join(ROOT, r['file'])) != r['sha256']]
check('inputsAtSha', not p2 and len(refs) >= 8, problems=p2[:6], havenReferences=len(refs))
# 3 P0 sources verbatim
p3 = [f for f in P0SRC if not os.path.isfile(os.path.join(SRC, f)) or S.sha(os.path.join(SRC, f)) != S.sha(os.path.join(P0, 'source', f))]
check('p0SourceReusedVerbatim', not p3, problems=p3, files=len(P0SRC))
# 4 structure re-run (exact) + unit tests + independent sampled bound
code = open(os.path.join(SRC, 'w02p1_plan.py'), encoding='utf-8').read(); ns = {'np': np, 'GAP': 3.0}
exec(code[code.index('def pt_tri'):code.index('# ---------------------------------------------------------------- reuse classes')], ns)
t1 = np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0]]], float); tt = lambda b: float(ns['tri_tri'](t1, np.array([b], float))[0])
CASES = [(t1[0] + [0, 0, 1.0], 1.0, 'parallel 1 m'), ([[0.2, 0.2, -1], [0.3, 0.2, 1], [0.2, 0.3, 1]], 0.0, 'edge through face'),
         ([[0.5, -1, 0.5], [0.5, 1, 0.5], [5, 5, 5]], 0.5, 'edge over face'), ([[0.25, 0.25, 2.0], [3, 3, 9], [4, 2, 9]], 2.0, 'vertex above face'),
         ([[2, 0.5, 3], [2, 0.5, -3], [9, 9, 9]], float(np.sqrt(1.25)), 'vertical edge nearest the corner (1, 0, 0)'), ([[0.1, 0.1, 0], [0.6, 0.1, 0], [0.1, 0.6, 0]], 0.0, 'coplanar overlap'),
         ([[10, 10, 0], [11, 10, 0], [10, 11, 0]], float(np.hypot(9.5, 9.5) - 0.0), 'far, coplanar')]
unit = [(name, round(tt(b), 9), want) for b, want, name in CASES]
unit[-1] = (unit[-1][0], unit[-1][1], round(float(np.linalg.norm(np.array([10, 10]) - np.array([0.5, 0.5]))), 9))
p4 = [u[0] for u in unit if abs(u[1] - u[2]) > 1e-6]
PIE = json.load(open(os.path.join(P0, 'data', 'pieces.json'), encoding='utf-8'))['stations']; CON = json.load(open(os.path.join(ROOT, S.SE168, 'contract.json'), encoding='utf-8'))


for st in S.STATIONS:
    G = S.read_obj_groups(os.path.join(P0, 'obj', 'W02_%s_greybox.obj' % st)); s_ = PL['stations'][st]
    T = {p['id']: np.vstack([G['%s__%s' % (p['id'], x)] for x in (p['conceptParts'] or list(p['roles']))]) for p in PIE[st]}
    pv = next(k for k in CON['places'] if k['id'] == st)['protectedOriginalAssemblyBlenderM']; lo, hi = np.array(pv['min']), np.array(pv['max'])
    ids = list(T); got = {}
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            dd = ns['piece_dist'](T[a], T[b])
            if dd <= 3.0:
                got[(a, b)] = round(dd, 3)
    rec = {(e['a'], e['b']): e['distance_m'] for e in s_['edges']}
    if got != rec:
        p4.append('%s edges differ' % st)
    for p in s_['pieces']:
        m = float(np.linalg.norm(np.maximum(np.maximum(lo - T[p['id']].reshape(-1, 3), T[p['id']].reshape(-1, 3) - hi), 0), axis=1).min())
        if abs(round(m, 3) - p['hangarMountDistance_m']) > 1e-9:
            p4.append('%s %s mount' % (st, p['id']))
    for (a, b), dv in rec.items():                                    # lower bound by vertices: no vertex pair can be closer than the exact distance
        VA, VB = T[a].reshape(-1, 3), T[b].reshape(-1, 3)
        vv = min(np.linalg.norm(VA[k:k + 2000, None] - VB[None], axis=2).min() for k in range(0, len(VA), 2000))
        if vv < dv - 2e-3:
            p4.append('%s %s-%s vertex %.3f < exact %.3f' % (st, a, b, vv, dv))
    for k, v in s_['unreachableNearest'].items():
        if abs(round(ns['piece_dist'](T[k], T[v['nearestReachablePiece']], reach=200.0), 3) - v['distance_m']) > 1e-9:
            p4.append('%s %s nearest' % (st, k))
check('structureReproduced', not p4, problems=p4[:6], unitTests=unit, gaps={st: [(e['a'], e['b'], e['distance_m']) for e in PL['stations'][st]['structuralGaps']] for st in S.STATIONS})
# 5 plan consistency
p5 = []
KCLASS = {'K-HangarLink': 'shared-kit', 'K-BerthSign': 'shared-kit', 'K-Container': 'haven-reference', 'K-Tank': 'haven-reference', 'K-Truss': 'haven-reference',
          'K-Beacon': 'haven-reference', 'K-WindowStrip': 'haven-reference', 'K-GreenhouseDrum': 'station-family', 'K-Dish': 'station-family', None: 'station-unique'}
iface_ids = [i['id'] for i in PL['interfaces']]
p5 += [] if iface_ids == ['I-%02d' % n for n in range(1, 11)] else ['interface ids']
p5 += [i['id'] + ' status' for i in PL['interfaces'] if i['main262'] not in ('provided', 'partly') or i['blocksP1Authoring'] is not False or not i['main262Answer']]
K262 = json.load(open(os.path.join(ROOT, PL['inputs']['main262']['path']), encoding='utf-8'))
p5 += [k for k, ck in (('loadingAndLod', 'loadingAndLod'), ('collisionRules', 'collision'), ('materials', 'materials'), ('coordinates', 'coordinates'), ('p1Delivery', 'delivery'))
       if PL[k] != K262[ck]]                                          # values only as copied from the contract
gated = {i['id'] for i in PL['interfaces'] if i['residual']}
for st in S.STATIONS:
    s_ = PL['stations'][st]; ids = [p['id'] for p in s_['pieces']]
    if sorted(ids) != sorted(p['id'] for p in PIE[st]):
        p5.append('%s pieces' % st)
    flat = [k for lv in s_['buildOrder'] for k in lv]
    if sorted(flat) != sorted(ids):
        p5.append('%s build order' % st)
    for p in s_['pieces']:
        want = 'optional' if p['id'] == 'ApproachCrown' else KCLASS.get(p['kit'], 'station-unique')
        if p['reuseClass'] != want:
            p5.append('%s %s class' % (st, p['id']))
        if p['buildAfter'] and p['buildAfter']['from'] not in ids + ['shared hangar']:
            p5.append('%s %s parent' % (st, p['id']))
        want_if = [i['id'] for i in PL['interfaces'] if p['id'] in i['touches'][st]]
        if 'I-01' not in p['interfaces'] or p['interfaces'] != want_if or p['authoringBlockers'] or p['integrationGates'] != [i for i in want_if if i in gated]:
            p5.append('%s %s interfaces' % (st, p['id']))
    for i in PL['interfaces']:
        if not set(i['touches'][st]) <= set(ids):
            p5.append('%s %s touches' % (st, i['id']))
check('planConsistent', not p5, problems=p5[:6])
# 6 frozen inputs
pk = [P0R, W1, S.R4, S.HAVEN_A, S.HAVEN_B, S.FLIGHT01]; fz = []
for rel in pk:
    d = os.path.join(ROOT, rel); bad = [r for r, h in sums_of(d).items() if not os.path.isfile(os.path.join(d, r)) or S.sha(os.path.join(d, r)) != h]
    if bad:
        fz.append([rel, bad[:3]])
check('frozenPackagesUntouched', not fz, problems=fz, packages=len(pk))
# 7 flags and modes
fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if PL.get(k) is not False]; cmf, mx = [], {}
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl += [k for k in ('unrealVerified', 'gpuVerified', 'installed', 'newArt') if m.get(k) is not False] + [k for k in ('cpuOnly', 'prepOnly') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = json.load(open(os.path.join(KIT, 'reports', 'check-modes.json'), encoding='utf-8')); cmf = [k for k, v in cm['modes'].items() if not v['ok']]; mx = cm.get('negativeExits', {})
neg_ok = (not (FROZEN or PACKAGE)) or (len(mx) >= 3 and all(v.get('exit') == 1 for v in mx.values()))
check('flagsAndModes', not fl and not cmf and neg_ok, flags=fl, checkerModesFailed=cmf, mutatedPackages=mx)
# 8 MAIN262 re-derived from the contract, the native run and the P0 OBJ
import re
p8 = []; NAT = json.load(open(os.path.join(ROOT, PL['inputs']['main262Native']['path']), encoding='utf-8')); us = lambda u: np.array([u[1], u[0], u[2]], float) / 100.0
PRISMS = K262['crown']['limitedReserveException']['prismsSiteM']; ENV = K262['routes']['continuousCandidateClearance']
BASE = {k: int(v) for k, v in zip(('meadow', 'relay'), re.search(r'(\d+) meadow /(\d+) relay', K262['collision']['reuse']).groups())}
lb = lambda T_, lo_, hi_: float(np.linalg.norm(np.maximum(np.maximum(np.asarray(lo_) - T_.max(1), T_.min(1) - np.asarray(hi_)), 0), axis=1).min())
for st in S.STATIONS:
    m = PL['stations'][st]['main262']; G = S.read_obj_groups(os.path.join(P0, 'obj', 'W02_%s_greybox.obj' % st))
    T = {p['id']: np.vstack([G['%s__%s' % (p['id'], x)] for x in (p['conceptParts'] or list(p['roles']))]) for p in PIE[st]}
    NS = next(x for x in NAT['stations'] if x['id'] == st)
    CB = {c['id']: (np.minimum(us(c['boundsUEcm']['min']), us(c['boundsUEcm']['max'])), np.maximum(us(c['boundsUEcm']['min']), us(c['boundsUEcm']['max'])), c['visible']) for c in NS['componentsAtBerth']}
    pm = {q['id']: q for q in K262['pieces'][st]}
    same = sorted(pm) == sorted(p['id'] for p in PIE[st]) and all(pm[p['id']]['piece'] == p['piece'] and pm[p['id']]['proposedPivotSiteM'] == p['proposedPivotSiteM'] and
                                                                  all(np.allclose(pm[p['id']]['boundsSiteM'][k], p['boundsSiteM'][k], atol=1e-3) for k in ('min', 'max')) for p in PIE[st])
    if not (same and m['contractPiecesMatchP0']):
        p8.append('%s contract pieces' % st)
    if [(r['id'], r['positionSiteM']) for r in m['mounts']] != [(q['id'], q['positionSiteM']) for q in K262['mounts'][st]] or len(m['mounts']) != 7:
        p8.append('%s mount list' % st)
    for q, r in zip(K262['mounts'][st], m['mounts']):
        p = np.array(q['positionSiteM']); lo, hi, _ = CB[q['support']]
        if q['normalSite'] == [0, 1, 0]:
            w, h = q['maxFaceM']
            good = lo[0] <= p[0] - w / 2 and p[0] + w / 2 <= hi[0] and lo[2] <= p[2] - h / 2 and p[2] + h / 2 <= hi[2] and 0 <= p[1] - hi[1] <= 0.05 + 1e-6 and r['faceInsideHeaderXZ']
        else:
            V = T['ApproachCrown'].reshape(-1, 3); V = V[np.sign(V[:, 0]) == np.sign(p[0])]; pr = [x for x in PRISMS if x['min'][0] <= p[0] <= x['max'][0]]; s = r['strut']; tgt = np.array(s['toSiteM'])
            good = abs(p[2] - hi[2]) <= 0.005 and lo[0] <= p[0] <= hi[0] and lo[1] <= p[1] <= hi[1] and len(pr) == 1 and V[:, 2].min() >= 29.5 - 1e-6 and abs(tgt[2] - V[:, 2].min()) < 2e-3 and \
                float(np.min(np.abs(V[:, 0] - tgt[0]) + np.abs(V[:, 2] - tgt[2]))) < 2e-3 and s['bothEndsInsidePrism'] and \
                all(pr[0]['min'][i] - 1e-3 <= v[i] <= pr[0]['max'][i] + 1e-3 for v in (p, tgt) for i in range(3)) and abs(s['lengthM'] - float(np.hypot(tgt[0] - p[0], tgt[2] - p[2]))) < 2e-3
        if not good:
            p8.append('%s %s' % (st, q['id']))
    if m['budget']['lodBudgetsTriangles'] != K262['loadingAndLod']['lodBudgetsTriangles'][st] or m['budget']['p0Triangles'] != sum(p['triangles'] for p in PIE[st]):
        p8.append('%s budget' % st)
    want_ch = [(q['id'], int(np.ceil(max(np.subtract(q['boundsSiteM']['max'], q['boundsSiteM']['min'])) / 160.0))) for q in K262['pieces'][st]
               if max(np.subtract(q['boundsSiteM']['max'], q['boundsSiteM']['min'])) > 160.0]
    if [(c['id'], c['childChunks']) for c in m['chunks']] != want_ch:
        p8.append('%s chunks' % st)
    cmap = json.load(open(os.path.join(ROOT, PL['inputs']['r4CollisionMaps'][st]['path']), encoding='utf-8'))
    if not (m['collision']['r4Total'] == BASE[st] == sum(len(q['collisionIds']) for q in cmap['parts']) == sum(v['r4Proxies'] for v in m['collision']['perPiece'].values())) or \
            m['collision']['dropWithP0Signs'] != sum(len(q['collisionIds']) for q in cmap['parts'] if q['id'].startswith('berth_sign')) or m['collision']['budget'] != K262['collision']['initialBudgetPerStation']:
        p8.append('%s collision baseline' % st)
    fr = NS['arrivalFrames']; idx = [next(i for i, f in enumerate(fr) if f['positionUEcm'][0] <= 9500.0), int(np.argmin([f['boomCm'] for f in fr])), len(fr) - 1]
    if [c['index'] for c in m['cameraFrames']] != idx or any(np.abs(np.subtract(c['cameraSiteM'], us(fr[i]['cameraSiteUEcm']))).max() > 1e-3 for c, i in zip(m['cameraFrames'], idx)):
        p8.append('%s camera frames' % st)
    vols = {v['kind']: v for v in next(k for k in CON['places'] if k['id'] == st)['newSolidExclusionVolumesBlenderM']}
    for pid, v in m['clearanceLowerBoundsM'].items():
        if abs(v['continuousCandidateClearance'] - lb(T[pid], ENV['min'], ENV['max'])) > 1e-3 or any(abs(v[k] - lb(T[pid], b['min'], b['max'])) > 1e-3 for k, b in vols.items()):
            p8.append('%s %s clearance' % (st, pid))
    fixes = m['structuralFixes']; fx = {frozenset(f['between']) for f in fixes}
    p8 += ['%s gap %s-%s without fix' % (st, e['a'], e['b']) for e in PL['stations'][st]['structuralGaps'] if frozenset((e['a'], e['b'])) not in fx]
    p8 += ['%s floating %s without fix' % (st, c) for c in PL['stations'][st]['floatingComponents']
           if not any(set(f['between']) & set(c) for f in fixes)]
    for f in fixes:
        if f['owner'] == 'Claude (P1)' and 'gapRegionSiteM' in f:
            lo, hi = np.array(f['gapRegionSiteM']['min']), np.array(f['gapRegionSiteM']['max'])
            hits = [k for k, v in list(vols.items()) + [('env', ENV)] if np.all(lo < np.array(v['max'])) and np.all(hi > np.array(v['min']))]
            if hits or f['gapRegionHitsReserves']:
                p8.append('%s %s region hits %s' % (st, f['between'], hits))
    hlf = next(f for f in fixes if f['kind'] == 'hangarEnd'); part = hlf['between'][1].split(' ')[-1]; HL = T['HangarLink']
    near_all = min(lb(HL, lo, hi) for lo, hi, vis in CB.values() if vis)
    if hlf['owner'] != 'Codex decision (I-03)' or abs(lb(HL, CB[part][0], CB[part][1]) - hlf['gapM']) > 1e-3 or near_all < hlf['gapM'] - 1e-3:
        p8.append('%s hangar end' % st)
check('main262Reconciled', not p8, problems=p8[:8], base=BASE)
out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work',
       'scope': 'CPU only (P0 OBJ, json, frozen indexes); no Unreal, no GPU', 'checks': RES}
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
