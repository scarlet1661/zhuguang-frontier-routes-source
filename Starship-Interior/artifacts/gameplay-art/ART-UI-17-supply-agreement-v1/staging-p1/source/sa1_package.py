# ART-UI-17 supply agreement staging-p1 (Claude, MAIN505): packaging. Usage: python sa1_package.py <游戏 root> <work dir>
import sys, os, json, hashlib
from PIL import Image
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as F
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); UI17 = os.path.dirname(HERE); PKG = os.path.join(UI17, 'staging-p1'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
TOP = F.guard_top(LAB, ('## MAIN505',))      # read 2026-11-13: MAIN505 engineering integration of the three-batch supply; author binds the native frames (contract main505)
D = json.load(open(os.path.join(W, 'supply-p1.json'), encoding='utf-8')); CONP = os.path.join(ROOT, *D['contract']['path'].split('/')); assert sha(CONP) == D['contract']['sha256'], 'contract changed: read it again'
CON = json.load(open(CONP, encoding='utf-8')); assert sha(os.path.join(UI17, 'staging-p0', 'SHA256SUMS.txt')) == CON['authorBase']['sha256sums'], 'P0 must stay frozen'
for k, v in D['inputs'].items(): assert sha(v['path']) == v['sha256'], k
CK = json.load(open(os.path.join(W, 'supply-p1-check.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] == 18 and not CK['errors']
FR = ['supply-p1-01-final-terms.png', 'supply-p1-02-final-refused.png', 'supply-p1-03-completed.png']; files = {}
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == FR
    for f in FR: p = os.path.join(W, 'frames', str(r), f); assert Image.open(p).size == size; files['frames/%d/%s' % (r, f)] = p
assert open(os.path.join(HERE, 'sa_adapter.js'), encoding='utf-8').read() in open(os.path.join(W, 'supply-sample.html'), encoding='utf-8').read()
files |= {f: os.path.join(W, f) for f in ('supply-sample.html', 'supply-p1.json', 'supply-p1-check.json', 'vocabulary.json', 'ownership-p1.json')} | {'sa_adapter.js': os.path.join(HERE, 'sa_adapter.js')}
SRCF = ['sa_adapter.js', 'supply1.template.html', 'sa1_prep.py', 'sa1_build.py', 'sa1_shots.js', 'sa1_ownership.py', 'sa1_package.py', 'w6_freeze.py', 'README-p1.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-UI-17-supply-agreement-v1/staging-p1', 'task': 'MAIN505: F2 card bound to the Supply505 native frames (no rule, no computed money); backup: final receipt / history / committed progress ownership (ownership-p1.json)',
       'contract': D['contract'], 'dispatch': TOP, 'basedOn': {'staging-p0': CON['authorBase']['sha256sums']}, 'inputs': D['inputs'], 'attempt': '1 of 2', 'checks': '%d/%d' % (CK['passed'], CK['total']), 'framesPerResolution': 3,
       'engineeringSourceHashes': D['sourceHashes'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p1.md')); print('SA1_PACKAGE_OK', n, 'files SHA256SUMS', s)
