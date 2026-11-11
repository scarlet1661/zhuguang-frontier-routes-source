# ART-UI-16 module manufacturing staging-p0 (Claude, MAIN445): data and build step.
# Checks the isolated engineering candidate by SHA (contract -> candidate manifest -> each candidate file), asserts that every rule constant and every
# message the sample uses is a line of that candidate (or of the installed source, for the existing guard / ledger wording), and that engine.js
# carries exactly those messages. Then builds the single HTML. Nothing of the candidate is copied into the game; nothing is installed.
# Usage: python mf_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib, re
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
lab = lambda rel: os.path.join(LAB, *rel.split('/')); rd = lambda p: open(p, encoding='utf-8').read(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CONP = 'Docs/ArtContracts/ART-UI-16-module-manufacturing-main445.json'; CON = jl(lab(CONP)); CAND = 'Tools/Manufacturing445/candidate/'; SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
assert CON['recipe'] == {'id': 'cold_chain_v1', 'port': 'haven', 'inputGood': 'parts', 'inputUnits': 4, 'feeCR': 150, 'arrivalCycles': 2, 'balanceStatus': 'candidate, not final', 'output': CON['recipe']['output'], 'directAssembly': CON['recipe']['directAssembly']}, 'the contract recipe changed: read it again'
MAN = lab(CAND + 'manifest.json'); assert sha(MAN) == CON['sourceManifest']['sha256'], 'the candidate manifest changed: read the candidate again'
FILES = {}
for c in jl(MAN)['changes']: p = lab(CAND + c['path']); assert sha(p) == c['candidateSHA256'], ('candidate file differs from its manifest', c['path']); FILES[c['path']] = c['candidateSHA256']
A = {}
def need(key, rel, s, where='candidate'):
    t = rd(lab(rel)); assert s in t, ('source line not found: read it again', key, s); A[key] = {'file': rel, 'line': t[:t.index(s)].count('\n') + 1, 'text': s, 'from': where}
MC, SM, SP, PR, BZ, GP, MH = (CAND + 'Private/WayfarerManufacturing.cpp', CAND + 'Private/WayfarerSessionManufacturing.cpp', CAND + 'Private/WayfarerShipProfile.cpp', CAND + 'Private/WayfarerProcessing.cpp', CAND + 'Private/WayfarerBusiness.cpp', CAND + 'Private/WayfarerGameplay.cpp', CAND + 'Public/WayfarerManufacturing.h')
need('constants', MH, 'constexpr int32 Schema=18,Input=4,Fee=150,Cycles=2;')
QUOTE = ['请到启明港制造。', '请先完成当前委托。', '已拥有冷链组件。', '完成矿场补给后开放制造。', '已有制造工单。', '请先领取加工成品。', '需要自备 4 U 工程配件。', '制造费不足，需要 150 CR。', '暂时无法制造。']
STATUS = ['请回启明港安装。', '组件制造中。', '请先完成当前委托。', '请先清空货舱。', '暂时无法安装，组件保留。']
for i, m in enumerate(QUOTE): need('quote_%d' % i, MC, 'Reject("%s")' % m)
for i, m in enumerate(STATUS): need('status_%d' % i, MC, 'TEXT("%s")' % m)
RESULT = ['存档已保护。', '存档已保护，操作未生效。', '制造报价已变化，请重新查看。', '制造未受理，物料保留。', '冷链组件已开始制造。', '制造工单已变化，请重新查看。', '安装未完成，组件保留。', '冷链配置已安装。']
for i, m in enumerate(RESULT): need('result_%d' % i, SM, '"%s"' % m)
need('statusFields', MC, '{"ready",Remaining==0},{"cost",I(J,"input_cost")+I(J,"fee")},{"canInstall",Reason.IsEmpty()},{"reason",Reason}});'); need('quoteFields', MC, 'return Make({{"ok",true},{"event",Event},{"price",Fee},{"revision",A(E,"ledger").Num()}});')
need('startEntry', MC, '{"cycle",Cycle},{"ready_cycle",Cycle+Cycles},{"input_units",Input},{"input_cost",Cost},{"fee",Fee},{"delta",-Fee}});'); need('fitEntry', MC, '{"from",WFShipProfile::Current(E)},{"to","cold_chain"},{"cost",I(J,"input_cost")+I(J,"fee")},{"delta",0}});')
need('startNeedsPartsOnly', MC, 'S(M(E,"market"),"last_port")!=TEXT("haven")||Cycle>MAX_int32-Cycles||I(Parts,"units")<Input)return nullptr;'); need('fitNeedsEmptyHold', MC, 'I(M(E,"market"),"cycle")<I(J,"ready_cycle")||WFEconomy::Units(E)!=0)return nullptr;')
need('gameStart', GP, 'bool FWayfarerGameplay::StartManufacturing(const Map& Quote){if(!RemoteServices()||Cargo.Busy())return false;auto Before=Clone(Session.Data());auto Result=Session.StartManufacturing(Quote);Message=Result.Message;if(Result.Ok)Cargo.Enqueue(Before,Session.Data());return Result.Ok;}')
need('gameInstall', GP, 'bool FWayfarerGameplay::InstallManufacturedModule(int32 JobId){if(!RemoteServices()||Cargo.Busy())return false;auto Result=Session.InstallManufacturedModule(JobId);')
need('directBlocked', SP, 'Reject("已有冷链组件制造工单。")'); need('directNeedsExactly4U', SP, 'if(WFEconomy::Units(E)!=Qty||I(Parts,"units")<Qty)return nullptr;'); need('processingBlocked', PR, 'Reject("请先完成组件制造工单。")')
for i, m in enumerate(['当前配置。', '请到启明港改装。', '需要自备 4 U 工程配件。', '请先清空其余货物。', '余额不足，需要 300 CR。']): need('profile_%d' % i, SP, 'Reject("%s")' % m)
need('factoryCost', BZ, 'const double ManufacturingCost=Module->Values.IsEmpty()?0:N(Module,"input_cost")+N(Module,"fee");'); need('fitIsInvestment', BZ, 'else if(Kind==TEXT("module_fit"))Investment+=N(R,"cost");'); need('summaryField', BZ, '{"manufacturingCost",ManufacturingCost}')
# existing, installed wording that the sample reuses
HUD, SES, VB = SRC + 'WayfarerClientHUD.cpp', SRC + 'WayfarerSession.cpp', SRC + 'WayfarerViewBusiness.cpp'
need('guardReasons', HUD, 'G.Cargo.Busy()?TEXT("等待装卸完成。"):!G.RemoteServices()?TEXT("停靠后在驾驶或站点服务界面操作。")', 'installed'); need('writeFailure', SES, 'return Failure(TEXT("保存失败，本次操作未生效。"));', 'installed')
need('processingTitle', HUD, 'Line(Body,TEXT("委托加工"),20);', 'installed'); need('processingBrowse', HUD, 'Line(Body,TEXT("自带矿料 4 U → 工程配件 4 U"),16);', 'installed'); need('processingTerm', HUD, 'Line(Body,TEXT("工期：两段航程 · 启明港领取"),15);', 'installed')
need('processingState', HUD, 'FString::Printf(TEXT("加工中 · 还需完成 %d 段航程"),I(Status,"remaining"))', 'installed'); need('processingReasonRule', HUD, 'if(B(Status,"ready")||G.Session.Dock()!=TEXT("haven"))Line(Body,S(Status,"reason"),15);', 'installed')
need('processingDropsQuoteOnSubmit', HUD, 'ProcessingQuote.Reset();ProcessingError=!Game.StartProcessing(Quote);', 'installed')
need('processingGuard', HUD, 'G.RemoteServices()&&!G.Cargo.Busy()&&!G.Session.ReadOnly)];', 'installed'); need('marketBalance', HUD, 'Line(Body,FString::Printf(TEXT("余额  %d CR"),I(D,"credits")),19);', 'installed')
need('ledgerFactoryLine', HUD, 'if(N(B0,"processingCost")>0)Line(Body,FString::Printf(TEXT("厂内物料与成品成本 %.0f CR"),N(B0,"processingCost")),16);', 'installed'); need('ledgerInvestmentWord', VB, '改装投入 %.0f', 'installed'); need('ledgerInventoryLine', VB, '在船购货成本 %.0f CR · 尚未兑现', 'installed')
ENG = rd(os.path.join(HERE, 'engine.js')); VIEW = rd(os.path.join(HERE, 'view.js'))
for m in set(QUOTE + STATUS + RESULT + ['已有冷链组件制造工单。', '当前配置。', '请到启明港改装。', '请先清空其余货物。', '余额不足，需要 300 CR。', '保存失败，本次操作未生效。']): assert "'%s'" % m in ENG, ('engine.js does not carry the candidate message', m)
said = set(re.findall(r"'([^']*[一-鿿][^']*。)'", ENG)); known = set(QUOTE + STATUS + RESULT + ['已有冷链组件制造工单。', '当前配置。', '请到启明港改装。', '请先清空其余货物。', '余额不足，需要 300 CR。', '保存失败，本次操作未生效。', '报价已变化，请重新查看。'])
assert said <= known, ('engine.js says something the candidate does not', said - known)
assert 'const INPUT = 4, FEE = 150, CYCLES = 2, SCHEMA = 18' in ENG and "'等待装卸完成。'" in VIEW and "'停靠后在驾驶或站点服务界面操作。'" in VIEW and "'存档已保护。'" in VIEW
# reuse of the accepted UI-13 page (names, nav, ports) by SHA
U13 = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-13-ship-specialization-v1', 'staging-p1'); U13SHA = '3a0c43db300b79a38132c22027c3cf7692ed4e83438704b8af7d0418881aacc1'; assert sha(os.path.join(U13, 'SHA256SUMS.txt')) == U13SHA
R13 = jl(os.path.join(U13, 'specialization.json'))['rules']; MEAS = CON['measuredCandidate']; assert (MEAS['creditsBefore'], MEAS['creditsAfterStartAndFit'], MEAS['inputCost'], MEAS['factoryCostAndOneFitInvestment']) == (9200, 9050, 322, 472)
STATE = {'credits': MEAS['creditsBefore'], 'stage': 'available', 'dock': 'haven', 'lastPort': 'haven', 'cycle': 12, 'industry': True, 'processingJob': False, 'hold': {'parts': {'units': 4, 'cost': MEAS['inputCost']}, 'other': {'units': 0, 'cost': 0}}, 'holdLevel': 1,
         'manufacturing': {'next_id': 1, 'job': None}, 'ledger': [], 'schema': 17}
D = {'task': 'ART-UI-16 module manufacturing staging-p0 (MAIN445)', 'contract': {'path': 'Starship-Unreal-Lab/' + CONP, 'sha256': sha(lab(CONP))}, 'gameplayEnabled': False, 'installed': False,
     'candidate': {'path': 'Starship-Unreal-Lab/' + CAND, 'manifestSha256': CON['sourceManifest']['sha256'], 'files': FILES, 'isolated': True, 'note': 'rules, fields and messages come from this candidate; it is not installed and its numbers are not final'},
     'recipe': {'input': 4, 'fee': 150, 'cycles': 2, 'schema': 18, 'balanceStatus': CON['recipe']['balanceStatus']}, 'messages': {'quote': QUOTE, 'status': STATUS, 'result': RESULT, 'directAssemblyWhileJob': '已有冷链组件制造工单。', 'processingWhileJob': '请先完成组件制造工单。',
                                                                                                                            'guardBusy': '等待装卸完成。', 'guardNotInService': '停靠后在驾驶或站点服务界面操作。', 'writeFailure': '保存失败，本次操作未生效。'},
     'names': {'freight': R13['names']['freight'], 'cold_chain': R13['names']['cold_chain']}, 'nav': R13['nav'], 'ports': R13['ports'], 'upgrades': [[R13['names']['hold'], 1], [R13['names']['insulation'], 0], [R13['names']['reliability'], 0]],
     'reusedFrom': {'package': 'ART-UI-13-ship-specialization-v1/staging-p1', 'sha256': U13SHA, 'what': 'page frame, nav, names, colours, button and row styles'},
     'fixture': {'state': STATE, 'origin': {'credits 9200 and parts cost 322': 'contract measuredCandidate (synthetic native run on the MAIN437 seed, not Shipping, not a personal save)', 'hold level 1': 'MAIN444 comparison point', 'cycle 12, other cargo cost 40 CR/U': 'author filler, never drawn'}, 'measured': MEAS},
     'anchors': A}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'manufacturing.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
T = rd(os.path.join(HERE, 'manufacturing.template.html'))
for mk, v in (('/*@ENGINE@*/', ENG), ('/*@VIEW@*/', VIEW), ('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False))): assert T.count(mk) == 1, mk; T = T.replace(mk, v)
open(os.path.join(W, 'manufacturing-sample.html'), 'w', encoding='utf-8', newline='\n').write(T)
print('MF_PREP candidate files', len(FILES), '| anchors', len(A), '(installed %d)' % sum(1 for a in A.values() if a['from'] == 'installed'), '| messages', len(QUOTE), len(STATUS), len(RESULT), '| html', len(T))
