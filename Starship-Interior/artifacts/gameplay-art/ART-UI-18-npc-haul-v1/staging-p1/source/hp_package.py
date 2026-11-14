# ART-UI-18 NPC haul staging-p1 (Claude, MAIN508 receipt): packaging. Usage: python hp_package.py <游戏 root> <work dir>
import sys, os, json, hashlib
from PIL import Image
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as F
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); UI18 = os.path.dirname(HERE); PKG = os.path.join(UI18, 'staging-p1'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
TOP = F.guard_top(LAB, ('## MAIN508', '## MAIN507'))   # read 2026-11-13: MAIN508 receipt given in chat (not yet in ArtRequests); MAIN507 contract unchanged
D = json.load(open(os.path.join(W, 'haul-p1.json'), encoding='utf-8')); assert sha(os.path.join(ROOT, *D['contract']['path'].split('/'))) == D['contract']['sha256'], 'contract changed: read it again'
assert sha(D['snapshots']['path']) == D['snapshots']['sha256'] and sha(D['ordinary']['index']['path']) == D['ordinary']['index']['sha256']
assert sha(os.path.join(UI18, 'staging-p0', 'SHA256SUMS.txt')).startswith('1e8f03ef'), 'P0 must stay frozen'
CK = json.load(open(os.path.join(W, 'haul-p1-check.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] == 12 and not CK['errors']
FR = ['haul-p1-01-browse.png', 'haul-p1-02-confirm-dispatch.png', 'haul-p1-03-settlement-retry.png']; files = {}
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == FR
    for f in FR: p = os.path.join(W, 'frames', str(r), f); assert Image.open(p).size == size; files['frames/%d/%s' % (r, f)] = p
assert open(os.path.join(HERE, 'hp_adapter.js'), encoding='utf-8').read() in open(os.path.join(W, 'haul-sample.html'), encoding='utf-8').read()
files |= {f: os.path.join(W, f) for f in ('haul-sample.html', 'haul-p1.json', 'haul-p1-check.json', 'causes-p1.json', 'vocabulary.json')} | {'hp_adapter.js': os.path.join(HERE, 'hp_adapter.js')}
SRCF = ['hp_adapter.js', 'haul.template.html', 'hp_prep.py', 'hp_build.py', 'hp_shots.js', 'hp_reasons.py', 'hp_package.py', 'w6_freeze.py', 'README-p1.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-UI-18-npc-haul-v1/staging-p1', 'task': 'MAIN508 receipt: UI-18 binding closeout (本次应收 / 上趟代运实收, per-action executable fields, four confirm money rows, browse 预计净收入, 换船 primary, guard once); backup: cause ownership (causes-p1.json)',
       'contract': D['contract'], 'basedOn': {'staging-p0': '1e8f03ef00b71239350830cf4070d0ab1e498aa51d247420ebdf533a42296304'}, 'dispatch': TOP, 'receipt': 'MAIN508 as given in chat (not yet in ArtRequests at freeze)',
       'snapshots': D['snapshots'], 'ordinaryOriginals': D['ordinary']['index'], 'balances': D['ordinary']['balances'], 'attempt': '1 of 2', 'checks': '%d/%d (changed screens; P0 16/16 reused)' % (CK['passed'], CK['total']),
       'framesPerResolution': 3, 'actionFields': D['actionFields'], 'engineeringSourceHashes': D['sourceHashes'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p1.md')); print('HP1_PACKAGE_OK', n, 'files SHA256SUMS', s)
