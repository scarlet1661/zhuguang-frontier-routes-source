# ART-WORLD-03 P1 terrain r2 (Claude): re-run entry of the r2 candidate package (MAIN279). Read-only on the package and the three
# frozen packages, fail-stop, the report and every new file go outside the packages. Steps:
#   1 package  every package file matches its SHA256SUMS, no extra file; package source/ equals this kit's *.py byte for byte
#   2 trial    w03p1_trial_run.py --work <work> with the package's arguments (far-cap / near-cap / fade): every step passes;
#              --reuse checks an existing work instead (its trial-summary.json: same arguments, every step ok)
#   3 fbx      the 24 FBX hold the package's content: every Geometry array identical except Tangents / Binormals (positions,
#              indices, normals, UVs, material indices), same model / material names and transforms; tangents and binormals within
#              1e-6 (Blender's MikkTSpace can change the last float32 bit between runs); export time and object ids ignored
#   4 reports  lodcheck x3, trialcheck x4, material check: the same per-check verdicts as the package; switch check: same configs
#              and worst pixels within 0.001 px
#   5 farJump  w03p1_far_jump.py on <work>/fbx: the same two places per LOD, every setup within 0.001 px of the package report
#   6 routes   w03p1_route_check.py against --reference (the run-09 work dir; skipped and recorded without it): same verdicts,
#              values within 1 mm
#   7 frozen   staging-p0, prep-p1 and staging-p1-material-sample still match their SHA256SUMS
# Usage: python w03p1_candidate_rerun.py --package <candidate dir> --work <new dir | existing dir with --reuse> [--reference <run-09 work>]
#        --report <json outside the packages>
import sys, os, json, hashlib, subprocess, argparse
import numpy as np
KIT = os.path.dirname(os.path.realpath(__file__)); M = os.path.dirname(KIT); ROOT = os.path.realpath(os.path.join(M, '..', '..', '..', '..'))
P0, PREP, MAT = (os.path.join(M, d) for d in ('staging-p0', 'prep-p1', 'staging-p1-material-sample'))
CONTRACT = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-WORLD-03-terrain-trial-main277.json')
ap = argparse.ArgumentParser(); ap.add_argument('--package', required=True); ap.add_argument('--work', required=True); ap.add_argument('--reuse', action='store_true')
ap.add_argument('--reference'); ap.add_argument('--report', required=True); A = ap.parse_args()
PKG, WORK = os.path.realpath(A.package), os.path.realpath(A.work); REP = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(A.report))), os.path.basename(A.report))
sys.path.insert(0, KIT); sys.path.insert(0, os.path.join(P0, 'source')); sys.dont_write_bytecode = True
import w03p1_fbx_tangents as FT, fbx_raw as FR
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); PY = [sys.executable, '-B', '-X', 'utf8']; LOG = []
under = lambda d, p: os.path.normcase(os.path.commonpath([os.path.realpath(d), p])) == os.path.normcase(os.path.realpath(d))


