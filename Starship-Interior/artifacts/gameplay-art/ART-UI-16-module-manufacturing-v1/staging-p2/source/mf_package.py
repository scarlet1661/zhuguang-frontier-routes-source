# ART-UI-16 module manufacturing staging-p2 (Claude): packaging of the snapshot-reading display draft. Builds <package>.building, verifies, renames.
# Usage: python mf_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); rd = lambda p: open(p, encoding='utf-8').read()
D = jl(os.path.join(W, 'manufacturing.json')); CK = jl(os.path.join(W, 'manufacturing-check.json')); UI16 = os.path.dirname(os.path.normpath(PKG))
assert os.path.basename(os.path.normpath(PKG)) == 'staging-p2' and UI16 == os.path.dirname(HERE) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
T446 = os.path.join(LAB, 'Tools', 'Manufacturing446'); RUN = os.path.join(LAB, *D['engineering']['run'].split('/')[1:])
for f, h in D['engineering']['files'].items(): assert sha(os.path.join(T446, f)) == h, ('the engineering source changed: read it again', f)
for n, s in D['snapshots'].items(): assert sha(os.path.join(RUN, n + '.json')) == s['sha256'], ('snapshot changed', n)
assert sha(os.path.join(RUN, 'panel.json')) == D['engineering']['panelJson']['sha256']
for name, v in D['previous'].items():
    d = os.path.join(UI16, name); assert sha(os.path.join(d, 'SHA256SUMS.txt')) == v['sha256'], name
    for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(d, f.replace('/', os.sep))) == h, (name, f)
assert CK['passed'] == CK['total'] == 54 and not CK['errors']
FR = ['k01-start-failed-inline-retry.png']
for d in ('frames/720', 'frames/1080', 'source'): os.makedirs(os.path.join(BLD, *d.split('/')))
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == FR
    for f in FR: p = os.path.join(W, 'frames', str(r), f); assert Image.open(p).size == size; shutil.copyfile(p, os.path.join(BLD, 'frames', str(r), f))
for f in ('manufacturing-sample.html', 'manufacturing.json', 'manufacturing-check.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, f))
SRCF = ['mf_prep.py', 'panel-adapter.js', 'replay.json', 'manufacturing.template.html', 'mf_shots.js', 'mf_package.py', 'README-p2.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
for f in ('panel-adapter.js', 'replay.json'): shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, f))
assert rd(os.path.join(HERE, 'panel-adapter.js')) in rd(os.path.join(BLD, 'manufacturing-sample.html'))
A = D['anchors']; at = lambda k: '%s:%d' % (A[k]['file'].split('/')[-1], A[k]['line']); ref = lambda pkg, f: {'path': 'Starship-Interior/artifacts/gameplay-art/ART-UI-16-module-manufacturing-v1/%s/%s' % (pkg, f), 'sha256': sha(os.path.join(UI16, pkg, f.replace('/', os.sep)))}
def line_of(rel, s):
    t = rd(os.path.join(T446, *rel.split('/'))); assert s in t, ('source line not found: read it again', s); return '%s:%d' % (rel.split('/')[-1], t[:t.index(s)].count('\n') + 1)
