"""MAIN450 isolated shipyard order / ownership overlay, never production writes."""
import hashlib,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import write,sha
from Workflow.plan import create
from Workflow.shared_markdown import insert_before
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime';E=LAB/'Automation/Evidence/Shipbuilding450'
def build():
    data={};original={}
    def edit(name,old,new):
        if name not in data:
            data[name]=(SRC/name).read_text('utf-8-sig');original[name]=sha(SRC/name)
        assert data[name].count(old)==1,(name,old)
        data[name]=data[name].replace(old,new,1)
    def include(name):
        first=(SRC/name).read_text('utf-8-sig').splitlines()[0]
        edit(name,first,first+'\n#include "WayfarerShipbuilding.h"')
    edit('Public/WayfarerCatalog.h','LatestSaveSchema=18','LatestSaveSchema=19')
    edit('Public/WayfarerSaveStore.h','LatestEnvelopeVersion=27','LatestEnvelopeVersion=28')
    edit('Private/WayfarerSaveStore.cpp','int32 EnvelopeVersion(const Map& State){','int32 EnvelopeVersion(const Map& State){if(I(State,"state_schema")>=19)return 28;')
    edit('Public/WayfarerSession.h','    bool ReadOnly=false;','    bool ReadOnly=false;\n    bool ShipbuildingCandidate=false; // Isolated commissioning prototype; not a saved switch.')
    edit('Public/WayfarerSession.h','    WFData::Map ManufacturingQuote() const;',
         '    WFData::Map ShipbuildingQuote(const FString& Action,int32 Qty=0,int32 JobId=0) const;\n    FWayfarerActionResult ConfirmShipbuilding(const WFData::Map& Quote);\n    WFData::Map ManufacturingQuote() const;')
    edit('Public/WayfarerGameplay.h','    bool StartManufacturing(const WFData::Map& Quote);',
         '    bool ConfirmShipbuilding(const WFData::Map& Quote);\n    bool StartManufacturing(const WFData::Map& Quote);')
    edit('Private/WayfarerGameplay.cpp','bool FWayfarerGameplay::StartManufacturing(const Map& Quote)',
         'bool FWayfarerGameplay::ConfirmShipbuilding(const Map& Quote){if(!RemoteServices()||Cargo.Busy())return false;auto Before=Clone(Session.Data());auto Result=Session.ConfirmShipbuilding(Quote);Message=Result.Message;if(Result.Ok)Cargo.Enqueue(Before,Session.Data());return Result.Ok;}\nbool FWayfarerGameplay::StartManufacturing(const Map& Quote)')
    include('Private/WayfarerCatalog.cpp')
    edit('Private/WayfarerCatalog.cpp','if(WFManufacturing::Unsupported(D)||WFShipProfile::Unsupported(D))',
         'if(WFShipbuilding::Unsupported(D)||WFManufacturing::Unsupported(D)||WFShipProfile::Unsupported(D))')
    include('Private/WayfarerEconomy.cpp')
    edit('Private/WayfarerEconomy.cpp','        else if(Kind.StartsWith(TEXT("module_")))',
         '        else if(Kind.StartsWith(TEXT("shipyard_"))){if(I(D,"state_schema")<WFShipbuilding::Schema||!WFShipbuilding::Replay(Replay,Entry))return false;}\n        else if(Kind.StartsWith(TEXT("module_")))')
    edit('Private/WayfarerEconomy.cpp','return WFManufacturing::Valid(D,Replay)&&','return WFShipbuilding::Valid(D,Replay)&&WFManufacturing::Valid(D,Replay)&&')
    edit('Private/WayfarerBusiness.cpp','        else if(Kind==TEXT("module_fit"))Investment+=N(R,"cost");',
         '        else if(Kind==TEXT("module_fit"))Investment+=N(R,"cost");\n        else if(Kind==TEXT("shipyard_collect"))Investment+=N(R,"cost");')
    edit('Private/WayfarerBusiness.cpp','    double HeldCost=0;',
         '    const auto Ship=M(M(E,"shipbuilding"),"job");const double ShipbuildingCost=Ship->Values.IsEmpty()?0:N(Ship,"input_cost")+N(Ship,"fee");\n    double OwnedShipCost=0;for(auto V:A(M(E,"shipbuilding"),"ships"))OwnedShipCost+=N(V->AsObject(),"construction_cost");\n    double HeldCost=0;')
    edit('Private/WayfarerBusiness.cpp','{"manufacturingCost",ManufacturingCost}',
         '{"manufacturingCost",ManufacturingCost},{"shipbuildingCost",ShipbuildingCost},{"ownedShipCost",OwnedShipCost}')
    edit('Private/WayfarerBusiness.cpp','        if(Kind==TEXT("module_start"))',
         '        if(In(Kind,{"shipyard_supply","shipyard_return"})){if(Remaining>0)return {};HeldParts+=(Kind==TEXT("shipyard_return")?1:-1)*I(Row,"qty");}\n        if(Kind==TEXT("module_start"))')
    for filename in ('WayfarerShipbuilding.h','WayfarerShipbuilding.cpp','WayfarerSessionShipbuilding.cpp','WayfarerVessel.h','WayfarerVessel.cpp'):
        name=('Public/' if filename.endswith('.h') else 'Private/')+filename
        assert not (SRC/name).exists(),name
        p=HERE/filename if 'Shipbuilding' in filename else LAB/'Tools/Vessel449/candidate'/name
        data[name]=p.read_text('utf-8-sig');original[name]=None
    changes=[]
    for name,body in data.items():
        p=HERE/'candidate'/name;p.parent.mkdir(parents=True,exist_ok=True);encoded=body.encode()
        if not p.exists() or p.read_bytes()!=encoded:p.write_bytes(encoded)
        changes.append(dict(path=name,baseline=original[name],sha256=sha(p)))
    write(E/'candidate.json',dict(task='MAIN450',installed=False,productionUnchanged=True,changes=changes))
    write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()],task='MAIN450',test_only=True,impacts=('core','transaction'),
        scope_review='Isolated schema19/envelope28 shipbuilding. Full existing native domain/save audit against unmodified MAIN448; actual batch unload/withdraw, four different-port arrivals, exact older-save backup, refused writes/retry, cross-process ownership and corruption protection. No UI/actor swap/art/GPU change. Shipping and release pending real ship integration, never counted passed.'))
    return {name:(HERE/'candidate'/name).read_bytes() for name in data}
