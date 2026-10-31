# ART-WORLD-02 P1 (Claude): run w02m_verify on the work data (npz) before export. Writes <work>/reports/selfcheck.json.
# Usage: python w02m_selfcheck.py <source-p1 dir> <游戏 root> <work dir>
import sys, os, json, time
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w02m_verify as VF
C262 = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json'), encoding='utf-8'))
BJ = json.load(open(os.path.join(WORK, 'data', 'build.json'), encoding='utf-8')); units = []
for u in BJ['units']:
    lods = []
    for L in u['lods']:
        z = np.load(os.path.join(WORK, L['npz'])); lods.append({'V': z['V'], 'F': z['F'], 'S': z['S'], 'E': z['E']})
    units.append(dict(u, lods=lods))
prop = {st: json.load(open(os.path.join(WORK, 'data', 'collision_%s.json' % st), encoding='utf-8'))['proposals'] for st in ('meadow', 'relay')}
t0 = time.time(); R, D = VF.run(units, prop, C262, VF.load_reserves(ROOT, C262))
os.makedirs(os.path.join(WORK, 'reports'), exist_ok=True)
json.dump({'results': R, 'details': D, 'seconds': round(time.time() - t0, 1)}, open(os.path.join(WORK, 'reports', 'selfcheck.json'), 'w', encoding='utf-8'), indent=1, default=str)
for r in R:
    print('SELF %s %s' % ('PASS' if r['ok'] else 'FAIL', r['check']) + ('' if r['ok'] else '  ' + json.dumps({k: v for k, v in r.items() if k not in ('check', 'ok')}, default=str)[:1500]), flush=True)
print('%d/%d  %.1f s' % (sum(r['ok'] for r in R), len(R), time.time() - t0))
