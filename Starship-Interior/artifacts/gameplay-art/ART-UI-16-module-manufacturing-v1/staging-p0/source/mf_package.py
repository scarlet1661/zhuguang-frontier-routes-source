# ART-UI-16 module manufacturing staging-p0 (Claude, MAIN445): packaging. Builds <package>.building, writes field-mapping.json, cost-ownership.json,
# README.md, manifest.json and SHA256SUMS.txt, verifies, renames. Refuses to overwrite. Nothing outside the package is written.
# Usage: python mf_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
D = jl(os.path.join(W, 'manufacturing.json')); CK = jl(os.path.join(W, 'manufacturing-check.json'))
assert os.path.basename(os.path.normpath(PKG)) == 'staging-p0' and os.path.dirname(os.path.normpath(PKG)) == os.path.dirname(HERE) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
assert top.startswith('## MAIN445') and 'ART-UI-16-module-manufacturing-main445.json' in top, 'the top MAIN section changed: read it again\n' + top[:500]
assert sha(os.path.join(LAB, *D['contract']['path'].split('/')[1:])) == D['contract']['sha256'], 'the contract changed: read it again'
CAND = os.path.join(LAB, 'Tools', 'Manufacturing445', 'candidate'); assert sha(os.path.join(CAND, 'manifest.json')) == D['candidate']['manifestSha256'], 'the candidate changed: read it again'
for f, h in D['candidate']['files'].items(): assert sha(os.path.join(CAND, *f.split('/'))) == h, ('candidate file changed', f)
assert CK['passed'] == CK['total'] == 77 and not CK['errors']
FR = ['k01-quote-confirm.png', 'k02-away-status.png', 'k03-ready-install.png']
for d in ('frames/720', 'frames/1080', 'source'): os.makedirs(os.path.join(BLD, *d.split('/')))
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == FR
    for f in FR: p = os.path.join(W, 'frames', str(r), f); assert Image.open(p).size == size; shutil.copyfile(p, os.path.join(BLD, 'frames', str(r), f))
