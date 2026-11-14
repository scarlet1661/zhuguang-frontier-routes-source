# ART-UI-17 supply agreement staging-p0 (Claude, MAIN504): packaging. Usage: python sa_package.py <游戏 root> <work dir>
import sys, os, json, hashlib
from PIL import Image
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as F
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); UI17 = os.path.dirname(HERE); PKG = os.path.join(UI17, 'staging-p0'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
TOP = F.guard_top(LAB, ('## MAIN504',))      # read 2026-11-13: MAIN504 three-batch supply agreement on the F2 委托 page (contract supply-agreement-main504)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-UI-17-supply-agreement-main504.json'); assert sha(CONP) == '7109fc7732c5b00cc6d69cf81bd65990f26301ebe212d1ae62074b4dad3075b1', 'contract changed: read it again'
CK = json.load(open(os.path.join(W, 'supply-check.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] == 45 and not CK['errors']
FR = ['supply-01-terms.png', 'supply-02-delivery-retry.png', 'supply-03-all-done.png']; files = {}
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == FR
    for f in FR: p = os.path.join(W, 'frames', str(r), f); assert Image.open(p).size == size; files['frames/%d/%s' % (r, f)] = p
html = open(os.path.join(W, 'supply-sample.html'), encoding='utf-8').read(); assert open(os.path.join(HERE, 'sa_view.js'), encoding='utf-8').read() in html
files |= {f: os.path.join(W, f) for f in ('supply-sample.html', 'supply-check.json', 'vocabulary.json', 'ownership.json')} | {f: os.path.join(HERE, f) for f in ('sa_view.js', 'fields.json')}
SRCF = ['sa_view.js', 'fields.json', 'supply.template.html', 'sa_build.py', 'sa_shots.js', 'sa_ownership.py', 'sa_package.py', 'w6_freeze.py', 'README-p0.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-UI-17-supply-agreement-v1/staging-p0', 'task': 'MAIN504 main: three-batch supply agreement layout / state proposal on the existing F2 委托 page; backup: read-only placement and interface gaps (ownership.json)',
       'contract': {'path': os.path.relpath(CONP, ROOT).replace('\\', '/'), 'sha256': sha(CONP)}, 'dispatch': TOP, 'attempt': '1 of 2', 'checks': '%d/%d' % (CK['passed'], CK['total']), 'framesPerResolution': 3,
       'fieldsDefault': 'all null (rows hidden); images use the synthetic layout preset typed in the tool bar', 'newCopy': json.load(open(os.path.join(W, 'vocabulary.json'), encoding='utf-8'))['newCopy'],
       'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p0.md')); print('SA_PACKAGE_OK', n, 'files SHA256SUMS', s)
