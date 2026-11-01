# ART-WORLD-03 P1 terrain trial (Claude): one-command, fail-stop trial of the P1 terrain tool chain on the P0 layout, in its own
# work directory (not a delivery; nothing frozen is written).
#   1 frozen    staging-p0, prep-p1 and staging-p1-material-sample match their SHA256SUMS (every file, no extra file); P0 matches the pin
#   2 guard     the work directory resolves (real path, links followed) outside every frozen package and kit folder, and is new or empty
#   3 base      frozen staging-p0/source/w03_build.py rebuilds the P0 formula units into <work>/base
#   4 lods      w03p1_terrain.py in background Blender (freight-art-v132/run_bl.ps1): LOD0 / LOD1 / LOD2 of the 8 chunks + FBX
#   5 checks    prep-p1/source/w03p1_lodcheck.py --mode p1 on each LOD against the frozen plan (reports in <work>/reports); failures recorded
#     budgets   the triangles each chunk needed -> proposed per-chunk budgets (copy <work>/prep-proposed, frozen prep-p1 untouched) within
#               the lodCapRatio totals; the same LOD checks again against that proposal
#   6 extra     w03p1_trialcheck.py on all LODs (border identity, dense height error, pit chords / faces, 石脊 crest) + 3 tampered runs
#   7 frozen    the three packages are re-checked unchanged; <work>/reports/trial-summary.json
# Usage: python w03p1_trial_run.py --work <new trial dir> [--far-cap 2.0 | 1.0]
import sys, os, json, hashlib, subprocess, argparse, time, shutil
KIT = os.path.dirname(os.path.realpath(__file__)); M = os.path.dirname(KIT); ROOT = os.path.realpath(os.path.join(M, '..', '..', '..', '..'))
P0, PREP, MAT = (os.path.join(M, d) for d in ('staging-p0', 'prep-p1', 'staging-p1-material-sample'))
PWSH = r'C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe'
RUNBL = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'run_bl.ps1')
ap = argparse.ArgumentParser(); ap.add_argument('--work', required=True)
ap.add_argument('--far-cap', type=float, default=2.0, help='far chunks: cap as a multiple of the plan budget (1.0 = hold the plan, report the error)')
A = ap.parse_args(); WORK = os.path.realpath(A.work)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); LOG = []


def step(name, ok, detail):
    LOG.append({'step': name, 'ok': bool(ok), 'detail': detail}); print('%-8s %s %s' % (name, 'OK  ' if ok else 'FAIL', json.dumps(detail, ensure_ascii=False)[:300]), flush=True)
    if not ok and name not in ('checks', 'budgets', 'checksProposed', 'extra', 'negatives'):
        dump(); raise SystemExit('trial stopped at %s' % name)