for f in ('manufacturing-sample.html', 'manufacturing.json', 'manufacturing-check.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, f))
SRCF = ['mf_prep.py', 'engine.js', 'view.js', 'manufacturing.template.html', 'mf_shots.js', 'mf_package.py', 'README-p0.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
for f in ('engine.js', 'view.js'): shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, f))
A = D['anchors']; at = lambda k: '%s:%d' % (A[k]['file'].split('/')[-1], A[k]['line']); M = D['messages']; C, I = 'candidate (isolated, not installed)', 'installed'
jd({'schema': 'ui16-p0-field-mapping/1', 'legend': {'candidate': 'exists only in Tools/Manufacturing445/candidate; not installed, numbers not final', 'installed': 'in the current plugin source', 'proposal': 'author wording or structure, for engineering to decide'},
    'view': 'view.js: viewManufacturing({dock, quote, status, ownedCold, credits, guard, recipe, ui}) -> {shown, title, state, rows, reason, primary, secondary}',
    'fields': [{'input': 'quote', 'from': 'FWayfarerSession::ManufacturingQuote()', 'state': C, 'members': ['ok', 'message', 'event.input_units', 'event.fee', 'event.cycle', 'event.ready_cycle', 'event.id', 'price', 'revision'], 'source': [at('quoteFields'), at('startEntry')], 'refresh': 'every rebuild of the page (the function is const); the armed quote is the one the player opened'},
               {'input': 'status', 'from': 'WFManufacturing::Status(Session.Data())', 'state': C, 'members': ['active', 'id', 'remaining', 'ready', 'cost', 'canInstall', 'reason'], 'source': at('statusFields'), 'refresh': 'state change or arrival; no author clock'},
               {'input': 'recipe', 'from': 'WFManufacturing::Input / Fee / Cycles', 'state': C, 'source': at('constants'), 'use': 'the three browse rows before a quote'}, {'input': 'credits', 'from': 'Session.Data().credits', 'state': I, 'use': '付款后余额 = credits - quote.price'},
               {'input': 'ownedCold', 'from': 'WFShipProfile::OwnedCold(economy)', 'state': I + '; the candidate also counts a module_fit row'}, {'input': 'dock', 'from': 'Session.Dock()', 'state': I, 'use': 'the section is hidden away from 启明港 unless a job is active, as the installed processing panel'},
               {'input': 'guard', 'from': 'RemoteServices() && !Cargo.Busy() && !Session.ReadOnly', 'state': I, 'source': at('processingGuard')}],
    'commands': [{'action': '查看制造报价', 'engine': 'Session.ManufacturingQuote()', 'state': C}, {'action': '确认制造 / 重试制造', 'engine': 'Game.StartManufacturing(the whole armed quote)', 'state': C, 'source': at('gameStart'), 'after': 'Cargo.Enqueue: the rover unloads the 4 U; the guard keeps every button disabled until it is back'},
                 {'action': '取消报价', 'engine': 'none: the page drops its armed quote', 'state': 'proposal (the installed processing panel has no cancel; the UI-13 page has)'}, {'action': '安装冷链组件 / 重试安装', 'engine': 'Game.InstallManufacturedModule(status.id)', 'state': C, 'source': at('gameInstall')},
                 {'action': '前往配置切换', 'engine': 'none: opens the existing 升级 page', 'state': 'proposal (navigation only)'}, {'action': '切换配置 / 确认切换', 'engine': 'existing UpgradeQuote(profile_freight / profile_cold_chain) and Upgrade', 'state': I},
                 {'action': '查看价格 / 确认装配 (4 U + 300 CR)', 'engine': 'existing profile purchase', 'state': I + '; refused while a module job is active', 'source': at('directBlocked')}],
    'reasons': {'rule': 'shown as returned; the view computes none', 'quote': [{'text': m, 'source': at('quote_%d' % i)} for i, m in enumerate(M['quote'])], 'status': [{'text': m, 'source': at('status_%d' % i)} for i, m in enumerate(M['status'])], 'results': [{'text': m, 'source': at('result_%d' % i)} for i, m in enumerate(M['result'])],
                'writeFailure': {'text': M['writeFailure'], 'source': at('writeFailure'), 'state': I}, 'guard': [{'text': M['guardBusy'], 'source': at('guardReasons'), 'state': I}, {'text': M['guardNotInService'], 'source': at('guardReasons'), 'state': I}, {'text': '存档已保护。', 'source': at('result_0'), 'state': C + '; Status carries no read-only reason, so the view borrows the quote wording'}],
                'processingWhileJob': {'text': M['processingWhileJob'], 'source': at('processingBlocked'), 'state': C}, 'directAssemblyWhileJob': {'text': M['directAssemblyWhileJob'], 'source': at('directBlocked'), 'state': C}},
    'transactions': {'refusedWrite': 'credits, parts, job, schema and configuration unchanged; start: the armed quote stays for one retry, a second refusal closes it; install: the job stays, retry in place', 'repeat': 'a second submit after success meets 已有制造工单。 / 制造工单已变化，请重新查看。 and writes nothing; the page ignores key repeat', 'reentry': 'an unconfirmed quote and a pending retry are not kept'},
    'proposals': {'wording': ['组件制造', '加工与制造', '冷链组件', '自备配件', '制造费', '工期', '付款后余额', '查看制造报价', '确认制造', '取消报价', '重试制造', '安装冷链组件', '重试安装', '前往配置切换', '制造中 · 还需完成 N 段航程', '已完工', '已拥有'], 'note': 'the candidate has no screen yet; short copy is engineering\'s to settle. State wording follows the installed processing line (' + at('processingState') + ')'},
    'differences': [{'id': 'D1', 'what': 'Status has no reason for cargo busy, protected save or not being in a service view', 'now': 'the view shows the existing guard sentences above the disabled action', 'source': [at('statusFields'), at('guardReasons')]},
                    {'id': 'D2', 'what': 'three different hold conditions', 'start': 'parts >= 4, other cargo allowed (' + at('startNeedsPartsOnly') + ')', 'directAssembly': 'exactly those 4 U aboard (' + at('directNeedsExactly4U') + ')', 'install': 'empty hold (' + at('fitNeedsEmptyHold') + ')'},
                    {'id': 'D3', 'what': 'the fit row sets the configuration to cold chain at once', 'source': at('fitEntry'), 'effect': 'usable slots drop by 4 U right after the install; the player switches back through the existing free switch'},
                    {'id': 'D4', 'what': 'the installed ledger line 厂内物料与成品成本 reads processingCost only; the candidate adds manufacturingCost with no reader', 'source': [at('ledgerFactoryLine'), at('summaryField')]},
                    {'id': 'D5', 'what': 'the installed processing submit drops its quote before submitting; the contract wants the manufacturing quote kept for one retry', 'source': at('processingDropsQuoteOnSubmit')},
                    {'id': 'D6', 'what': 'the quote does not carry the balance; a balance change does not make it stale, the start checks the fee again', 'source': at('quoteFields')},
                    {'id': 'D7', 'what': 'how market.cycle advances was not read; the sample adds one per arrival at a different port (author tool)', 'dispatchWording': '两次异港到站'}],
    'candidate': D['candidate'], 'anchors': A}, os.path.join(BLD, 'field-mapping.json'))