if __name__=='__main__':
    build()
    block='''## MAIN450 · 委托造船材料、工单与归属（Codex，2026-11-11，进行中）

上轮仅核对MAIN449交接，无新增玩法。本轮Tools/Shipbuilding450在隔离副本接分批交件、开工前取回、开工付款、异港航程推进和完工领船。校验用配方40U配件+4000CR/四次异港到站，只作事务与经营成本探针，尚未批准正式售价/工期。默认开关关闭，不创建购船界面，不以归属记录宣称C03可登船或驾驶；实际船体与换船仍待灰模接入。

新账目shipyard_supply/return/start/collect按完整账本重放；货物成本在船舱、船厂与已交付飞船之间转移，不当成重复现金支出或售货利润。第一次显式操作才候选schema19/envelope28并保留旧字节，拒写/过期报价/双提交保持钱货工单；独立档跨进程验证。因改存档共享核心，补完整原生回归对当前448基线，不重复旧UI画面；CPU不冒称Shipping/GPU。正式源码、桌面和编辑器仍448。

给Claude：MAIN449雪鸮灰模主任务和同包冷却检修空间备用不变；已落盘契约e1635f00…继续，直接复用测量。无需为本轮造船事务出新UI、模型或包；40U/4000CR/四次到站不是作者制作参数。个人档完全不读写，Unity/冻结包保持，后台普通令牌NullRHI，测试后恢复宿主并按白名单清理重复临时物。结果后补本段。

'''
    for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        insert_before(p,'## MAIN449 · 固定船型建造前置',block,identity='## MAIN450 · 委托造船材料、工单与归属')
    write(E/'contract.json',dict(task='MAIN450',candidateOnly=True,featureFlag='ShipbuildingCandidate=false',
        recipe=dict(id='snowowl_c03_trial_v1',partsUnits=40,feeCR=4000,arrivals=4,balanceApproved=False),
        origin='MAIN449 C03 definition; existing manufacturing transaction and market-cycle semantics',
        phases=['supply','building','ready','owned-parked'],withdrawBeforeStart=True,switchShipImplemented=False,
        schema=19,envelope=28,authorTaskUnchanged='MAIN449',desktop=448))
    print('MAIN450 scope and isolated sources prepared.')
