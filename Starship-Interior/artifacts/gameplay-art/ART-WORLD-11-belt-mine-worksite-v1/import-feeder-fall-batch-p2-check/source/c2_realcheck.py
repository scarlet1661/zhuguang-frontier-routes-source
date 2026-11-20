# Read-only replay of feeder711_fall_cook.py check() on the REAL native readback (engineering batch native + table at 12:44-12:45):
# import-table ids 0-37; fixed + 38 stones + drum: reopen == create, asset path, OBJ SHA (file / input / readback), counts, collision off;
# 40 unique paths; plus the two batch summaries. Writes nothing in the engineering tree. Usage: python c2_realcheck.py <splash dir> <split dir> <out json>
import sys, json, hashlib
from pathlib import Path
sys.dont_write_bytecode = True
SPL, SPLIT, OUT = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
rd = lambda p: json.loads(Path(p).read_bytes()); sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
IMP = SPL / 'batch/import'; t = rd(IMP / 'import-table.json'); ids = sorted(s['id'] for s in t['stones'])
res = {'importTableSHA': sha(IMP / 'import-table.json'), 'stoneIds': {'count': len(ids), 'complete0to37': ids == list(range(38))}, 'objects': [], 'problems': []}
def one(kind, name, folder, asset=None):
    spec, made, again = rd(folder / 'input.json'), rd(folder / 'create.json'), rd(folder / 'reopen.json')
    ok = dict(reopenEqualsCreate=again == made, assetMatches=asset is None or spec['asset'] == made['asset'] == asset, objSha=sha(spec['obj']['path']) == spec['obj']['sha256'] == made['objSHA'],
              countsMatch=made['counts'] == spec['counts'], collisionOff=made['collisionTriangles'] is False and made['simpleColliders'] == 0)
    res['objects'].append(dict(kind=kind, name=name, asset=made['asset'], counts=made['counts'], **ok))
    if not all(ok.values()): res['problems'].append(name)
one('fixed', 'fixed-guard', IMP / 'fixed-guard', t['fixed']['asset'])
one('drum', 'drum', SPLIT / 'drum')
for s in sorted(t['stones'], key=lambda s: s['id']): one('stone', 'ore-%02d' % s['id'], IMP / ('ore-%02d' % s['id']), s['asset'])
res['uniquePaths'] = len({o['asset'] for o in res['objects']}); res['objectCount'] = len(res['objects'])
for ph in ('create', 'reopen'):
    b = rd(IMP / ('batch-%s.json' % ph)); res['batch-' + ph] = dict(ok=b['ok'], completed=b['completed'], expected=b['expected'], pid=b['pid'], failure=b['failure'])
res['pass'] = res['objectCount'] == res['uniquePaths'] == 40 and res['stoneIds']['complete0to37'] and not res['problems'] and all(res['batch-' + p]['ok'] and res['batch-' + p]['completed'] == 39 for p in ('create', 'reopen'))
json.dump(res, open(OUT, 'w'), indent=1); print('REAL_CHECK', json.dumps({k: v for k, v in res.items() if k != 'objects'}))
