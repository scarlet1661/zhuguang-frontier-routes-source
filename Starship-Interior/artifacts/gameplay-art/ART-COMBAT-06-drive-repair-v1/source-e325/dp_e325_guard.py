# ART-COMBAT-06 E325-01 (Claude): proves the repaired shared-hit check in dp_sim.py.
#   1 the patched dp_sim.py, run again, reproduces the frozen staging-p0/data/sim.json exactly (summary and every sample) - images reused;
#   2 the six original branches pass shared_hit_mismatches();
#   3 three counterexamples on a copy of the frozen summary - branch N's first-hit time +1 s, its struck part, its port output after the
#     hit (0.99) - are each rejected, naming exactly the tampered field; the old one-line assert ("... or True") accepted all three.
# Usage: python dp_e325_guard.py <package dir> <out dir>
import sys, os, json, copy, subprocess
K, OUT = sys.argv[1:3]; SRC = os.path.join(K, 'source-e325'); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import dp_sim as DS
os.makedirs(OUT, exist_ok=True); run, info = {}, {}
def check(k, ok, v=None): run[k] = bool(ok); info[k] = v
frozen = json.load(open(os.path.join(K, 'staging-p0', 'data', 'sim.json'), encoding='utf-8'))
fresh_path = os.path.join(OUT, 'sim-e325.json')
subprocess.run([sys.executable, '-B', os.path.join(SRC, 'dp_sim.py'), fresh_path], check=True, capture_output=True)
fresh = json.load(open(fresh_path, encoding='utf-8'))
check('patched dp_sim.py reproduces the frozen sim.json (summary, samples, thresholds)', all(fresh[k] == frozen[k] for k in frozen),
      [k for k in frozen if fresh.get(k) != frozen[k]])
S = frozen['summary']
check('six original branches pass', sorted(S) == ['A', 'D', 'M', 'N', 'P', 'T'] and DS.shared_hit_mismatches(S) == [], {k: DS.first_hit(v) for k, v in S.items()})


def old_guard(S):
    """the frozen line 280, kept only to show what it accepted (B[k].port for N is the run's final port)"""
    for k in S:
        if not (S[k]['hitT'] == S['A']['hitT'] and abs((S[k]['log'][0]['port'] if k == 'N' else S[k]['log'][0]['port']) - S['A']['log'][0]['port']) < 1e-12 or True): return False
    return True


def tamper(field, value):
    T = copy.deepcopy(S); e = next(e for e in T['N']['log'] if e['kind'] == 'FirstShot')
    e[field] = e[field] + value if field == 't' else value
    if field == 't': T['N']['hitT'] = T['N']['hitT'] + value
    if field == 'plate': T['N']['plate'] = value
    return T


CX = {'time': tamper('t', 1.0), 'part': tamper('plate', 'StarboardDrive'), 'port': tamper('port', 0.99)}
FIELD = {'time': 't', 'part': 'plate', 'port': 'port'}
res = {}
for name, T in CX.items():
    bad = DS.shared_hit_mismatches(T); res[name] = {'mismatches': [list(map(str, b)) for b in bad], 'oldGuardAccepted': old_guard(T)}
    check('counterexample %s rejected, naming only N / %s' % (name, FIELD[name]), [(b[0], b[1]) for b in bad] == [('N', FIELD[name])], res[name])
    check('old guard accepted the %s counterexample (the defect)' % name, old_guard(T))
out = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'info': info, 'counterexamples': res,
       'firstHit': DS.first_hit(S['A']), 'patch': 'source-e325/dp_sim.py: first_hit(), shared_hit_mismatches(); line 280 assert replaced'}
json.dump(out, open(os.path.join(OUT, 'e325-01-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('E325_01 checks', len(run), 'passed', out['passed'], [k for k, v in run.items() if not v])
