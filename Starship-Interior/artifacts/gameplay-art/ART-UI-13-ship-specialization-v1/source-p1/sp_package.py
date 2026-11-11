# ART-UI-13 ship specialization staging-p1 (Claude, MAIN437): packaging. Builds <package>.building from the work dir and this source dir, writes
# field-mapping.json, README.md, manifest.json and SHA256SUMS.txt, verifies, renames. Refuses to overwrite. Re-reads the top of ArtRequests and the
# in-progress source first; staging-p0 must still be byte-identical to its own SHA list.
# Usage: python sp_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
D = jl(os.path.join(W, 'specialization.json')); CK = jl(os.path.join(W, 'specialization-check.json')); CON = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-UI-13-ship-specialization-main437.json'))
assert os.path.basename(os.path.normpath(PKG)) == 'staging-p1' and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD); P0 = os.path.join(os.path.dirname(os.path.normpath(PKG)), 'staging-p0')
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]; assert 'MAIN437' in top or 'ART-UI-13' in top, 'the top MAIN section changed: read it again\n' + top[:400]
for rel, h in D['sourceFilesAtBuild'].items(): assert sha(os.path.join(LAB, *rel.split('/'))) == h, ('the in-progress source changed since the build: run sp_prep again', rel)
assert sha(os.path.join(LAB, *D['contract']['path'].split('/')[1:])) == D['contract']['sha256'] and sha(os.path.join(P0, 'SHA256SUMS.txt')) == '1ef09f3e615d892f3b46611fa4bdd3ecb1dd0351cb866256ebfbda7da6f6796e'
for l in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(P0, f.replace('/', os.sep))) == h, ('staging-p0 changed', f)
assert CK['passed'] == CK['total'] and not CK['errors']
for d in ('frames/720', 'frames/1080', 'layouts', 'source'): os.makedirs(os.path.join(BLD, *d.split('/')))
FR = ['k01-cold-chain-quote', 'k02-cold-chain-missing-parts', 'k03-switch-back-to-freight']
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == [f + '.png' for f in FR]
    for f in FR: p = os.path.join(W, 'frames', str(r), f + '.png'); assert Image.open(p).size == size; shutil.copyfile(p, os.path.join(BLD, 'frames', str(r), f + '.png'))
