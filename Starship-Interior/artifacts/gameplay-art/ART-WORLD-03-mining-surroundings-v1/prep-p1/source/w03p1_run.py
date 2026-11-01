# ART-WORLD-03 P1 preparation (Claude): one reproducible, fail-stop run. Every step must succeed before the next starts; reports go to a
# directory outside prep-p1 and staging-p0; the frozen package is only read.
#   1 frozenP0      staging-p0 SHA256SUMS equals the frozen value and every listed file matches
#   2 prepData      w03_prep_p1.py   (borders, locked nodes, crests / toes, analytic lines, material reuse)
#   3 plan          w03p1_plan.py    (seam normals, per-LOD contours, LOD budgets, material plan, Codex questions)
#   4 baseline      w03p1_lodcheck.py on the frozen P0 FBX as LOD0, mode p0-baseline: must pass
#   5 negatives     the same check with an in-memory defect (moved locked node, over budget, ground under paint raised, seam normal
#                   turned 1 deg): each must exit 1 on its own check
#   6 readme        w03_prep_readme.py (README.md + SHA256SUMS of prep-p1)
# Parameters and relative paths: prep-p1/config/p1_params.json (paths relative to prep-p1).
# Usage: python prep-p1/source/w03p1_run.py --report <dir outside prep-p1 and staging-p0> [--prep DIR] [--p0 DIR] [--root DIR]
import sys, os, json, subprocess, hashlib, time, argparse
SRC = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('--report', required=True); ap.add_argument('--prep', default=os.path.dirname(SRC)); ap.add_argument('--p0'); ap.add_argument('--root')
A = ap.parse_args(); PREP = os.path.realpath(A.prep); CFG = json.load(open(os.path.join(PREP, 'config', 'p1_params.json'), encoding='utf-8'))
# real paths (links / junctions resolved) so a report directory can never point back into prep-p1 or the frozen P0
P0 = os.path.realpath(A.p0 or os.path.join(PREP, CFG['paths']['p0'])); ROOT = os.path.realpath(A.root or os.path.join(PREP, CFG['paths']['root'])); REP = os.path.realpath(A.report)
FROZEN_P0 = CFG['pins']['frozenP0SHA256SUMS']
if not os.path.isfile(os.path.join(ROOT, CFG['pins']['contract'][0])):
    raise SystemExit('root does not resolve to the 游戏 directory: %s' % ROOT)
for d in (PREP, P0):
    if os.path.normcase(os.path.commonpath([d, REP])) == os.path.normcase(d):
        raise SystemExit('reports must stay outside %s' % d)
os.makedirs(REP, exist_ok=True)
if any(os.path.normcase(os.path.commonpath([d, os.path.realpath(REP)])) == os.path.normcase(d) for d in (PREP, P0)):
    raise SystemExit('report directory resolves into an input directory')
sha =lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); log = []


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
extra = sorted(os.path.relpath(os.path.join(dp, f), P0).replace(os.sep, '/') for dp, _, fs in os.walk(P0) for f in fs)
extra = [p for p in extra if p != 'SHA256SUMS' and p not in {r[1] for r in rows}]
step('frozenP0', sha(os.path.join(P0, 'SHA256SUMS')) == FROZEN_P0 and not bad and not extra and sha(os.path.join(ROOT, CFG['pins']['contract'][0])) == CFG['pins']['contract'][1],
     {'SHA256SUMS': FROZEN_P0, 'files': len(rows), 'mismatch': bad[:3], 'unlisted': extra[:3]})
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
