# ART-WORLD-03 P1 preparation (Claude): one reproducible, fail-stop run. Every step must succeed before the next starts; reports go to a
# directory outside prep-p1 and staging-p0; the frozen package is only read.
#   1 frozenP0      staging-p0 SHA256SUMS equals the frozen value and every listed file matches
#   2 prepData      w03_prep_p1.py   (borders, locked nodes, crests / toes, analytic lines, material reuse)
#   3 plan          w03p1_plan.py    (seam normals, per-LOD contours, LOD budgets, material plan, Codex questions)
#   4 baseline      w03p1_lodcheck.py on the frozen P0 FBX as LOD0, mode p0-baseline: must pass
#   5 negatives     the same check with an in-memory defect (moved locked node, over budget, ground under paint raised, seam normal
#                   turned 1 deg): each must exit 1 on its own check
#   6 readme        w03_prep_readme.py (README.md + SHA256SUMS of prep-p1)
# Usage: python w03p1_run.py <staging-p0 dir> <游戏 root> <prep-p1 dir> <report dir outside>
import sys, os, json, subprocess, hashlib, time
P0, ROOT, PREP, REP = [os.path.abspath(a) for a in sys.argv[1:5]]
FROZEN_P0 = 'd9e6c04315d528c1dfa86cad5fa43518930d13b3561b859e298cd7dcd8d08de0'
for d in (PREP, P0):
    if os.path.commonpath([d, REP]) == d:
        raise SystemExit('reports must stay outside %s' % d)
os.makedirs(REP, exist_ok=True); SRC = os.path.dirname(os.path.abspath(__file__)); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); log = []


def step(name, ok, detail):
    log.append({'step': name, 'ok': bool(ok), 'detail': detail}); print('%-10s %s %s' % (name, 'OK  ' if ok else 'FAIL', str(detail)[:160]), flush=True)
    if not ok:
        json.dump({'ok': False, 'steps': log}, open(os.path.join(REP, 'run-summary.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        raise SystemExit('stopped at %s' % name)


def run(script, *args):
    r = subprocess.run([sys.executable, os.path.join(SRC, script), *args], capture_output=True, text=True, encoding='utf-8')
    return r.returncode, (r.stdout + r.stderr)[-1500:]


t0 = time.time()
rows = [l.split('  ', 1) for l in open(os.path.join(P0, 'SHA256SUMS'), encoding='utf-8').read().splitlines() if l.strip()]
bad = [p for h, p in rows if sha(os.path.join(P0, p)) != h]
step('frozenP0', sha(os.path.join(P0, 'SHA256SUMS')) == FROZEN_P0 and not bad, {'SHA256SUMS': FROZEN_P0, 'files': len(rows), 'mismatch': bad[:3]})
c, o = run('w03_prep_p1.py', P0, ROOT, PREP); step('prepData', c == 0, o.strip().splitlines()[-1] if o.strip() else c)
c, o = run('w03p1_plan.py', P0, ROOT, PREP); step('plan', c == 0, o.strip().splitlines()[-1] if o.strip() else c)
base = ['--lod', '0', '--fbx', os.path.join(P0, 'fbx'), '--prep', PREP, '--p0', P0, '--root', ROOT, '--mode', 'p0-baseline']
c, o = run('w03p1_lodcheck.py', *base, '--report', os.path.join(REP, 'lodcheck-p0-baseline.json')); step('baseline', c == 0, o.strip().splitlines()[-1])
neg = {}
for mut, want in (('locked', 'lockedNodes'), ('budget', 'budget'), ('paint', 'paintGap'), ('normal', 'seamNormals')):
    rp = os.path.join(REP, 'lodcheck-neg-%s.json' % mut); c, o = run('w03p1_lodcheck.py', *base, '--mutate', mut, '--report', rp)
    failed = [x['check'] for x in json.load(open(rp, encoding='utf-8'))['checks'] if x['enforced'] and not x['ok']]; neg[mut] = {'exit': c, 'failed': failed, 'expected': want}
step('negatives', all(v['exit'] == 1 and v['expected'] in v['failed'] for v in neg.values()), neg)
c, o = run('w03_prep_readme.py', PREP, REP); step('readme', c == 0, o.strip().splitlines()[-1] if o.strip() else c)
json.dump({'ok': True, 'seconds': round(time.time() - t0, 1), 'prepSHA256SUMS': sha(os.path.join(PREP, 'SHA256SUMS')), 'steps': log},
          open(os.path.join(REP, 'run-summary.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('W03P1_RUN OK', sha(os.path.join(PREP, 'SHA256SUMS')), flush=True)
