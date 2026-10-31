# ART-WORLD-02 validator (Claude): read only, CPU; exit 1 on any failure, 2 when the report path is refused. Recomputes from the frozen
# inputs and the package:
#   1 files            deliverables present
#   2 references       StellarEnvironment168 contract / r4 concept / current-world / 006A / 006B / FLIGHT-01 inputs at their recorded SHA
#   3 conceptSizes     every r4 concept part used exactly once, its greybox triangles equal to the r4 OBJ (sizes unchanged, < 0.1 mm)
#   4 reserves         exact triangle / box test against the three reserves of each station = 0 hits, with positive controls (a triangle
#                      inside each reserve must be found)
#   5 clearance        independent random surface samples reproduce the recorded minimum distances (<= 1 m); crown >= 6 m from the
#                      outbound corridor and >= 1 m above the original assembly
#   6 identity         silhouette IoU recomputed from the packaged diagnostic renders equals data/identity.json
#   7 pending          sockets / collision / load range listed as pending, no numeric values set for them on any piece
#   8 frozen           every frozen input package matches its SHA256SUMS
#   9 contractData     MAIN260 files: station-layouts baseline = the r4 concept bounds, proposed pieces cover every baseline part, the only
#                      added geometry is the optional crown; parts-reuse sources at their SHA; approach-shots 2 groups per station, each a
#                      first / third person pair recomputed from the camera conventions; exactly 8 default keyframes, diagnostics apart
#  10 flagsAndModes    manifest flags false, report modes and mutated packages (frozen / package mode)
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python w02_check.py <staging or work dir> <游戏 root> [--package] [--report <file>]
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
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
SRC = os.path.join(KIT, 'source') if os.path.isdir(os.path.join(KIT, 'source')) else os.path.join(os.path.dirname(KIT), 'source')
sys.path.insert(0, SRC)
import w02_spec as S
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def sums_of(d):
    return {l[66:]: l[:64] for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()}


J = lambda *p: json.load(open(os.path.join(KIT, *p), encoding='utf-8'))
P, CL, ID = J('data', 'pieces.json'), J('data', 'clearance.json')['stations'], J('data', 'identity.json')
LAYOUT, REUSE, SHOTS = J('data', 'station-layouts.json'), J('data', 'parts-reuse.json'), J('data', 'approach-shots.json')
VIEWS = ['%s_%s' % (s, v) for s in ('haven_ref', 'meadow', 'relay') for v in ('far6km', 'mid1500', 'gate300', 'final120', 'plan', 'side', 'front')] + \
        ['%s_%s_nocrown' % (s, v) for s in S.STATIONS for v in ('gate300', 'final120', 'front')] + \
        ['%s_%s_dragged' % (s, g[0]) for s in S.STATIONS for g in S.SHOT_GROUPS]
KEYS = ['%s_%s_%s' % (s, g[0], t) for s in S.STATIONS for g in S.SHOT_GROUPS for t in ('cp', 'ext')]
# 1 files
need = ['data/%s.json' % n for n in ('pieces', 'clearance', 'identity', 'station-layouts', 'parts-reuse', 'approach-shots')] + ['obj/W02_%s_greybox.obj' % s for s in S.STATIONS] + \
       ['diagnostic/%s.png' % v for v in VIEWS] + ['previews/%s.png' % k for k in KEYS] + ['previews/W02-1-keyframes.png', 'previews/W02-2-diagnostic.png'] + \
       ['blend/ART-WORLD-02_near_stations_greybox.blend']
if FROZEN or PACKAGE:
    need += ['README.md', 'manifest.json', 'data/reuse-sources.json', 'reports/check-modes.json'] + \
            ['source/%s.py' % n for n in ('w02_spec', 'w02_assemble', 'w02_blend', 'w02_boards', 'w02_check', 'package_w02')]
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
check('filesPresent', not mis, missing=mis[:8], required=len(need))
# 2 references
p2 = []
if C_ := P['sources']['contract']:
    if S.sha(os.path.join(ROOT, C_['path'])) != C_['sha256']:
        p2.append('StellarEnvironment168 contract changed')