L_FACT = line_of('candidate/Private/WayfarerWorkbench298.inl', 'if(I(Summary,"manufacturingCost")>0)Row298(Right,TEXT("厂内组件成本"),CR298(I(Summary,"manufacturingCost"))'); L_INV = line_of('candidate/Private/WayfarerWorkbench298.inl', 'if(I(Window,"investment")>0)Row298(Right,TEXT("改装投入"),CR298(-I(Window,"investment"))')
L_RULE = line_of('candidate/Private/WayfarerBusiness.cpp', 'else if(Kind==TEXT("module_fit"))Investment+=N(R,"cost");'); L_SUM = line_of('candidate/Private/WayfarerBusiness.cpp', 'const double ManufacturingCost=Module->Values.IsEmpty()?0:N(Module,"input_cost")+N(Module,"fee");')
SN = D['snapshots']; snap = lambda n: {'file': D['engineering']['run'] + '/' + n + '.json', 'sha256': SN[n]['sha256']}
MISSING = [
 {'id': 'M1', 'item': 'current balance (credits)', 'fact': 'not in the snapshot; only afterCredits while quoted', 'page': 'no balance is drawn in this block', 'source': at('viewAfterCredits')},
 {'id': 'M2', 'item': 'dock / port name', 'fact': 'not in the snapshot', 'page': '启明港 fixed; the away picture uses 麦穗站 from finalState.journal of panel.json'},
 {'id': 'M3', 'item': 'action and caption when owned', 'fact': 'owned.json carries neither; module:profile / 查看船舶专长 are literals of the page', 'source': at('ownedAction')},
 {'id': 'M4', 'item': 'cancel action', 'fact': 'not in the snapshot; the page adds 取消报价 when quoted is true', 'source': at('cancel')},
 {'id': 'M5', 'item': 'item name', 'fact': 'not in the snapshot; 冷链组件 is a literal of the page', 'source': at('heading')},
 {'id': 'M6', 'item': 'arrivals', 'fact': 'emitted (2) but read by nobody: the term is the literal sentence 完成两段航程后，回启明港空舱安装。', 'source': [at('viewArrivals'), at('termSentence')]},
 {'id': 'M7', 'item': 'factoryCost', 'fact': 'emitted while working / ready (472) but not drawn on the manufacturing page; the ledger row 厂内组件成本 reads Summary.manufacturingCost instead', 'source': [at('viewWorking'), L_FACT]},
 {'id': 'M8', 'item': 'snapshot files for five branches', 'fact': 'no file for: working at 启明港 with the rover home, read-only, fewer than 4 parts, cargo aboard when finished, a contract running', 'page': 'not reachable in the replay; the adapter was checked on hand-written probe inputs only'},
 {'id': 'M9', 'item': 'success feedback', 'fact': 'empty after an accepted order or install (by design: Cancel() clears it); noted, not a gap', 'source': [at('retryKeepsQuote'), at('noToast')]},
 {'id': 'M10', 'item': 'preview place and size', 'fact': 'the engineering page puts the preview in the middle column at 256 x 192 inside a 190-high box; the MAIN446 contract and the frozen staging-p1 layout use 512 x 384 in the detail panel', 'source': at('previewBoxInMid'), 'page': 'frozen staging-p1 layout kept, as instructed'},
 {'id': 'M11', 'item': 'guard reasons', 'fact': 'controller wording: 只读存档无法制造或安装。 / 搬运车归位后可操作。 / 请在停靠后操作。 This settles D1 of staging-p0', 'source': [at('guardReadOnly'), at('guardBusy'), at('guardRemote')]},
 {'id': 'M12', 'item': 'ledger summary values in a receipt', 'fact': 'no receipt found that records WFBusiness::Summary().manufacturingCost during the job or ongoing.investment after the install; see cost-ownership.json'},
 {'id': 'M13', 'item': 'money format', 'fact': 'CR298 prints "%d CR" without a thousands separator (9050 CR); staging-p0 / p1 drew 9,050 CR', 'source': at('cr298')}]
