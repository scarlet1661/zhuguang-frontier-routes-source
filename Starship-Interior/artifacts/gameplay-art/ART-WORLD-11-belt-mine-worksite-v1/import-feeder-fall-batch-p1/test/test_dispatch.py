"""Dry run of the two-launch Feeder711 batch without Unreal. Imports the patched feeder711_fall_batch.py unchanged with stand-in modules for
feeder711_splash (out, game), candidate_review (observe_stop_request) and Workflow.resource_budget (reserve). game.run_tool starts the real
bin_bridge_batch.py as a separate python process (one per editor launch) with WF711_BATCH_SCRIPT = stub_bin_bridge.py. Reads the frozen
import-feeder-fall-batch-p0 package (SHA-checked, read-only). Scenarios: full success; failure of ore-17 at reopen; failure of ore-05 at create.
Usage: python test_dispatch.py <dir with patched scripts> <scratch root> <Starship-Unreal-Lab> <out json>"""
import sys, os, json, types, subprocess, contextlib, hashlib, shutil
from pathlib import Path
NEW, ROOT, LAB, OUTJ = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
HERE = Path(__file__).resolve().parent; STUB = HERE / 'stub_bin_bridge.py'
launches, stops = [], []
class Guard:
    FLAGS = ['-nullrhi', '-unattended']
    def idle(self, host): pass
class Game:
    lab = LAB; host = Path('isolated-host'); engine = Path('Engine/Binaries/Win64'); project = 'Release382Assets.uproject'; guard = Guard()
    def read(self, p): return json.loads(Path(p).read_bytes())
    def write(self, p, d): Path(p).write_text(json.dumps(d, indent=1), 'utf8')
    def digest(self, p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    def run_tool(self, args, host, label, outdir, env):
        script = next(a for a in args if a.startswith('-script='))[8:]
        env = dict(env, WF711_BATCH_SCRIPT=str(STUB), PYTHONDONTWRITEBYTECODE='1')
        r = subprocess.run([sys.executable, '-B', script], env=env, capture_output=True, text=True)
        launches.append(dict(label=label, script=Path(script).name, editorExe=Path(args[0]).name, returncode=r.returncode, phaseEnv=env['WF637_PHASE']))
        (Path(outdir) / (label + '.log')).write_text(r.stdout + r.stderr, 'utf8')
        if r.returncode: raise RuntimeError('tool %s exit %d' % (label, r.returncode))
splash = types.ModuleType('feeder711_splash'); splash.out = ROOT / 'unset'; splash.game = Game()
cr = types.ModuleType('candidate_review'); cr.observe_stop_request = lambda: stops.append(1)
wf = types.ModuleType('Workflow'); rb = types.ModuleType('Workflow.resource_budget')
@contextlib.contextmanager
def reserve(kind): yield
rb.reserve = reserve; wf.resource_budget = rb
sys.modules.update({'feeder711_splash': splash, 'candidate_review': cr, 'Workflow': wf, 'Workflow.resource_budget': rb})
sys.path.insert(0, str(NEW)); import feeder711_fall_batch as FB
def scenario(name, fail=None):
    base = ROOT / name; shutil.rmtree(base, ignore_errors=True); FB.WORK = base / 'batch/import'; ledger = base / 'ledger.jsonl'; base.mkdir(parents=True)
    os.environ['FAKE_LEDGER'] = str(ledger); os.environ.pop('FAKE_FAIL', None)
    if fail: os.environ['FAKE_FAIL'] = fail
    n0 = len(launches); FB.prepare(); error = None
    try: FB.native()
    except Exception as e: error = repr(e)
    rows = [json.loads(l) for l in ledger.read_text('utf8').splitlines()] if ledger.exists() else []
    per = {}
    for r in rows: per.setdefault((r['phase'], r['pid']), []).append(r['asset'])
    sums = {p: FB.game.read(FB.WORK / ('batch-%s.json' % p)) for p in ('create', 'reopen') if (FB.WORK / ('batch-%s.json' % p)).exists()}
    return dict(launches=launches[n0:], processes=[dict(phase=k[0], pid=k[1], assets=len(v), distinct=len(set(v))) for k, v in per.items()], error=error,
                summaries={p: dict(ok=s['ok'], completed=s['completed'], expected=s['expected'], failure=None if s['failure'] is None else {k: s['failure'][k] for k in ('name', 'phase', 'asset', 'error')}) for p, s in sums.items()})
rep = {'stopCheckCalledPerNative': None, 'ok': scenario('ok'), 'failReopen': scenario('fail-reopen', 'ore-17:reopen'), 'failCreate': scenario('fail-create', 'ore-05:create')}
rep['stopCheckCalledPerNative'] = len(stops)
ok = rep['ok']; fr = rep['failReopen']; fc = rep['failCreate']
checks = {
 'ok: exactly two editor launches (create, reopen)': [l['label'] for l in ok['launches']] == ['batch-create', 'batch-reopen'] and all(l['script'] == 'bin_bridge_batch.py' for l in ok['launches']),
 'ok: each launch is one process with 39 distinct assets': len(ok['processes']) == 2 and all(p['assets'] == p['distinct'] == 39 for p in ok['processes']),
 'ok: both summaries ok, 39 of 39, no error': ok['error'] is None and all(s['ok'] and s['completed'] == 39 for s in ok['summaries'].values()),
 'failReopen: error names ore-17 and reopen': fr['error'] is not None and 'ore-17' in fr['error'] and 'reopen' in fr['error'],
 'failReopen: create 39 ok, reopen not ok, stopped after 17 of 39': fr['summaries']['create']['ok'] and not fr['summaries']['reopen']['ok'] and fr['summaries']['reopen']['completed'] == 18 and fr['summaries']['reopen']['failure']['name'] == 'ore-17',
 'failCreate: error names ore-05 and create, reopen never launched': fc['error'] is not None and 'ore-05' in fc['error'] and 'create' in fc['error'] and [l['label'] for l in fc['launches']] == ['batch-create'] and 'reopen' not in fc['summaries'],
 'stop check called once per native()': rep['stopCheckCalledPerNative'] == 3}
rep['checks'] = checks; rep['allPassed'] = all(checks.values())
json.dump(rep, open(OUTJ, 'w'), indent=1); print('DRY_OK' if rep['allPassed'] else 'DRY_FAIL', json.dumps(checks, ensure_ascii=False))