for c in P['sources']['concept']:
    if S.sha(os.path.join(ROOT, c['path'])) != c['sha256'] or sums_of(os.path.join(ROOT, S.R4)).get(c['path'][len(S.R4) + 1:]) != c['sha256']:
        p2.append(c['path'])
if os.path.isfile(os.path.join(KIT, 'data', 'reuse-sources.json')):
    for r in J('data', 'reuse-sources.json')['files']:
        if not os.path.isfile(os.path.join(ROOT, r['path'])) or S.sha(os.path.join(ROOT, r['path'])) != r['sha256']:
            p2.append(r['path'])
check('referencesAtRecordedSha', not p2, problems=p2[:6])
# 3 concept sizes unchanged
p3 = []
for st in S.STATIONS:
    R4G = S.read_obj_groups(os.path.join(ROOT, S.R4, 'data', '%s_mesh.obj' % st)); GB = S.read_obj_groups(os.path.join(KIT, 'obj', 'W02_%s_greybox.obj' % st))
    used = [p for pc in P['stations'][st] for p in pc['conceptParts']]
    if sorted(used) != sorted(R4G) or len(set(used)) != len(used):
        p3.append('%s part mapping' % st)
    for pc in P['stations'][st]:
        for part in pc['conceptParts']:
            g = GB.get('%s__%s' % (pc['id'], part))
            if g is None or g.shape != R4G[part].shape or np.abs(g - R4G[part]).max() > 1e-4:
                p3.append('%s/%s' % (st, part))
check('conceptSizesUnchanged', not p3, problems=p3[:6])


# 4 reserves (exact SAT) with positive controls
def tri_box(T, lo, hi):
    c = (np.asarray(lo) + np.asarray(hi)) / 2; h = (np.asarray(hi) - np.asarray(lo)) / 2; v = T - c; ok = np.ones(len(T), bool)
    for i in range(3):
        ok &= ~((v[:, :, i].min(1) > h[i]) | (v[:, :, i].max(1) < -h[i]))
    e = [v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]]; n = np.cross(e[0], e[1]); ok &= ~(np.abs((n * v[:, 0]).sum(1)) > np.abs(n) @ h)
    for ed in e:
        for i in range(3):
            a = np.zeros(3); a[i] = 1.0; ax = np.cross(ed, a); p = np.einsum('nkj,nj->nk', v, ax); r = np.abs(ax) @ h
            ok &= ~((p.min(1) > r) | (p.max(1) < -r))
    return ok


CON = json.load(open(os.path.join(ROOT, S.SE168, 'contract.json'), encoding='utf-8')); PL = {p['id']: p for p in CON['places']}
p4, ctrl = [], []
for st in S.STATIONS:
    allT = np.vstack(list(S.read_obj_groups(os.path.join(KIT, 'obj', 'W02_%s_greybox.obj' % st)).values()))
    for k in PL[st]['newSolidExclusionVolumesBlenderM']:
        lo, hi = np.array(k['min'], float), np.array(k['max'], float); hits = int(tri_box(allT, lo, hi).sum())
        if hits:
            p4.append('%s %s %d' % (st, k['kind'], hits))
        m = (lo + hi) / 2; probe = np.array([[m, m + [0.5, 0, 0], m + [0, 0.5, 0]], [hi + 0.3, hi + [0.3, 0.3, 1.3], hi + [1.3, 0.3, 0.3]]])   # inside, outside
        ctrl.append(bool(tri_box(probe, lo, hi)[0]) and not bool(tri_box(probe, lo, hi)[1]))