jd({'schema': 'ui16-p2-field-mapping/1', 'adapter': 'panel-adapter.js: adaptManufacturingPanel(snapshot) -> {phase, heading, state, midRows, rows, note, cause, primary, secondary, job}; stateless, computes nothing',
    'source': {'snapshot': 'FWayfarerManufacturingPanel::Read (Tools/Manufacturing446/WayfarerManufacturingPanel.cpp)', 'page': 'Tools/Manufacturing446/WayfarerManufacturing446.inl', 'files': D['engineering']['files'], 'state': 'isolated candidate, not installed'},
    'fields': [{'snapshot': 'phase, active, owned', 'draws': 'state line: 已完工 (ready) / 还需完成 {remaining} 段航程 (working) / 已拥有', 'source': [at('stateLine'), at('owned')]}, {'snapshot': 'remaining', 'draws': 'the number in the state line, as given', 'source': at('viewWorking')},
               {'snapshot': 'parts', 'draws': 'row 自营工程配件 {parts} U (before an order)', 'source': at('rowParts')}, {'snapshot': 'inputUnits', 'draws': 'row 自备配件 {inputUnits} U', 'source': at('rowInput')}, {'snapshot': 'fee', 'draws': 'row 制造费 {fee} CR', 'source': at('rowFee')},
               {'snapshot': 'afterCredits', 'draws': 'row 付款后余额 {afterCredits} CR, only when quoted and present', 'source': at('rowAfter')}, {'snapshot': 'feedback, reason', 'draws': 'one sentence directly above the action: feedback first, else reason; 组件制造中。 is left out while working', 'source': [at('oneCause'), at('causeRule')]},
               {'snapshot': 'action, caption, canAct', 'draws': 'the one primary button: id, text, enabled, unchanged', 'source': [at('viewCaption'), at('viewInstall')]}, {'snapshot': 'quoted', 'draws': 'adds the secondary 取消报价', 'source': at('cancel')}, {'snapshot': 'job', 'draws': 'nothing; passed with module:install', 'source': at('viewWorking')}],
    'retry': {'rule': 'a refused write sets feedback and keeps the quote / the job; the caption becomes 重试制造 / 重试安装 and the same button submits again; there is no count and no closing', 'source': [at('retryKeepsQuote'), at('retryKeepsJob')], 'supersedes': 'the one-retry cap of the staging-p0 / p1 rule stand-in'},
    'literalsOfThePage': sorted(['冷链组件', '已拥有', '查看船舶专长', '已完工', '还需完成 N 段航程', '自营工程配件', '自备配件', '制造费', '完成两段航程后，回启明港空舱安装。', '付款后余额', '取消报价', '委托加工', '工程配件']), 'literalsCheck': 'mf_prep.py asserts each as a line of the engineering source and that the adapter carries no other word',
    'missingOrMismatched': MISSING, 'supersededFromEarlierDrafts': ['author captions and row names of staging-p0 / p1', 'the top message bar', 'the 工期 row (now the engineering sentence)', 'guard sentences borrowed in staging-p0 (D1)', 'the proposal to reuse 厂内物料与成品成本 (D4)'],
    'preview': {'unchanged': ref('staging-p1', 'preview-mapping.json'), 'asset': at('previewAsset')}, 'replay': 'replay.json', 'snapshots': {n: snap(n) for n in SN}, 'anchors': A}, os.path.join(BLD, 'field-mapping.json'))