ME = D['fixture']['measured']
jd({'schema': 'ui16-p0-cost-ownership/1', 'scope': 'backup item: who owns the cost at each moment; existing ledger wording only, no new icon, page or expense', 'unit': 'CR',
    'moments': [{'moment': 'before the order', 'credits': ME['creditsBefore'], 'inventoryCost': ME['inputCost'], 'manufacturingCost': 0, 'investment': 0, 'cashDelta': 0},
                {'moment': 'while manufacturing (module_start)', 'credits': ME['creditsAfterStartAndFit'], 'inventoryCost': 0, 'manufacturingCost': ME['factoryCostAndOneFitInvestment'], 'investment': 0, 'cashDelta': -150, 'reading': 'the 4 U leave the hold with their cost; cost + fee sit in the factory'},
                {'moment': 'after the install (module_fit)', 'credits': ME['creditsAfterStartAndFit'], 'inventoryCost': 0, 'manufacturingCost': 0, 'investment': ME['factoryCostAndOneFitInvestment'], 'cashDelta': 0, 'reading': 'the factory cost becomes ONE refit investment; no second charge'}],
    'fields': {'inventoryCost': 'WFBusiness::Summary().inventoryCost (installed) -> 在船购货成本 … CR · 尚未兑现 (' + at('ledgerInventoryLine') + ')', 'manufacturingCost': 'WFBusiness::Summary().manufacturingCost (candidate, ' + at('factoryCost') + ')', 'investment': 'window.investment += module_fit.cost (candidate, ' + at('fitIsInvestment') + ') -> 改装投入 (' + at('ledgerInvestmentWord') + ')'},
    'proposal': 'the existing ledger line 厂内物料与成品成本 N CR reads processingCost + manufacturingCost (one bench, never both); the investment appears where 改装投入 already is. Nothing else is added.', 'installedLine': at('ledgerFactoryLine'),
    'evidence': {'sample': 'engine.js summary() gives these three rows; checked against the contract values', 'native': ME['evidence'], 'identity': '472 = 322 + 150'}}, os.path.join(BLD, 'cost-ownership.json'))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p0.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-UI-16-module-manufacturing-v1/staging-p0', 'task': 'MAIN445: commissioned cold-chain module, one clickable flow on the existing F2 pages; backup: cost ownership', 'contract': D['contract'], 'candidate': {k: D['candidate'][k] for k in ('path', 'manifestSha256', 'isolated')}, 'reusedFrom': D['reusedFrom'], 'gameplayEnabled': False,
    'entry': 'manufacturing-sample.html', 'ruleStandIn': 'engine.js (author port of the candidate; not the game)', 'view': 'view.js', 'frames': {'720': FR, '1080': FR}, 'checks': '%d/%d' % (CK['passed'], CK['total']), 'newModels': 0, 'newTextures': 0, 'video': False,
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('MF_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