check('reservesZeroHits', not p4 and all(ctrl), problems=p4, positiveControlsPassed='%d/%d' % (sum(ctrl), len(ctrl)))
# 5 clearance recompute (independent random samples)
p5 = []; rng = np.random.default_rng(606)
for st in S.STATIONS:
    GB = S.read_obj_groups(os.path.join(KIT, 'obj', 'W02_%s_greybox.obj' % st)); rec = {c['piece']: c['minDistance_m'] for c in CL[st]['pieces']}
    res = {k['kind']: (np.array(k['min']), np.array(k['max'])) for k in PL[st]['newSolidExclusionVolumesBlenderM']}
    for pc in P['stations'][st]:
        T = np.vstack([GB['%s__%s' % (pc['id'], s)] for s in (pc['conceptParts'] or list(pc['roles']))])
        area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; n = np.clip((area / 1.0).astype(int) + 4, 4, 4000)
        idx = np.repeat(np.arange(len(T)), n); w = rng.dirichlet([1, 1, 1], len(idx)); Pt = np.vstack([np.einsum('kj,kjc->kc', w, T[idx]), T.reshape(-1, 3)])
        for kind, (lo, hi) in res.items():
            dmin = float(np.linalg.norm(np.maximum(np.maximum(lo - Pt, Pt - hi), 0), axis=1).min())
            if abs(dmin - rec[pc['piece']][kind]) > 1.0:
                p5.append('%s %s %s rec %.2f now %.2f' % (st, pc['id'], kind, rec[pc['piece']][kind], dmin))
        if pc['id'] == 'ApproachCrown' and (rec[pc['piece']]['automatic-outbound-corridor'] < 6.0 or rec[pc['piece']]['original-assembly-preserve'] < 1.0):
            p5.append('%s crown margins' % st)
check('clearanceReproduced', not p5, problems=p5[:6])
# 6 identity
p6 = []
alpha = lambda n: np.asarray(Image.open(os.path.join(KIT, 'diagnostic', n + '.png')).convert('RGBA'))[..., 3] > 127
for v, rec in ID['views'].items():
    m = {s: alpha('%s_%s' % (s, v)) for s in ('haven_ref', 'meadow', 'relay')}
    for k, (a, b) in {'meadow_relay': ('meadow', 'relay'), 'meadow_haven': ('meadow', 'haven_ref'), 'relay_haven': ('relay', 'haven_ref')}.items():
        u = (m[a] | m[b]).sum(); val = round(float((m[a] & m[b]).sum() / u), 4) if u else None
        if val != rec['iou'][k]:
            p6.append('%s %s' % (v, k))
check('identityReproduced', not p6, problems=p6, iouMeadowRelay={v: r['iou']['meadow_relay'] for v, r in ID['views'].items()})
# 7 pending - nothing set
p7 = [k for k in ('sockets', 'collision', 'loadRange') if k not in {x['item'] for x in P['pending']}]
bad_keys = ('socket', 'collision', 'lod', 'load', 'range', 'distance')
p7 += ['%s/%s %s' % (st, pc['id'], k) for st in S.STATIONS for pc in P['stations'][st] for k in pc if any(b in k.lower() for b in bad_keys)]
check('pendingNotSet', not p7, problems=p7[:6], pending=[x['item'] for x in P['pending']])
# 8 frozen inputs
pk = [S.R4, S.HAVEN_A, S.HAVEN_B, S.FLIGHT01]; fz = []
for rel in pk:
    d = os.path.join(ROOT, rel); bad = [r for r, h in sums_of(d).items() if not os.path.isfile(os.path.join(d, r)) or S.sha(os.path.join(d, r)) != h]
    if bad:
        fz.append([rel, bad[:3]])
