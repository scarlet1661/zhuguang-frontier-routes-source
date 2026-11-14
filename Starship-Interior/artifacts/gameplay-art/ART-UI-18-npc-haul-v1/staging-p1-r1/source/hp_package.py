# ART-UI-18 NPC haul staging-p1-r1 (Claude, MAIN508 attempt 2): packaging. Usage: python hp_package.py <游戏 root> <work dir>
import sys, os, json, hashlib
from PIL import Image
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as F
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); UI18 = os.path.dirname(HERE); PKG = os.path.join(UI18, 'staging-p1-r1'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
TOP = F.guard_top(LAB, ('## MAIN508',))      # read 2026-11-13: MAIN508 section, contract ART-UI-18-npc-haul-main508.json and its review
C8P = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-UI-18-npc-haul-main508.json'); C8 = json.load(open(C8P, encoding='utf-8'))
assert sha(C8P) == 'd5badc811f6c71ad1983834f7ce0ca1abd7b5d29601dfe67ad95458aa6d8d9bc' and sha(C8['review']['path']) == C8['review']['sha256'], 'MAIN508 contract / review changed: read them again'
assert C8['plannedActionOfferInterface']['path'] == 'panel.fleetOffers[shipId].dispatch / collect / switch'
D = json.load(open(os.path.join(W, 'haul-p1.json'), encoding='utf-8')); assert sha(D['snapshots']['path']) == D['snapshots']['sha256'] and sha(D['ordinary']['index']['path']) == D['ordinary']['index']['sha256']
assert sha(os.path.join(UI18, 'staging-p0', 'SHA256SUMS.txt')) == C8['base']['sha256sums'], 'P0 must stay frozen'
assert sha(os.path.join(UI18, 'staging-p1', 'SHA256SUMS.txt')).startswith('83fcbb18'), 'attempt 1 (staging-p1) must stay frozen'
CK = json.load(open(os.path.join(W, 'haul-p1-check.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] == 14 and not CK['errors']
FR = ['haul-p1-01-browse.png', 'haul-p1-02-confirm-dispatch.png', 'haul-p1-03-settlement-retry.png']; files = {}
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == FR
    for f in FR: p = os.path.join(W, 'frames', str(r), f); assert Image.open(p).size == size; files['frames/%d/%s' % (r, f)] = p
assert open(os.path.join(HERE, 'hp_adapter.js'), encoding='utf-8').read() in open(os.path.join(W, 'haul-sample.html'), encoding='utf-8').read()
files |= {f: os.path.join(W, f) for f in ('haul-sample.html', 'haul-p1.json', 'haul-p1-check.json', 'causes-p1.json', 'vocabulary.json')} | {'hp_adapter.js': os.path.join(HERE, 'hp_adapter.js')}
SRCF = ['hp_adapter.js', 'haul.template.html', 'hp_prep.py', 'hp_build.py', 'hp_shots.js', 'hp_reasons.py', 'hp_package.py', 'w6_freeze.py', 'README-p1-r1.md']; files |= {'source/' + f: os.path.join(HERE, f) for f in SRCF}
man = {'package': 'ART-UI-18-npc-haul-v1/staging-p1-r1', 'task': 'MAIN508 UI-18 binding closeout, attempt 2: E508-01 本次应收 / 上趟代运实收, E508-02 fail-closed per-action offers read from the contract path panel.fleetOffers, H1-H8; backup: cause ownership (causes-p1.json)',
       'contract': {'path': os.path.relpath(C8P, ROOT).replace('\\', '/'), 'sha256': sha(C8P)}, 'review': C8['review'], 'dispatch': TOP, 'basedOn': {'staging-p0': C8['base']['sha256sums']},
       'supersedes': {'staging-p1': {'sha256sums': sha(os.path.join(UI18, 'staging-p1', 'SHA256SUMS.txt')), 'why': 'frozen before the main508 contract landed; it read invented offer field names instead of panel.fleetOffers'}},
       'snapshots': D['snapshots'], 'ordinaryOriginals': D['ordinary']['index'], 'balances': D['ordinary']['balances'], 'attempt': '2 of 2', 'checks': '%d/%d (changed parts; P0 16/16 reused)' % (CK['passed'], CK['total']),
       'framesPerResolution': 3, 'engineeringSourceHashes': D['sourceHashes'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p1-r1.md')); print('HP1R_PACKAGE_OK', n, 'files SHA256SUMS', s)
