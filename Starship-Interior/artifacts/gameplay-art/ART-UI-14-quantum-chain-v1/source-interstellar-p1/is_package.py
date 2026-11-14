# ART-UI-14 work-interstellar-p1 (Claude, MAIN497 backup; from p0): packaging. Usage: python is_package.py <work dir>
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as F
W = sys.argv[1]; UI14 = os.path.dirname(HERE); GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(UI14)))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); PKG = os.path.join(UI14, 'work-interstellar-p1')
TOP = F.guard_top(LAB, ('## MAIN497',))      # read 2026-11-13: MAIN497 backup = UI-14 explicit snapshot fields (contract ART-WORLD-06-counter-main497.json backup)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-06-counter-main497.json'); CON = json.load(open(CONP, encoding='utf-8')); assert CON['backup']['output'] == 'ART-UI-14-quantum-chain-v1/work-interstellar-p1'
assert F.sha(os.path.join(UI14, 'work-interstellar-p0', 'SHA256SUMS.txt')) == '5c4ea1603ce53887812d5630879961a6c1da3cb2ecf639f2c4a8f6256c3265ac', 'p0 must stay frozen'
CK = json.load(open(os.path.join(W, 'interstellar-check.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] == 11 and not CK['errors'] and len(CK['frames']) == 2
files = {'adapter.js': os.path.join(HERE, 'adapter.js'), 'fixture.json': os.path.join(HERE, 'fixture.json'), 'interstellar-sample.html': os.path.join(W, 'interstellar-sample.html'), 'fields.json': os.path.join(W, 'fields.json'), 'interstellar-check.json': os.path.join(W, 'interstellar-check.json')}
files |= {f: os.path.join(W, *f.split('/')) for f in CK['frames']}
SRCF = ['adapter.js', 'fixture.json', 'interstellar.template.html', 'is_build.py', 'is_shots.js', 'is_package.py', 'w6_freeze.py', 'README-interstellar-p1.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-UI-14-quantum-chain-v1/work-interstellar-p1', 'task': 'MAIN497 backup: adapter reads FSnapshot.Interstellar / CanCancelInterstellar / InterstellarResumeRequired (no Message parsing), X 取消跃迁, C 继续 on resume-required', 'contract': {'path': os.path.relpath(CONP, GAME).replace('\\', '/'), 'sha256': F.sha(CONP)},
       'dispatch': TOP, 'basedOn': {'work-interstellar-p0': '5c4ea1603ce53887812d5630879961a6c1da3cb2ecf639f2c4a8f6256c3265ac'}, 'checks': '%d/%d' % (CK['passed'], CK['total']), 'framesPerResolution': 1,
       'gaps': {'G1': 'closed', 'G2': 'closed', 'P1': 'partly done (transit layout)', 'P2': 'open'}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-interstellar-p1.md')); print('IS_PACKAGE_OK', n, 'files SHA256SUMS', s)