for f in ('hold-freight.svg', 'hold-cold-chain.svg'): shutil.copyfile(os.path.join(W, 'layouts', f), os.path.join(BLD, 'layouts', f))
for f in ('specialization-sample.html', 'specialization.json', 'specialization-check.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, f))
SRCF = ['fixture.json', 'sp_prep.py', 'sp_layout.py', 'sp_build.py', 'specialization.template.html', 'sp_shots.js', 'sp_package.py', 'README-p1.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
shutil.copyfile(os.path.join(HERE, 'fixture.json'), os.path.join(BLD, 'fixture.json')); S = D['source']; at = lambda k: '%s:%d' % (S[k]['file'].split('/')[-1], S[k]['line']); CF = CON['fields']
jd({'schema': 'ui13-p1-field-mapping/1', 'rule': 'every row, button and sentence of the profile page is redrawn from the in-progress source at the stated line (build-time line numbers); "interface" is the name the MAIN437 contract gives the value',
    'sourceStatus': D['sourceStatus'], 'sourceFilesAtBuild': D['sourceFilesAtBuild'],
    'list': [{'element': '专长 group under the three upgrades', 'source': at('group')}, {'element': 'rows 通用货运 / 冷链运输, mark 当前 on the current one', 'source': at('profileCaption'), 'interface': CF['profileId'], 'default': 'freight when the ledger has no ship_fit row (' + at('defaultProfile') + ')'}],
    'rows': [{'row': '可用货位', 'value': '24 + 4 × holdLevel, minus 4 for 冷链运输', 'source': [at('rowSlots'), at('capacity'), at('capacityOffset')], 'interface': CF['payloadCapacityU']},
             {'row': '故障升温', 'value': '0.18 / 0.12 / 0.08 by insulation level, halved for 冷链运输', 'source': [at('rowProfileWarm'), at('profileWarm'), at('warmRate')], 'interface': CF['failureWarmRateCPerSec']},
             {'row': '设备占位', 'value': '4 U, 冷链运输 only', 'source': at('rowEquipment')},
             {'row': '自备配件 / 装配费', 'value': '4 U / 300 CR, only for the first 冷链运输 install', 'source': [at('rowsPurchase'), at('purchase'), at('partsAndFee')], 'interface': [CF['installPartsU'], CF['installPriceCR']]},
             {'row': '切换费用', 'value': '0 CR, for every switch once the module is owned and for going back to 通用货运', 'source': at('rowSwitch'), 'interface': CF['ownedCold']},
             {'row': '完成后余额', 'value': 'credits − quote price, only while a quote is open', 'source': at('rowAfterProfile'), 'interface': CF['quote'], 'sampleCredits': 'synthetic: ' + D['syntheticCredits']},
             {'row': 'the current configuration', 'value': 'its values only, no cost row and no button', 'source': at('currentHasNoAction')}],
    'reasons': {'order': 'one reason, the first that applies', 'source': at('reasonLine'), 'list': [{'when': 'not docked at 启明港', 'text': D['rules']['messages']['dock'], 'source': at('rejectDock')}, {'when': 'an order is in progress (stage not available / settled)', 'text': D['rules']['messages']['stage'], 'source': at('rejectStage')},
                {'when': 'first install with fewer than 4 U of own parts', 'text': D['rules']['messages']['parts'], 'source': at('rejectParts')}, {'when': 'hold not exactly the 4 U of parts (first install) or not empty (switch)', 'text': D['rules']['messages']['cargo'], 'source': [at('rejectCargo'), at('holdMustMatch')]},
                {'when': 'credits below the fee', 'text': D['rules']['messages']['credits'], 'source': at('rejectCredits')}]},
    'actions': [{'element': '查看价格 (first install) / 切换配置 (owned or back to 通用货运)', 'source': at('quoteLabels')}, {'element': '确认装配 / 确认切换; 重试安装 after a failed write', 'source': at('confirmLabels'), 'interface': CF['action']}, {'element': '取消报价', 'source': at('cancelQuote')},
                {'element': 'buttons enabled only with a valid quote, cargo handling idle and a writable save', 'source': at('actionGate'), 'note': 'no reason line for 作业中 / 只读存档 in the code; see README suggestion 2'},
                {'element': 'alert 改装未保存，余额、配件和配置未变。 with the quote kept', 'source': [at('unsavedAlert'), at('failedWriteKeepsQuote')]}, {'element': 'a quote that no longer matches the rules is not applied', 'source': at('staleQuote')}, {'element': 'no notice after a successful install or switch', 'source': 'review receipt copy.success'}],
    'existingUpgrades': {'rows': [at('rowCapacity'), at('rowWarm'), at('rowFault'), at('rowPrice'), at('rowAfter')], 'note': '容量 uses the capacity of the current configuration; 故障升温 uses its warm rate. 查看价格 on these rows is not part of this sample.'},
    'layouts': {'files': ['layouts/hold-freight.svg', 'layouts/hold-cold-chain.svg'], 'source': [at('bayCapacity'), at('bayInstalled'), at('loadOrder')], 'rule': 'the equipment takes the last 4 U of the usable capacity in the load order 1, 2, 4, 3, 5: bay 4 at hold level 0, bay 3 at level 1, bay 5 at level 2'},
    'anchors': S}, os.path.join(BLD, 'field-mapping.json'))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p1.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-UI-13-ship-specialization-v1/staging-p1', 'task': 'MAIN437 increment: real capacity, install cost, refusals, free switching, disabled submit while busy or read-only; backup: layouts with the last 4 U taken', 'contract': D['contract'], 'review': D['review'],
    'previous': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-UI-13-ship-specialization-v1/staging-p0/SHA256SUMS.txt', 'sha256': sha(os.path.join(P0, 'SHA256SUMS.txt')), 'status': 'frozen, unchanged'}, 'gameplayEnabled': False,
    'sample': 'specialization-sample.html', 'fixture': 'fixture.json', 'syntheticCredits': D['syntheticCredits'], 'frames': {'720': [f + '.png' for f in FR], '1080': [f + '.png' for f in FR]}, 'layouts': ['hold-freight.svg', 'hold-cold-chain.svg'],
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'sourceFilesAtBuild': D['sourceFilesAtBuild'], 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'video': False, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
for l in open(os.path.join(BLD, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(BLD, f.replace('/', os.sep))) == h
os.rename(BLD, PKG); print('SP_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
