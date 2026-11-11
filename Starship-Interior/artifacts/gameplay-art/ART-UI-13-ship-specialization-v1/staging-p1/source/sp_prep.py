# ART-UI-13 ship specialization staging-p1 (Claude, MAIN437): data step. Rule values come from the MAIN437 contract and are cross-checked against the
# in-progress source (WayfarerShipProfile.cpp, Refit299 in WayfarerWorkbench298.inl), each rule asserted with its line. The source is under development:
# its SHA at build time is recorded, and a changed line stops the build so that the sample is read against the code again.
# Usage: python sp_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/')); rd = lambda rel: open(lab(rel), encoding='utf-8').read(); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CONP, REVP = 'Docs/ArtContracts/ART-UI-13-ship-specialization-main437.json', 'Docs/ArtContracts/ART-UI-13-specialization-main437-review.json'; CON = json.load(open(lab(CONP), encoding='utf-8')); REV = json.load(open(lab(REVP), encoding='utf-8')); SOURCE = {}
def need(key, rel, s):
    t = rd(rel); assert s in t, ('the in-progress source changed: read it again', key, s); SOURCE[key] = {'file': rel, 'line': t[:t.index(s)].count('\n') + 1, 'text': s}; return t
E, C, B, CG, SP = SRC + 'WayfarerEconomy.cpp', SRC + 'WayfarerColdChain.cpp', SRC + 'WayfarerWorkbench298.inl', SRC + 'WayfarerCargo.cpp', SRC + 'WayfarerShipProfile.cpp'
# ---- rules
need('capacity', E, 'int32 Capacity(const Map& E){return 24+4*Level(E,TEXT("hold"))+WFShipProfile::CapacityOffset(E);}'); need('capacityOffset', SP, 'int32 CapacityOffset(const Map& E){return Current(E)==TEXT("cold_chain")?-4:0;}')
need('warmRate', C, 'double WarmRate(int32 Grade){const double Rates[]={.18,.12,.08};'); need('profileWarm', SP, 'return WFCold::WarmRate(Insulation)*(Current(E)==TEXT("cold_chain")?.5:1.);'); need('faultChance', C, 'const int32 Rates[]={40,25,10};')
need('upgradePrice', E, 'KeyName==TEXT("hold")?900*(Prior+1):KeyName==TEXT("insulation")?700*(Prior+1):KeyName==TEXT("reliability")?800*(Prior+1):0;'); need('quoteMaxed', E, 'if(Current>=2)return Reject("已安装最高等级。");'); need('quoteFunds', E, 'if(I(D,"credits")<Price)return Reject("改装余额不足。");')
need('defaultProfile', SP, 'FString Profile=TEXT("freight");'); need('purchase', SP, 'const bool Purchase=Profile==TEXT("cold_chain")&&!OwnedCold(E);'); need('partsAndFee', SP, 'const int Qty=Purchase?4:0,Fee=Purchase?300:0;')
need('holdMustMatch', SP, 'if(WFEconomy::Units(E)!=Qty||I(Parts,"units")<Qty)return nullptr;'); need('rejectDock', SP, 'if(S(M(D,"flight"),"dock")!=TEXT("haven"))return Reject("请到启明港改装。");')
need('rejectStage', SP, 'if(!In(S(D,"stage"),{"available","settled"}))return Reject("请先完成当前委托。");'); need('rejectParts', SP, 'I(M(M(E,"hold"),"parts"),"units")<4)return Reject("需要自备 4 U 工程配件。");')
need('rejectCargo', SP, 'if(!Event)return Reject("请先清空其余货物。");'); need('rejectCredits', SP, 'if(I(D,"credits")<I(Event,"fee"))return Reject("余额不足，需要 300 CR。");'); need('staleQuote', SP, 'if(!Expected||!Equal(V(Expected).Data,V(Event).Data))return false;')
# ---- the page (Refit299)
need('refitNames', B, 'return Id==TEXT("hold")?TEXT("货舱扩容"):Id==TEXT("insulation")?TEXT("隔热增强"):TEXT("可靠性提升");'); need('refitCaption', B, 'FString::Printf(TEXT("     %d / 2"),L);'); need('group', B, 'Line(Mid,TEXT("专长"),22);')
need('profileCaption', B, 'FString(Cold?TEXT("冷链运输"):TEXT("通用货运"))+(Selected?TEXT("     当前"):TEXT(""));')
need('rowSlots', B, 'Row298(Detail,TEXT("可用货位"),FString::Printf(TEXT("%d U"),24+4*WFEconomy::Level(E,TEXT("hold"))-(Cold?4:0)));'); need('rowProfileWarm', B, 'Row298(Detail,TEXT("故障升温"),FString::Printf(TEXT("%.2f °C/s"),WFCold::WarmRate(WFEconomy::Level(E,TEXT("insulation")))*(Cold?.5:1.)));')
need('rowEquipment', B, 'if(Cold)Row298(Detail,TEXT("设备占位"),TEXT("4 U"));'); need('currentHasNoAction', B, 'if(Current)return;'); need('rowsPurchase', B, 'if(Cold&&!Owned){Row298(Detail,TEXT("自备配件"),TEXT("4 U"));Row298(Detail,TEXT("装配费"),CR298(300));}')
need('rowSwitch', B, 'else Row298(Detail,TEXT("切换费用"),CR298(0));'); need('reasonLine', B, 'if(!B(Offer,"ok"))Line(Detail,S(Offer,"message"));'); need('rowAfterProfile', B, 'Row298(Detail,TEXT("完成后余额"),CR298(I(D,"credits")-I(UpgradeQuote,"price")));')
need('confirmLabels', B, 'DockOrderFailure().IsEmpty()?(Cold&&!Owned?TEXT("确认装配"):TEXT("确认切换")):TEXT("重试安装")'); need('quoteLabels', B, 'Cold&&!Owned?TEXT("查看价格"):TEXT("切换配置")'); need('actionGate', B, 'B(Offer,"ok")&&!G.Cargo.Busy()&&!G.Session.ReadOnly,true);')
need('cancelQuote', B, 'BenchAction(TEXT("upgrade:cancel"),TEXT("取消报价"),[this](){CloseRefitQuote();});'); need('unsavedAlert', B, 'return Refit.StartsWith(TEXT("profile_"))?TEXT("改装未保存，余额、配件和配置未变。"):TEXT("改装未保存，余额和等级未变。");')
need('failedWriteKeepsQuote', B, 'UnsavedOrderStep=TEXT("upgrade");'); need('rowCapacity', B, 'Row298(Detail,TEXT("容量"),FString::Printf(TEXT("%d → %d U"),WFEconomy::Capacity(E),WFEconomy::Capacity(E)+(Level<2?4:0)));')
need('rowWarm', B, 'Row298(Detail,TEXT("故障升温"),FString::Printf(TEXT("%.2f → %.2f °C/s"),WFShipProfile::WarmRate(E,Level),WFShipProfile::WarmRate(E,Level+1)));'); need('rowFault', B, 'Row298(Detail,TEXT("常规故障率"),FString::Printf(TEXT("%d%% → %d%%"),')
need('rowPrice', B, 'Row298(Detail,TEXT("价格"),CR298(I(Offer,"price")),WFBenchColor::Text,true);'); need('rowAfter', B, 'Row298(Detail,TEXT("安装后余额"),CR298(I(D,"credits")-I(Offer,"price")),WFBenchColor::Text,true);')
need('navSections', B, '{TEXT("market"),TEXT("交易")},{TEXT("orders"),TEXT("委托")},{TEXT("upgrades"),TEXT("升级")},{TEXT("crew"),TEXT("船员")},{TEXT("ledger"),TEXT("账本")},{TEXT("supply"),TEXT("补给")}')
need('bayCapacity', CG, 'const int32 FWayfarerCargo::BayCapacity[5]={8,8,4,8,4};'); need('bayInstalled', SRC + 'WayfarerCabinPresentation.cpp', 'Installed[J]=J!=2&&J!=4||Level>=(J==2?1:2);'); need('loadOrder', CG, 'for(int32 B:{0,1,3,2,4})for(int32 J=0;J<BayCapacity[B];J++)Addresses.Add(')
# ---- the contract says the same
assert CON['base']['payloadCapacityU'] == '24 + 4 * holdLevel' and CON['cold']['payloadCapacityU'] == '20 + 4 * holdLevel' and CON['base']['failureWarmRateCPerSec'] == [0.18, 0.12, 0.08] and CON['cold']['failureWarmRateCPerSec'] == [0.09, 0.06, 0.04]
assert CON['cold']['installPartsU'] == 4 and CON['cold']['installPriceCR'] == 300 and CON['base']['installPartsU'] == 0 and CON['base']['installPriceCR'] == 0 and REV['copy']['failure'] == '改装未保存，余额、配件和配置未变。' and REV['fixtureReference']['installedProfile'] == 'freight'
FX = json.load(open(os.path.join(HERE, 'fixture.json'), encoding='utf-8')); assert FX['profile'] in ('freight', 'cold_chain') and FX['dock'] == 'haven' and all(0 <= FX['levels'][k] <= 2 for k in ('hold', 'insulation', 'reliability'))
D = {'task': 'ART-UI-13 ship specialization staging-p1 (MAIN437)', 'contract': {'path': 'Starship-Unreal-Lab/' + CONP, 'sha256': sha(lab(CONP))}, 'review': {'path': 'Starship-Unreal-Lab/' + REVP, 'sha256': sha(lab(REVP))}, 'gameplayEnabled': CON['gameplayEnabled'],
     'rules': {'capacityBase': 24, 'capacityPerHoldLevel': 4, 'coldCapacityOffset': -4, 'warmRate': [0.18, 0.12, 0.08], 'coldWarmFactor': 0.5, 'faultChance': [40, 25, 10], 'priceBase': {'hold': 900, 'insulation': 700, 'reliability': 800}, 'maxLevel': 2,
               'coldParts': 4, 'coldFee': 300, 'refitDock': 'haven', 'openStages': ['available', 'settled'], 'names': {'hold': '货舱扩容', 'insulation': '隔热增强', 'reliability': '可靠性提升', 'freight': '通用货运', 'cold_chain': '冷链运输'},
               'ports': {'haven': '启明港', 'relay': '远望站'}, 'bayCapacity': [8, 8, 4, 8, 4], 'bayNeedsHoldLevel': [0, 0, 1, 0, 2], 'loadOrder': [0, 1, 3, 2, 4],
               'messages': {'maxed': '已安装最高等级。', 'funds': '改装余额不足。', 'dock': '请到启明港改装。', 'stage': '请先完成当前委托。', 'parts': '需要自备 4 U 工程配件。', 'cargo': '请先清空其余货物。', 'credits': '余额不足，需要 300 CR。', 'unsavedProfile': '改装未保存，余额、配件和配置未变。'},
               'nav': [['market', '交易', 1], ['orders', '委托', 2], ['upgrades', '升级', 3], ['crew', '船员', 4], ['ledger', '账本', 5], ['supply', '补给', 6]]},
     'fixture': {k: FX[k] for k in ('dock', 'stage', 'credits', 'levels', 'profile', 'ownedCold', 'hold', 'busy', 'readOnly')}, 'syntheticCredits': FX['syntheticCredits'],
     'sourceFilesAtBuild': {rel: sha(lab(rel)) for rel in sorted({v['file'] for v in SOURCE.values()})}, 'sourceStatus': 'in development (MAIN437): anchors are the lines of the build moment', 'source': SOURCE}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'specialization.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('SP_PREP anchors', len(SOURCE))
