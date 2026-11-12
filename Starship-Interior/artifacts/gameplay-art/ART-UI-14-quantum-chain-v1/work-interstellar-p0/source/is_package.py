# ART-UI-14 work-interstellar-p0 (Claude, MAIN495 item 4): packaging. Usage: python is_package.py <work dir>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as F
W = sys.argv[1]; UI14 = os.path.dirname(HERE); GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(UI14)))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); PKG = os.path.join(UI14, 'work-interstellar-p0')
TOP = F.guard_top(LAB, ('## MAIN494', '## MAIN495'))
CK = json.load(open(os.path.join(W, 'interstellar-check.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] == 19 and not CK['errors'] and len(CK['frames']) == 8
files = {'adapter.js': os.path.join(HERE, 'adapter.js'), 'fixture.json': os.path.join(HERE, 'fixture.json'), 'interstellar-sample.html': os.path.join(W, 'interstellar-sample.html'), 'fields.json': os.path.join(W, 'fields.json'), 'interstellar-check.json': os.path.join(W, 'interstellar-check.json')}
files |= {f: os.path.join(W, *f.split('/')) for f in CK['frames']}
SRCF = ['adapter.js', 'fixture.json', 'interstellar.template.html', 'is_build.py', 'is_shots.js', 'is_package.py', 'w6_freeze.py', 'README-interstellar-p0.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
OLD = {p: F.sha(os.path.join(UI14, *p.split('/'))) for p in ('staging-p2/frames/720/k01-flight-page-route-overview.png', 'staging-p2/frames/1080/k01-flight-page-route-overview.png')}
NAT = os.path.join(LAB, 'Automation', 'Evidence', 'Interstellar494', 'native-current.json')
man = {'package': 'ART-UI-14-quantum-chain-v1/work-interstellar-p0', 'task': 'MAIN495 item 4: necessary cross-system increment on the accepted F1 / 船务 layout (read-only adapter, field table, clickable sample)', 'dispatch': {'source': 'user message MAIN495 (chat)', 'artRequestsTop': TOP},
       'states': ['无核心', '可出发', '跃迁准备', '穿越 (+ 退出段)', '暂停重进', '工业港返程'], 'newFramesPerResolution': 4, 'oldFramesByReference': OLD, 'native': {'path': os.path.relpath(NAT, GAME).replace('\\', '/'), 'sha256': F.sha(NAT)},
       'checks': '%d/%d' % (CK['passed'], CK['total']), 'gaps': ['G1 cancel flag', 'G2 resume-required flag', 'P1 time label', 'P2 interstellar distance'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-interstellar-p0.md')); print('IS_PACKAGE_OK', n, 'files SHA256SUMS', s)