def finish(code):
    json.dump({'package': os.path.basename(PKG), 'work': os.path.basename(WORK), 'reuse': A.reuse, 'steps': LOG}, open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('W03P1_RERUN', 'PASS' if code == 0 else 'FAIL', flush=True); sys.exit(code)


def step(name, ok, detail):
    LOG.append({'step': name, 'ok': bool(ok), 'detail': detail}); print('%-8s %s %s' % (name, 'OK  ' if ok else 'FAIL', json.dumps(detail, ensure_ascii=False)[:300]), flush=True)
    if not ok:
        finish(1)


def sums(d):
    rows = [l.split('  ', 1) for l in open(os.path.join(d, 'SHA256SUMS'), encoding='utf-8').read().splitlines() if l.strip()]
    files = {os.path.relpath(os.path.join(dp, f), d).replace(os.sep, '/') for dp, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS'}
    return {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS')), 'files': len(rows), 'bad': [p for h, p in rows if not os.path.isfile(os.path.join(d, p)) or sha(os.path.join(d, p)) != h],
            'extra': sorted(files - {p for _, p in rows})}


bad_out = [d for d in (PKG, P0, PREP, MAT) if under(d, REP) or under(d, WORK)]
if bad_out:
    raise SystemExit('the report and the work dir must be outside %s' % bad_out)
# ---- 1 package
pk = sums(PKG); MF = json.load(open(os.path.join(PKG, 'manifest.json'), encoding='utf-8'))
src = {f: sha(os.path.join(PKG, 'source', f)) == sha(os.path.join(KIT, f)) if os.path.isfile(os.path.join(KIT, f)) else False for f in os.listdir(os.path.join(PKG, 'source'))}
step('package', not pk['bad'] and not pk['extra'] and all(src.values()), {'files': pk['files'], 'bad': pk['bad'], 'extra': pk['extra'], 'sourceDiffersFromKit': sorted(f for f, v in src.items() if not v),
                                                                           'hint': 'if the kit has moved on, check out the commit that added this package (manifest.json "kit")'})
TA = MF['trialArgs']
# ---- 2 trial
if A.reuse:
    S = json.load(open(os.path.join(WORK, 'reports', 'trial-summary.json'), encoding='utf-8')); args = {k: S['args'][k] for k in ('far_cap', 'near_cap', 'fade')}
    step('trial', args == {'far_cap': TA['farCap'], 'near_cap': TA['nearCap'], 'fade': TA['fade']} and all(s['ok'] for s in S['steps']), {'reused': True, 'args': args, 'failed': [s['step'] for s in S['steps'] if not s['ok']]})
else:
    r = subprocess.run(PY + [os.path.join(KIT, 'w03p1_trial_run.py'), '--work', WORK, '--far-cap', repr(TA['farCap']), '--near-cap', repr(TA['nearCap']), '--fade', repr(TA['fade'])],
                       capture_output=True, text=True, encoding='utf-8')
    step('trial', r.returncode == 0 and 'W03P1_TRIAL PASS' in r.stdout, {'exit': r.returncode, 'tail': r.stdout.strip().splitlines()[-3:], 'err': r.stderr.strip()[-300:]})
# ---- 3 fbx
res = {}
for e in MF['fbx']:
    pa, pb = os.path.join(PKG, e['file']), os.path.join(WORK, 'fbx', os.path.basename(e['file']))
    if not os.path.isfile(pb):
        res[e['file']] = {'missing': True}; continue
    geo = [d for d in FT.same_except_tangents(pa, pb) if d != '/Geometry']                      # '/Geometry' alone = the object id
    ga, gb = FT.basis(FT.parse(open(pa, 'rb').read())), FT.basis(FT.parse(open(pb, 'rb').read())); ma, mb = FR.model_mesh(pa, e['unit']), FR.model_mesh(pb, e['unit'])
    same_t = ga['T'].shape == gb['T'].shape and ga['B'].shape == gb['B'].shape
    dt = float(max(np.abs(ga['T'] - gb['T']).max(), np.abs(ga['B'] - gb['B']).max())) if same_t else float('inf')
    res[e['file']] = {'geometryDiff': geo, 'tangentMaxAbsDiff': dt, 'materials': ma['materials'] == mb['materials'], 'lcl': ma['lcl'] == mb['lcl'], 'sameBytes': sha(pa) == sha(pb)}
okf = all(not v.get('missing') and not v['geometryDiff'] and v['tangentMaxAbsDiff'] <= 1e-6 and v['materials'] and v['lcl'] for v in res.values())
step('fbx', okf and len(res) == 24, {'files': len(res), 'sameBytes': sum(1 for v in res.values() if v.get('sameBytes')),
                                    'worstTangentDiff': max((v['tangentMaxAbsDiff'] for v in res.values() if 'tangentMaxAbsDiff' in v), default=None),
                                    'failed': {k: v for k, v in res.items() if v.get('missing') or v['geometryDiff'] or v['tangentMaxAbsDiff'] > 1e-6 or not v['materials'] or not v['lcl']}})
# ---- 4 reports
verd = lambda p: {c['check']: c['ok'] for c in json.load(open(p, encoding='utf-8'))['checks']}
names = ['lodcheck-LOD0.json', 'lodcheck-LOD1.json', 'lodcheck-LOD2.json', 'trialcheck.json', 'trialcheck-neg-border.json', 'trialcheck-neg-height.json', 'trialcheck-neg-pitface.json', 'material-check.json']
diff = {n: [k for k in set(verd(os.path.join(PKG, 'reports', n))) | set(verd(os.path.join(WORK, 'reports', n))) if verd(os.path.join(PKG, 'reports', n)).get(k) != verd(os.path.join(WORK, 'reports', n)).get(k)]
        for n in names}
sw = lambda p: {(c['hfovDeg'], c['widthPx'], c['lod']): c['maxPx'] for c in json.load(open(p, encoding='utf-8'))['configs']}
swa, swb = sw(os.path.join(PKG, 'reports', 'switch-check.json')), sw(os.path.join(WORK, 'reports', 'switch-check.json'))
swd = max((abs(swa[k] - swb[k]) for k in swa if k in swb), default=float('inf'))
step('reports', not any(diff.values()) and set(swa) == set(swb) and swd <= 1e-3, {'verdictDiffs': {k: v for k, v in diff.items() if v}, 'switchConfigs': len(swa), 'switchMaxPxDiff': swd})
# ---- 5 far jump
stem = os.path.splitext(REP)[0]; fj = stem + '-far-jump.json'
r = subprocess.run(PY + [os.path.join(KIT, 'w03p1_far_jump.py'), '--fbx', os.path.join(WORK, 'fbx'), '--p0', P0, '--contract', CONTRACT, '--report', fj], capture_output=True, text=True, encoding='utf-8')
ok5, det5 = r.returncode == 0 and os.path.isfile(fj), {'exit': r.returncode, 'err': r.stderr.strip()[-300:], 'report': os.path.basename(fj)}
if ok5:
    J0, J1 = json.load(open(os.path.join(PKG, 'reports', 'far-jump.json'), encoding='utf-8')), json.load(open(fj, encoding='utf-8'))
    for k in J0['lods']:
        a_, b_ = J0['lods'][k], J1['lods'][k]; same = a_['projectedPlace']['pointB'] == b_['projectedPlace']['pointB'] and a_['skylinePlace']['silhouetteB'] == b_['skylinePlace']['silhouetteB']
        d = max(max(abs(x['projectedPx'] - y['projectedPx']), abs(x['skylinePx'] - y['skylinePx'])) for x, y in zip(a_['setups'], b_['setups']))
        det5[k] = {'samePlaces': same, 'maxPxDiff': d, 'allWithin1px': b_['allWithin1px']}; ok5 = ok5 and same and d <= 1e-3 and len(a_['setups']) == len(b_['setups'])
step('farJump', ok5, det5)
# ---- 6 routes
if A.reference:
    rc = stem + '-route-check.json'
    r = subprocess.run(PY + [os.path.join(KIT, 'w03p1_route_check.py'), os.path.realpath(A.reference), WORK, P0, ROOT, repr(TA['fade']), rc], capture_output=True, text=True, encoding='utf-8')
    ok6, det6 = r.returncode == 0 and os.path.isfile(rc), {'exit': r.returncode, 'err': r.stderr.strip()[-300:], 'report': os.path.basename(rc)}
    if ok6:
        R0, R1 = json.load(open(os.path.join(PKG, 'reports', 'route-check.json'), encoding='utf-8')), json.load(open(rc, encoding='utf-8'))
        val = lambda R: [R['lods'][k][g][f] for k in sorted(R['lods']) for g, f in (('rampRoad', 'maxVsFunctionM'), ('protected', 'maxVsReferenceM'), ('preservedVsGG', 'maxM'), ('pitApronAtGG', 'maxM'))]
        d = max(abs(x - y) for x, y in zip(val(R0), val(R1))); det6.update({'verdict': R1['verdict'], 'maxValueDiffM': d}); ok6 = R0['verdict'] == R1['verdict'] and d <= 1e-3
    step('routes', ok6, det6)
else:
    LOG.append({'step': 'routes', 'ok': True, 'detail': {'skipped': 'no --reference (the run-09 work dir) given'}}); print('routes   SKIP (no --reference)', flush=True)
# ---- 7 frozen
fz = {os.path.basename(d): sums(d) for d in (P0, PREP, MAT)}
step('frozen', all(not v['bad'] and not v['extra'] for v in fz.values()) and {k: v['SHA256SUMS'] for k, v in fz.items()} == MF['frozen'], {k: v['SHA256SUMS'] for k, v in fz.items()})
finish(0)
