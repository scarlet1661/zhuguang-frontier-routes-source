"""Isolated first-vessel handover. Production and author packages are read-only."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel459'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import write,sha
from Workflow.plan import create
from Workflow.shared_markdown import insert_before
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'

def build():
    overlay=LAB/'Tools/Shipbuilding450/candidate';data={}
    def load(name):
        if name not in data:
            p=overlay/name if (overlay/name).exists() else SRC/name
            data[name]=p.read_text('utf-8-sig')
        return data[name]
    def edit(name,old,new):
        body=load(name);assert body.count(old)==1,(name,old);data[name]=body.replace(old,new,1)
    def include(name):
        first=load(name).splitlines()[0];edit(name,first,first+'\n#include "WayfarerFleet.h"')
    edit('Public/WayfarerCatalog.h','LatestSaveSchema=19','LatestSaveSchema=20')
    edit('Public/WayfarerSaveStore.h','LatestEnvelopeVersion=28','LatestEnvelopeVersion=29')
    edit('Private/WayfarerSaveStore.cpp','int32 EnvelopeVersion(const Map& State){','int32 EnvelopeVersion(const Map& State){if(I(State,"state_schema")>=20)return 29;')
    include('Private/WayfarerCatalog.cpp')
    edit('Private/WayfarerCatalog.cpp','if(WFShipbuilding::Unsupported(D)||','if(WFFleet::Unsupported(D)||WFShipbuilding::Unsupported(D)||')
    edit('Public/WayfarerSession.h','    bool ShipbuildingCandidate=false;',
         '    bool VesselCandidate=false; // Test-only until physical handover and client release pass.\n    WFData::Map VesselQuote(const FString& Target) const;\n    FWayfarerActionResult SwitchVessel(const WFData::Map& Quote);\n    bool ShipbuildingCandidate=false;')
    edit('Public/WayfarerGameplay.h','    bool ConfirmShipbuilding(const WFData::Map& Quote);','    bool SwitchVessel(const WFData::Map& Quote);\n    bool ConfirmShipbuilding(const WFData::Map& Quote);')
    edit('Private/WayfarerGameplay.cpp','bool FWayfarerGameplay::ConfirmShipbuilding(',
        'bool FWayfarerGameplay::SwitchVessel(const Map& Quote){if(!RemoteServices()||Cargo.Busy())return false;auto R=Session.SwitchVessel(Quote);Message=R.Message;return R.Ok;}\nbool FWayfarerGameplay::ConfirmShipbuilding(')
    include('Private/WayfarerVessel.cpp')
    edit('Private/WayfarerVessel.cpp','    if(!D||Has(D,"fleet")||Has(D,"active_ship"))return Reject("船型数据尚不受支持。");',
         '''    if(!D||Has(D,"fleet")||Has(D,"active_ship"))return Reject("船型数据尚不受支持。");
    const auto E=M(D,"economy");if(Has(E,"fleet")){
        const FString Id=WFFleet::Active(E);const auto Ships=M(WFFleet::Book(E),"ships");const auto P=Ships->TryGetField(Id);
        if(!P||P->Type!=EJson::Object)return Reject("船型数据尚不受支持。");
        auto R=P->AsObject();const auto* Def=Find(S(R,"model"),I(R,"definition"),false);if(!Def)return Reject("船型数据尚不受支持。");
        return Make({{"ok",true},{"model",Def->Id},{"definition",Def->Version},{"instance",Id},{"legacyProjection",false},{"playable",Def->Playable}});
    }''')
    include('Private/WayfarerEconomy.cpp')
    edit('Private/WayfarerEconomy.cpp','for(auto V:A(E,"ledger")){auto D=V->Type==EJson::Object?V->AsObject():Make();if(S(D,"kind")==TEXT("upgrade")',
         'for(auto V:WFFleet::EquipmentRows(E)){auto D=V->Type==EJson::Object?V->AsObject():Make();if(S(D,"kind")==TEXT("upgrade")')
    edit('Private/WayfarerEconomy.cpp','return 24+4*Level(E,TEXT("hold"))+WFShipProfile::CapacityOffset(E);',
         'return (WFFleet::Model(E)==TEXT("snowowl_c03")?32:24+4*Level(E,TEXT("hold")))+WFShipProfile::CapacityOffset(E);')
    edit('Private/WayfarerEconomy.cpp','    if(KeyName.StartsWith(TEXT("profile_")))',
         '    if(WFFleet::Model(M(D,"economy"))!=TEXT("kestrel_k01"))return Reject("此船改装尚未开放。");\n    if(KeyName.StartsWith(TEXT("profile_")))')
    edit('Private/WayfarerEconomy.cpp','        else if(Kind==TEXT("ship_fit"))',
         '        else if(Kind==TEXT("vessel_switch")){if(I(D,"state_schema")<WFFleet::Schema||!WFFleet::Replay(Replay,Entry))return false;}\n        else if(Kind==TEXT("ship_fit"))')
    edit('Private/WayfarerEconomy.cpp','!Equal(Get(M(D,"ship_drive"),"yard_rules"),V(1).Data)','!WFFleet::HasDriveRule(D,"yard_rules")')
    edit('Private/WayfarerEconomy.cpp','!Has(M(D,"ship_drive"),"patch_rules")','!WFFleet::HasDriveRule(D,"patch_rules")')
    edit('Private/WayfarerEconomy.cpp','return WFShipbuilding::Valid(D,Replay)&&','return WFFleet::Valid(D,Replay)&&WFShipbuilding::Valid(D,Replay)&&')
    include('Private/WayfarerShipProfile.cpp')
    # Both loops are exactly the same owner-filtering operation.
    body=load('Private/WayfarerShipProfile.cpp');assert body.count('for(auto Item:A(E,"ledger"))')==2
    data['Private/WayfarerShipProfile.cpp']=body.replace('for(auto Item:A(E,"ledger"))','for(auto Item:WFFleet::EquipmentRows(E))')
    # Ship-specific module installation is deferred; never install K01 equipment on C03 implicitly.
    include('Private/WayfarerManufacturing.cpp')
    edit('Private/WayfarerManufacturing.cpp','    if(S(M(D,"flight"),"dock")!=TEXT("haven"))return Reject',
         '    if(WFFleet::Model(E)!=TEXT("kestrel_k01"))return Reject("此船制造装配尚未开放。");\n    if(S(M(D,"flight"),"dock")!=TEXT("haven"))return Reject')
    for name in ('WayfarerFleet.h','WayfarerFleet.cpp','WayfarerSessionFleet.cpp'):
        data[('Public/' if name.endswith('.h') else 'Private/')+name]=(HERE/name).read_text('utf8')
    changes=[]
    for name,body in data.items():
        p=HERE/'candidate'/name;p.parent.mkdir(parents=True,exist_ok=True);b=body.encode()
        if not p.exists() or p.read_bytes()!=b:p.write_bytes(b)
        changes.append(dict(path=name,sha256=sha(p)))
    write(E/'candidate.json',dict(task='MAIN459',changes=changes,base='Shipbuilding450',installed=False))
    write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()],task='MAIN459',test_only=True,impacts=('core','transaction'),
        scope_review='Schema20/envelope29 isolated fleet selection. Replay ship equipment by ownership epochs; retain parked damage and supplies. Actual atomic synthetic saves, refusal/retry/reopen, current native core against MAIN450 accepted baseline. No player actor/GUI swap or GPU claim.'))

if __name__=='__main__':
    build()
    block='''## MAIN459 · 雪鸮停靠换船与船况归属（Codex，2026-11-11，进行中）

复用MAIN450造船归属、MAIN455–458机构/港口/机器人结果；不重验这些资产。Tools/Vessel459仅隔离接停靠空舱换船事务：旧升级按账本中的船舶切换区间归属，备件与受损推进留在原船，钱包/地区/雇佣仍属玩家；目标须同港，委托/装卸/维修/领用中拒绝。首次确认才schema20/envelope29并保留旧档字节，拒写保持原船，重试/重进不复制配置。C03定义Playable仍false，现阶段仅状态事务，不宣称实际登船/驾驶/模型换装完成；C03改装与组件装配保持关闭，32U仅沿已验四货位物理容量。

验证采用MAIN450独立owned.json，补新事务/跨进程和受影响存档核心，对照原生基线，不访问个人档。正式源/桌面/编辑器仍448，后台普通令牌NullRHI，无GPU/键鼠。Claude保持MAIN457三驾驶屏安装面及检修屏挂点备用，不重复派工；无新作者制作要求。结束后回填原生结果并清理同SHA重复临时备份。

'''
    for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        insert_before(p,'## MAIN458 · 雪鸮机器人检修接触适配',block,identity='## MAIN459 · 雪鸮停靠换船与船况归属')
    print('MAIN459 isolated state transaction prepared.')
