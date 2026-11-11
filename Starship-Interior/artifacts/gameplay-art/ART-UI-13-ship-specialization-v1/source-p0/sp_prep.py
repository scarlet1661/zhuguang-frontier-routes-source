# ART-UI-13 ship specialization staging-p0 (Claude, MAIN436): data step. Reads the installed source (each rule asserted with its line, each file with the
# SHA the contract names), the contract and fixture.json, and writes <work>/specialization.json for the sample. Nothing is invented here: what the
# installed game has goes to "existing"; what the two profiles would need stays null until engineering fills fixture.json.
# Usage: python sp_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.split('/')); rd = lambda rel: open(lab(rel), encoding='utf-8').read(); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CONP = 'Docs/ArtContracts/ART-UI-13-ship-specialization-main436.json'; CON = json.load(open(lab(CONP), encoding='utf-8')); SOURCE = {}
for rel, h in CON['sourceHashes'].items(): assert sha(lab(rel)) == h, ('source changed since the contract: read it again', rel)
def need(key, rel, s):
    t = rd(rel); assert s in t, (key, s); SOURCE[key] = {'file': rel, 'line': t[:t.index(s)].count('\n') + 1, 'text': s}; return t
E, C, B, CG = SRC + 'WayfarerEconomy.cpp', SRC + 'WayfarerColdChain.cpp', SRC + 'WayfarerWorkbench298.inl', SRC + 'WayfarerCargo.cpp'
need('capacity', E, 'int32 Capacity(const Map& E){return 24+4*Level(E,TEXT("hold"));}')
need('upgradePrice', E, 'KeyName==TEXT("hold")?900*(Prior+1):KeyName==TEXT("insulation")?700*(Prior+1):KeyName==TEXT("reliability")?800*(Prior+1):0;')
need('quoteMaxed', E, 'if(Current>=2)return Reject("已安装最高等级。");'); need('quoteFunds', E, 'if(I(D,"credits")<Price)return Reject("改装余额不足。");')
need('warmRate', C, 'double WarmRate(int32 Grade){const double Rates[]={.18,.12,.08};'); need('faultChance', C, 'const int32 Rates[]={40,25,10};')
need('refitNames', B, 'return Id==TEXT("hold")?TEXT("货舱扩容"):Id==TEXT("insulation")?TEXT("隔热增强"):TEXT("可靠性提升");')
need('refitCaption', B, 'FString::Printf(TEXT("     %d / 2"),L);'); need('refitPickClosesQuote', B, '[this,Id](){Refit=Id;CloseRefitQuote();}')
need('rowCapacity', B, 'Row298(Detail,TEXT("容量"),FString::Printf(TEXT("%d → %d U"),WFEconomy::Capacity(E),WFEconomy::Capacity(E)+(Level<2?4:0)));')
need('rowWarm', B, 'Row298(Detail,TEXT("故障升温"),FString::Printf(TEXT("%.2f → %.2f °C/s"),WFCold::WarmRate(Level),WFCold::WarmRate(Level+1)));')
need('rowFault', B, 'Row298(Detail,TEXT("常规故障率"),FString::Printf(TEXT("%d%% → %d%%"),'); need('rowPrice', B, 'Row298(Detail,TEXT("价格"),CR298(I(Offer,"price")),WFBenchColor::Text,true);')
need('rowAfter', B, 'Row298(Detail,TEXT("安装后余额"),CR298(I(D,"credits")-I(Offer,"price")),WFBenchColor::Text,true);')
need('confirmOrRetry', B, 'DockOrderFailure().IsEmpty()?TEXT("确认安装"):TEXT("重试安装")'); need('cancelQuote', B, 'BenchAction(TEXT("upgrade:cancel"),TEXT("取消报价"),[this](){CloseRefitQuote();});')
need('viewPrice', B, 'TEXT("查看价格"),[this](){UnsavedOrderStep.Empty();UpgradeQuote=Runtime->Game->Session.UpgradeQuote(Refit);Rebuild();}'); need('actionGate', B, 'B(Offer,"ok")&&!G.Cargo.Busy()&&!G.Session.ReadOnly,true);')
need('unsavedAlert', B, 'return TEXT("改装未保存，余额和等级未变。");'); need('failedWriteKeepsQuote', B, 'UnsavedOrderStep=TEXT("upgrade");')
need('navSections', B, '{TEXT("market"),TEXT("交易")},{TEXT("orders"),TEXT("委托")},{TEXT("upgrades"),TEXT("升级")},{TEXT("crew"),TEXT("船员")},{TEXT("ledger"),TEXT("账本")},{TEXT("supply"),TEXT("补给")}')
need('bayCapacity', CG, 'const int32 FWayfarerCargo::BayCapacity[5]={8,8,4,8,4};'); need('bayInstalled', SRC + 'WayfarerCabinPresentation.cpp', 'Installed[J]=J!=2&&J!=4||Level>=(J==2?1:2);')
EX = CON['existingOnly']; assert EX['failureWarmRateCPerSec'] == [0.18, 0.12, 0.08] and EX['capacityFormula'].startswith('24 + 4 * holdLevel')
FX = json.load(open(os.path.join(HERE, 'fixture.json'), encoding='utf-8')); PF = list(CON['plannedFields']); ids = [d['id'] for d in CON['directions']]
assert list(FX['profiles']) == ids and all(list(FX['profiles'][i]) == PF for i in ids) and all(0 <= FX['levels'][k] <= 2 for k in ('hold', 'insulation', 'reliability')) and FX['installedProfile'] in (None, *ids)
D = {'task': 'ART-UI-13 ship specialization staging-p0 (MAIN436)', 'contract': {'path': 'Starship-Unreal-Lab/' + CONP, 'sha256': sha(lab(CONP))}, 'gameplayEnabled': CON['gameplayEnabled'],
     'existing': {'capacityBase': 24, 'capacityPerHoldLevel': 4, 'warmRate': [0.18, 0.12, 0.08], 'faultChance': [40, 25, 10], 'priceBase': {'hold': 900, 'insulation': 700, 'reliability': 800}, 'maxLevel': 2,
                  'names': {'hold': '货舱扩容', 'insulation': '隔热增强', 'reliability': '可靠性提升'}, 'bayCapacity': [8, 8, 4, 8, 4], 'bayNeedsHoldLevel': [0, 0, 1, 0, 2],
                  'messages': {'maxed': '已安装最高等级。', 'funds': '改装余额不足。', 'unsaved': '改装未保存，余额和等级未变。'}, 'nav': [['market', '交易', 1], ['orders', '委托', 2], ['upgrades', '升级', 3], ['crew', '船员', 4], ['ledger', '账本', 5], ['supply', '补给', 6]]},
     'profiles': [{'id': d['id'], 'label': d['label']} for d in CON['directions']], 'plannedFields': PF, 'fixture': {k: FX[k] for k in ('dockName', 'credits', 'levels', 'installedProfile', 'profiles')},
     'sourceFiles': {rel: h for rel, h in CON['sourceHashes'].items()}, 'source': SOURCE}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'specialization.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('SP_PREP anchors', len(SOURCE), 'planned fields null:', sum(v is None for p in FX['profiles'].values() for v in p.values()), 'of', len(PF) * 2)
