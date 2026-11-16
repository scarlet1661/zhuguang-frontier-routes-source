# ART-WORLD-14 candidate-connections-p0 (Claude, MAIN571 backup): freeze the measured gap table, the recommended connection plan and its diagram once (no mesh).
# Usage: python b4_package.py <work dir>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
PKG = os.path.join(HERE, '..', 'candidate-connections-p0'); TOP = WF.guard_top(LAB, ['## MAIN571'])
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-belt-environment-main571.json'); CT = jl(CONP); assert CT['backup']['noMeshThisRound']
GAPS = jl(os.path.join(WORK, 'gaps.json')); PLAN = jl(os.path.join(WORK, 'connections.json')); assert GAPS['contract']['sha256'] == sha(CONP)
for p in PLAN['proposals']: assert not p['clearance']['insideKeepClearBoxes'], p['id']
files = {'gaps.json': os.path.join(WORK, 'gaps.json'), 'connections.json': os.path.join(WORK, 'connections.json'), 'plan/B4_connections.png': os.path.join(WORK, 'B4_connections.png')}
SRC = ['b4_gaps.py', 'b4_plan.py', 'b4_package.py', 'w6_freeze.py', 'b4_README_connections.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-14-belt-environment-v1/candidate-connections-p0', 'task': 'MAIN571 backup (Claude)', 'attempt': '1 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourceDirectory': 'ART-WORLD-14-belt-environment-v1/source-backup-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'meshes': 0, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
h, n = WF.freeze(os.path.abspath(PKG), files, man, os.path.join(HERE, 'b4_README_connections.md'))
print('FROZEN', os.path.abspath(PKG), 'SHA256SUMS', h, 'files', n)