check('frozenPackagesUntouched', not fz, problems=fz, packages=len(pk))
# 9 MAIN260 contract data
p9 = [] if S.sha(os.path.join(ROOT, S.MAIN260[0])) == S.MAIN260[1] and LAYOUT['contracts']['main260']['sha256'] == S.MAIN260[1] else ['MAIN260 contract SHA']
for st in S.STATIONS:
    cm = {p['id']: p for p in json.load(open(os.path.join(ROOT, S.R4, 'data', '%s_collision-map.json' % st), encoding='utf-8'))['parts']}
    L = LAYOUT['stations'][st]; base = {b['part']: b for b in L['baseline']['parts']}
    if set(base) != set(cm) or any(base[k]['boundsSiteM']['min'] != cm[k]['boundsSiteM'][0] or base[k]['boundsSiteM']['max'] != cm[k]['boundsSiteM'][1] for k in cm):
        p9.append('%s baseline != r4 concept' % st)
    covered = [p for pc in L['proposed']['pieces'] for p in pc['conceptParts']]
    if sorted(covered) != sorted(cm):
        p9.append('%s proposed pieces do not cover the baseline exactly once' % st)
    added = [d for d in L['differences'] if d['type'] != 'regroup']
    if len(added) != 1 or not added[0]['piece'].endswith('ApproachCrown') or not all(pc['proposal'] == pc['piece'].endswith('ApproachCrown') for pc in L['proposed']['pieces']):
        p9.append('%s differences' % st)
    if {r['kind'] for r in L['reserves']} != {'original-assembly-preserve', 'automatic-outbound-corridor', 'legacy-opposite-approach-preserve'} or not L['pending']:
        p9.append('%s reserves / pending' % st)
    for r in REUSE['stations'][st]:
        if not r['status'] or any(S.sha(os.path.join(ROOT, s_['path'])) != s_['sha256'] for s_ in r['sources']) or ('REUSE' in r['status']) == r['piece'].endswith('ApproachCrown'):
            p9.append('%s reuse %s' % (st, r['piece']))
    G = SHOTS['stations'][st]['groups']
    if [g['id'] for g in G] != [g[0] for g in S.SHOT_GROUPS]:
        p9.append('%s shot groups' % st)
    for g, sg in zip(G, S.SHOT_GROUPS):
        cams = S.cameras(sg[2], dragged=True)
        for key, ck in (('firstPerson', 'firstPerson'), ('thirdPerson', 'thirdPersonDefault')):
            c = g['default'][key]
            if np.abs(np.array(c['position']) - cams[ck]['position']).max() > 1e-6 or np.abs(np.array(c['rotation']) - cams[ck]['rotation']).max() > 1e-9 or c['fovHDeg'] != cams[ck]['fovHDeg'] or not c.get('source'):
                p9.append('%s %s %s camera' % (st, g['id'], key))
        if g['diagnostic']['thirdPersonDragged']['orbitYawRad'] == S.ORBIT['yawRad'] or not g['ship'].get('source'):
            p9.append('%s %s diagnostic / source' % (st, g['id']))
keys = sorted(n for n in os.listdir(os.path.join(KIT, 'previews')) if n.endswith(('_cp.png', '_ext.png')))
p9 += [] if keys == sorted(k + '.png' for k in KEYS) and len(keys) == 8 and not any(n.endswith('_dragged.png') for n in os.listdir(os.path.join(KIT, 'previews'))) else ['keyframes: %d' % len(keys)]
check('contractData', not p9, problems=p9[:6], keyframes=len(keys))
# 10 flags and modes
fl, cmf, mx = [], [], {}
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False] + [k for k in ('cpuOnly', 'prototypeOnly') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = json.load(open(os.path.join(KIT, 'reports', 'check-modes.json'), encoding='utf-8')); cmf = [k for k, v in cm['modes'].items() if not v['ok']]; mx = cm.get('negativeExits', {})
neg_ok = (not (FROZEN or PACKAGE)) or (len(mx) >= 3 and all(v.get('exit') == 1 for v in mx.values()))
check('flagsAndModes', not fl and not cmf and neg_ok, flags=fl, checkerModesFailed=cmf, mutatedPackages=mx)
out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work',
       'scope': 'CPU only (OBJ, PNG, json); no Unreal, no GPU', 'checks': RES}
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