def dump():
    if os.path.isdir(os.path.join(WORK, 'reports')):
        json.dump({'note': 'P1 terrain tool-chain trial on the P0 layout; not formal geometry, not a delivery', 'farCapOfPlan': A.far_cap, 'steps': LOG},
                  open(os.path.join(WORK, 'reports', 'trial-summary.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def frozen():
    out = {}
    for d in (P0, PREP, MAT):
        rows = [l.split('  ', 1) for l in open(os.path.join(d, 'SHA256SUMS'), encoding='utf-8').read().splitlines() if l.strip()]
        files = {os.path.relpath(os.path.join(dp, f), d).replace(os.sep, '/') for dp, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS'}
        bad = [p for h, p in rows if not os.path.isfile(os.path.join(d, p)) or sha(os.path.join(d, p)) != h]
        out[os.path.basename(d)] = {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS')), 'files': len(rows), 'bad': bad, 'extra': sorted(files - {p for _, p in rows})}
    cfg = json.load(open(os.path.join(PREP, 'config', 'p1_params.json'), encoding='utf-8'))
    ok = all(not v['bad'] and not v['extra'] for v in out.values()) and out['staging-p0']['SHA256SUMS'] == cfg['pins']['frozenP0SHA256SUMS']
    return ok, out


ok, det = frozen(); step('frozen', ok, det); before = det
inside = [d for d in (P0, PREP, MAT, os.path.join(M, 'source'), os.path.join(M, 'source-p1mat'), KIT)
          if os.path.normcase(os.path.commonpath([os.path.realpath(d), WORK])) == os.path.normcase(os.path.realpath(d))]
fresh = not os.path.exists(WORK) or not os.listdir(WORK)
step('guard', not inside and fresh, {'work': WORK, 'insideFrozenOrKit': inside, 'newOrEmpty': fresh})
for d in ('base', 'reports'):
    os.makedirs(os.path.join(WORK, d), exist_ok=True)
t = time.time(); r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(P0, 'source', 'w03_build.py'), os.path.join(P0, 'source'), ROOT, os.path.join(WORK, 'base')],
                                    capture_output=True, text=True, encoding='utf-8')
step('base', r.returncode == 0 and 'W03_BUILD' in r.stdout, {'exit': r.returncode, 'out': r.stdout.strip()[-200:], 'err': r.stderr.strip()[-300:], 'seconds': round(time.time() - t)})
t = time.time(); blog = os.path.join(WORK, 'bl_terrain.log')
r = subprocess.run([PWSH, '-NoProfile', '-File', RUNBL, '-Script', os.path.join(KIT, 'w03p1_terrain.py'), '-Log', blog,
                    '-ScriptArgs', '|'.join([os.path.join(P0, 'source'), PREP, WORK, ROOT, repr(A.far_cap)])], capture_output=True, text=True, encoding='utf-8')
txt = open(blog, encoding='utf-8', errors='replace').read() if os.path.isfile(blog) else ''
step('lods', r.returncode == 0 and 'exit 0' in r.stdout and 'W03P1_TERRAIN_OK' in txt,
     {'runbl': r.stdout.strip()[-120:], 'tail': [l for l in txt.splitlines() if 'Error' in l or 'W03P1_TERRAIN' in l or 'SystemExit' in l][-6:], 'seconds': round(time.time() - t)})
res = {}
for lod in (0, 1, 2):
    rep = os.path.join(WORK, 'reports', 'lodcheck-LOD%d.json' % lod)
    r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(PREP, 'source', 'w03p1_lodcheck.py'), '--lod', str(lod), '--fbx', os.path.join(WORK, 'fbx'), '--prep', PREP,
                        '--p0', P0, '--root', ROOT, '--report', rep, '--mode', 'p1'], capture_output=True, text=True, encoding='utf-8')
    j = json.load(open(rep, encoding='utf-8')) if os.path.isfile(rep) else {'checks': []}
    res['LOD%d' % lod] = {'exit': r.returncode, 'failed': [c['check'] for c in j['checks'] if c.get('enforced', True) and not c['ok']],
                          'passed': sum(1 for c in j['checks'] if c.get('enforced', True) and c['ok']), 'err': r.stderr.strip()[-300:]}
step('checks', all(v['exit'] == 0 for v in res.values()), res)
# budgets the chunks needed at the trial tolerances -> a proposed per-chunk plan (a copy of prep-p1 in the work dir; prep-p1 itself
# is frozen) checked against the lodCapRatio totals, then the same LOD checks against that proposal
TL = json.load(open(os.path.join(WORK, 'data', 'trial-lods.json'), encoding='utf-8')); need = {(c['unit'], c['lod']): c['triangles'] for c in TL['chunks'] if 'unit' in c}
LPF = json.load(open(os.path.join(PREP, 'data', 'lod-plan.json'), encoding='utf-8')); cfg = json.load(open(os.path.join(PREP, 'config', 'p1_params.json'), encoding='utf-8'))
prop = json.loads(json.dumps(LPF)); rows = {}
for u in prop['units']:
    for lod in (1, 2):
        u['LOD%d' % lod] = -(-need[(u['unit'], lod)] // 50) * 50          # rebalanced both ways: what each chunk needed, rounded up to 50
    rows[u['unit']] = {'plan': [x['LOD%d' % k] for x in LPF['units'] if x['unit'] == u['unit'] for k in (0, 1, 2)], 'needed': [need[(u['unit'], k)] for k in (0, 1, 2)],
                       'proposed': [u['LOD%d' % k] for k in (0, 1, 2)]}
caps = {}
for g in ('Near', 'Far'):
    p0 = sum(u['LOD0'] for u in LPF['units'] if '_%s_' % g in u['unit'])
    for lod in (1, 2):
        tot = sum(u['LOD%d' % lod] for u in prop['units'] if '_%s_' % g in u['unit']); caps['%s LOD%d' % (g, lod)] = {'proposed': tot, 'cap': int(cfg['lodCapRatio'][lod] * p0), 'ok': tot <= cfg['lodCapRatio'][lod] * p0}
prop['proposalNote'] = 'TRIAL PROPOSAL (Claude, w03p1_trial_run.py): per-chunk LOD1 / LOD2 budgets = triangles needed at the trial tolerances, rounded up to 50 (rebalanced up and down); not adopted until Codex decides'
PP = os.path.join(WORK, 'prep-proposed'); shutil.copytree(PREP, PP); json.dump(prop, open(os.path.join(PP, 'data', 'lod-plan.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
json.dump({'units': rows, 'caps': caps}, open(os.path.join(WORK, 'reports', 'budget-proposal.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
step('budgets', all(v['ok'] for v in caps.values()), {'caps': caps, 'units': rows})
resp = {}
for lod in (0, 1, 2):
    rep = os.path.join(WORK, 'reports', 'lodcheck-proposed-LOD%d.json' % lod)
    r = subprocess.run([sys.executable, '-B', '-X', 'utf8', os.path.join(PREP, 'source', 'w03p1_lodcheck.py'), '--lod', str(lod), '--fbx', os.path.join(WORK, 'fbx'), '--prep', PP,
                        '--p0', P0, '--root', ROOT, '--report', rep, '--mode', 'p1'], capture_output=True, text=True, encoding='utf-8')
    j = json.load(open(rep, encoding='utf-8')) if os.path.isfile(rep) else {'checks': []}
    resp['LOD%d' % lod] = {'exit': r.returncode, 'failed': [c['check'] for c in j['checks'] if c.get('enforced', True) and not c['ok']], 'err': r.stderr.strip()[-300:]}
step('checksProposed', all(v['exit'] == 0 for v in resp.values()), resp)
TC = [sys.executable, '-B', '-X', 'utf8', os.path.join(KIT, 'w03p1_trialcheck.py'), '--fbx', os.path.join(WORK, 'fbx'), '--prep', PREP, '--p0', P0, '--root', ROOT, '--report']
ext = {}
for mut, want in (('none', None), ('border', 'borderIdentity'), ('height', 'heightVsLod0'), ('pitface', 'pitFaceAngle')):
    rep = os.path.join(WORK, 'reports', 'trialcheck%s.json' % ('' if mut == 'none' else '-neg-' + mut))
    r = subprocess.run(TC + [rep, '--mutate', mut], capture_output=True, text=True, encoding='utf-8')
    j = json.load(open(rep, encoding='utf-8')) if os.path.isfile(rep) else {'checks': []}
    failed = [c['check'] for c in j['checks'] if c.get('enforced', True) and not c['ok']]
    ext[mut] = {'exit': r.returncode, 'failed': failed, 'ok': r.returncode == 0 if want is None else (r.returncode == 1 and want in failed), 'err': r.stderr.strip()[-300:]}
step('extra', ext['none']['ok'], ext['none']); step('negatives', all(v['ok'] for k, v in ext.items() if k != 'none'), {k: v for k, v in ext.items() if k != 'none'})
ok, det = frozen(); step('frozen2', ok and det == before, {k: v['SHA256SUMS'] for k, v in det.items()})
dump(); print('W03P1_TRIAL', 'PASS' if all(s['ok'] for s in LOG) else 'RECORDED_FAILURES', flush=True)
sys.exit(0 if all(s['ok'] for s in LOG) else 1)
