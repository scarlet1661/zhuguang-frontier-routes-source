# ART-UI-17 supply agreement staging-p2 (Claude, MAIN506): packaging. Usage: python sa2_package.py <游戏 root> <work dir>
import sys, os, json, hashlib
from PIL import Image
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as F
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); UI17 = os.path.dirname(HERE); PKG = os.path.join(UI17, 'staging-p2'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
TOP = F.guard_top(LAB, ('## MAIN507', '## MAIN506'))   # read 2026-11-13: MAIN506 UI-17 P2 closeout; MAIN507 (top) says finish MAIN506 first
D = json.load(open(os.path.join(W, 'supply-p2.json'), encoding='utf-8'))
for k in ('contract', 'contract506'): assert sha(os.path.join(ROOT, *D[k]['path'].split('/'))) == D[k]['sha256'], k + ' changed: read it again'
for k, v in D['inputs'].items(): assert sha(v['path']) == v['sha256'], k
for p, s in (('staging-p0', 'eb746b90'), ('staging-p1', '356bf21a')): assert sha(os.path.join(UI17, p, 'SHA256SUMS.txt')).startswith(s), p + ' must stay frozen'
CK = json.load(open(os.path.join(W, 'supply-p2-check.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] == 12 and not CK['errors']
FR = ['supply-p2-01-terms-risk.png', 'supply-p2-02-final-refused.png', 'supply-p2-03-completed.png']; files = {}
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == FR
    for f in FR: p = os.path.join(W, 'frames', str(r), f); assert Image.open(p).size == size; files['frames/%d/%s' % (r, f)] = p
assert open(os.path.join(HERE, 'sa_adapter.js'), encoding='utf-8').read() in open(os.path.join(W, 'supply-sample.html'), encoding='utf-8').read()
files |= {f: os.path.join(W, f) for f in ('supply-sample.html', 'supply-p2.json', 'supply-p2-check.json', 'completion-latest.json', 'vocabulary.json')} | {'sa_adapter.js': os.path.join(HERE, 'sa_adapter.js')}
SRCF = ['sa_adapter.js', 'supply2.template.html', 'sa2_prep.py', 'sa2_build.py', 'sa2_shots.js', 'sa2_package.py', 'w6_freeze.py', 'README-p2.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-UI-17-supply-agreement-v1/staging-p2', 'task': 'MAIN506 UI-17 closeout: E506-01 risk, D1-D7 decisions; backup: completion after an ordinary business.latest (completion-latest.json)',
       'contract': D['contract506'], 'basedOn': {'staging-p1': '356bf21a94fb3a83ea87319d9e4eca843513458cd40f7ff686080c45ec9a9392'}, 'dispatch': TOP, 'inputs': D['inputs'], 'attempt': '1 of 2',
       'checks': '%d/%d (changed branches; P1 18/18 reused)' % (CK['passed'], CK['total']), 'framesPerResolution': 3, 'engineeringSourceHashes': D['sourceHashes'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p2.md')); print('SA2_PACKAGE_OK', n, 'files SHA256SUMS', s)
