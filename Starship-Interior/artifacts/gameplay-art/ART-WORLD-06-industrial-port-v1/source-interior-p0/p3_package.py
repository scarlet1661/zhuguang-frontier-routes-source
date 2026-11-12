# ART-WORLD-06 interior-proposal-p0 (Claude, MAIN495 item 3): packaging. Usage: python p3_package.py <work dir>
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as F
W = sys.argv[1]; W6 = os.path.dirname(HERE); GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(W6)))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); PKG = os.path.join(W6, 'interior-proposal-p0')
TOP = F.guard_top(LAB, ('## MAIN494', '## MAIN495'))
CK = json.load(open(os.path.join(W, 'check-interior.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] == 6; PROP = json.load(open(os.path.join(W, 'proposal.json'), encoding='utf-8'))
files = {'data/proposal.json': os.path.join(W, 'proposal.json'), 'reports/check-interior.json': os.path.join(W, 'check-interior.json'), 'data/scene-report.json': os.path.join(W, 'scene-report.json'), 'blend/W06_interior_proposal.blend': os.path.join(W, 'W06_interior_proposal.blend')}
files |= {'fbx/%s.fbx' % n: os.path.join(W, 'fbx', n + '.fbx') for n in PROP['newPieces']}
files |= {'views/' + v: os.path.join(W, 'views', v) for v in ('W06IP_plan_CPU.png', 'W06IP_counter_CPU.png', 'W06IP_view_bench_CPU.png')}
SRCF = ['p3_layout.py', 'p3_scene.py', 'p3_check.py', 'p3_package.py', 'fbx_raw.py', 'tri_kit.py', 'w6_freeze.py', 'README-interior-p0.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-WORLD-06-industrial-port-v1/interior-proposal-p0', 'task': 'MAIN495 item 3: reviewable greybox proposal of a short trade route in the industrial port (entrance -> counter -> observation bench -> back)', 'dispatch': {'source': 'user message MAIN495 (chat)', 'artRequestsTop': TOP},
       'reused': sum(1 for r in PROP['pieces'] if r['status'] == 'reuse'), 'omitted': PROP['omitted'], 'newPieces': {k: v['triangles'] for k, v in PROP['newPieces'].items()}, 'props': [r['asset'] for r in PROP['pieces'] if r['status'] == 'proposal-prop'],
       'boundaries': ['W06-I3-01 observation view blocked by the window-less terminal shell at the industrial port', 'runtime loads the station interior for outer_hub only', 'door hookup at the industrial port: same positions as 北辰, to be confirmed by engineering'],
       'checks': '%d/%d' % (CK['passed'], CK['total']), 'playable': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-interior-p0.md')); print('P3_PACKAGE_OK', n, 'files SHA256SUMS', s)
