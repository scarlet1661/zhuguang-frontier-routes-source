# ART-UI-18 NPC haul staging-p0 (Claude, MAIN507): packaging. Usage: python hp_package.py <游戏 root> <work dir>
import sys, os, json, hashlib
from PIL import Image
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as F
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); PKG = os.path.join(os.path.dirname(HERE), 'staging-p0'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
TOP = F.guard_top(LAB, ('## MAIN507',))      # read 2026-11-13: MAIN507 idle second ship single NPC haul (contract ART-UI-18-npc-haul-main507.json)
D = json.load(open(os.path.join(W, 'haul-p0.json'), encoding='utf-8')); assert sha(os.path.join(ROOT, *D['contract']['path'].split('/'))) == D['contract']['sha256'], 'contract changed: read it again'
assert sha(D['snapshots']['path']) == D['snapshots']['sha256']
for f in D['frames'].values(): assert all(os.path.exists(p) for p in f['sources'].values())
CK = json.load(open(os.path.join(W, 'haul-check.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] == 16 and not CK['errors']
FR = ['haul-01-confirm-dispatch.png', 'haul-02-dispatch-retry.png', 'haul-03-settled.png']; files = {}
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == FR
    for f in FR: p = os.path.join(W, 'frames', str(r), f); assert Image.open(p).size == size; files['frames/%d/%s' % (r, f)] = p
assert open(os.path.join(HERE, 'hp_adapter.js'), encoding='utf-8').read() in open(os.path.join(W, 'haul-sample.html'), encoding='utf-8').read()
files |= {f: os.path.join(W, f) for f in ('haul-sample.html', 'haul-p0.json', 'haul-check.json', 'reasons-diff.json', 'vocabulary.json')} | {'hp_adapter.js': os.path.join(HERE, 'hp_adapter.js')}
SRCF = ['hp_adapter.js', 'haul.template.html', 'hp_prep.py', 'hp_build.py', 'hp_shots.js', 'hp_reasons.py', 'hp_package.py', 'w6_freeze.py', 'README-p0.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-UI-18-npc-haul-v1/staging-p0', 'task': 'MAIN507: F2 船坞 > 船队 NPC haul display bound to the eight Haul507 native panel frames; backup: five blocked causes + double-click / reopen difference table',
       'contract': D['contract'], 'dispatch': TOP, 'snapshots': D['snapshots'], 'attempt': '1 of 2', 'checks': '%d/%d' % (CK['passed'], CK['total']), 'framesPerResolution': 3,
       'newCopy': D['newCopy'], 'engineeringSourceHashes': D['sourceHashes'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p0.md')); print('HP_PACKAGE_OK', n, 'files SHA256SUMS', s)