LR = {r['kind']: r for r in D['ledgerRows']}; assert len(D['ledgerRows']) == 2 and LR['module_start']['input_cost'] == 322 and LR['module_start']['fee'] == 150 and LR['module_start']['delta'] == -150 and LR['module_fit']['cost'] == 472 and LR['module_fit']['delta'] == 0
FC = {n: SN[n]['view']['factoryCost'] for n in ('unloading', 'away', 'ready', 'fit-failed')}; assert set(FC.values()) == {472} and SN['quote']['view']['afterCredits'] == 9050 == D['finalCredits'] and SN['quote']['view']['fee'] == 150
PJ = {'file': D['engineering']['run'] + '/panel.json', 'sha256': D['engineering']['panelJson']['sha256']}
jd({'schema': 'ui16-p2-cost-ownership/2', 'scope': 'backup item: the staging-p0 mapping tied to the engineering panel snapshots and the native ledger rows. Mapping only; no ledger page, no picture.', 'unit': 'CR', 'supersedes': ref('staging-p0', 'cost-ownership.json'),
    'facts': [{'fact': 'parts cost that leaves the hold', 'value': 322, 'from': 'ledger row module_start.input_cost', 'evidence': PJ}, {'fact': 'fee and cash change at the order', 'value': {'fee': 150, 'delta': -150}, 'from': 'ledger row module_start.fee / delta; quote.json fee', 'evidence': [PJ, snap('quote')]},
              {'fact': 'factory cost while manufacturing', 'value': 472, 'from': 'panel snapshot factoryCost', 'evidence': [snap(n) for n in ('unloading', 'away', 'ready', 'fit-failed')]},
              {'fact': 'one fit entry', 'value': {'rows': 1, 'cost': 472}, 'from': 'the only ledger row of kind module_fit', 'evidence': PJ}, {'fact': 'cash change at the install', 'value': 0, 'from': 'module_fit.delta = 0; finalState.credits 9050 equals quote.json afterCredits 9050', 'evidence': [PJ, snap('quote')]}],
    'conclusion': 'factory cost 472 (322 + 150) becomes ONE refit investment of 472 at the install; the install moves no cash. Agrees with the native check "history names actual manufacturing entries and never presents basis as a second charge".',
    'ledgerReaders': {'duringTheJob': {'row': '厂内组件成本', 'field': 'WFBusiness::Summary().manufacturingCost = job.input_cost + job.fee', 'source': [L_FACT, L_SUM]}, 'afterTheInstall': {'row': '改装投入', 'field': 'window.investment += module_fit.cost', 'source': [L_INV, L_RULE]},
                      'note': 'engineering candidate source; settles D4 of staging-p0 (the author proposal to reuse 厂内物料与成品成本 is withdrawn)'},
    'gaps': ['no receipt records Summary().manufacturingCost during the job or ongoing.investment after the install as numbers; the 472 above comes from the ledger rows and the panel snapshots, the summary values follow by the source rule only', 'the balance before the order (9200) is not in this run\'s snapshots; it is the value quoted in the MAIN445 contract'],
    'cashTimeline': {'beforeOrder': {'credits': 9200, 'from': 'MAIN445 contract measuredCandidate, reused'}, 'afterOrder': {'credits': 9050, 'from': 'quote.json afterCredits'}, 'afterInstall': {'credits': 9050, 'from': 'panel.json finalState.credits'}}}, os.path.join(BLD, 'cost-ownership.json'))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(rd(os.path.join(HERE, 'README-p2.md')).replace('\r\n', '\n'))
P1F = ['k01-quote-with-preview.png', 'k02-retry-with-preview.png', 'k03-install-with-preview.png']; P0F = ['k01-quote-confirm.png', 'k02-away-status.png', 'k03-ready-install.png']
jd({'package': 'ART-UI-16-module-manufacturing-v1/staging-p2', 'task': 'display adapter over the engineering panel snapshot replaces the author rule stand-in; backup: cost ownership tied to snapshots and native ledger rows', 'engineering': D['engineering'], 'previous': D['previous'], 'gameplayEnabled': False,
    'entry': 'manufacturing-sample.html', 'adapter': 'panel-adapter.js', 'replay': 'replay.json', 'newFrames': {'720': FR, '1080': FR}, 'checks': '%d/%d' % (CK['passed'], CK['total']), 'notRepeated': ['77 flow checks of staging-p0', '34 preview checks of staging-p1', '11 raw-FBX checks of candidate-preview-p0'],
    'reusedByPath': {'model': [ref('candidate-preview-p0', 'fbx/SM_ColdChainComponent.fbx'), ref('candidate-preview-p0', 'manifest.json'), ref('candidate-preview-p0', 'views/view-front-right.png'), ref('candidate-preview-p0', 'views/view-rear-left.png')],
                     'layoutReferenceFrames': [ref('staging-p1', 'frames/%d/%s' % (r, f)) for r in (720, 1080) for f in P1F] + [ref('staging-p0', 'frames/%d/%s' % (r, f)) for r in (720, 1080) for f in P0F], 'note': 'the earlier frames show superseded captions and the top message bar; kept as layout reference only'},
    'missingOrMismatched': [m['id'] + ' ' + m['item'] for m in MISSING], 'newModels': 0, 'newTextures': 0, 'video': False, 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('MF_PACKAGE_OK p2', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
