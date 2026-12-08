"""One-time, guarded MAIN435 source integration; never touches player profiles."""
from pathlib import Path
import sys,json
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.shared_markdown import crlf,atomic_write
from Workflow.plan import create
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
edits={}
def change(rel,old,new):
    p=SRC/rel
    if p not in edits: edits[p]=[p.read_bytes(),p.read_text('utf-8-sig')]
    text=edits[p][1]
    assert text.count(old)==1,(rel,old,text.count(old))
    edits[p][1]=text.replace(old,new)
def include(rel):
    p=SRC/rel
    first=p.read_text('utf-8-sig').splitlines()[0]
    change(rel,first,first+'\n#include "WayfarerRelayProject.h"')

change('Public/WayfarerSession.h','    Map ProcessingQuote() const;','    Map RelayQuote() const;\n    FWayfarerActionResult RestoreRelay(const Map& Quote);\n    Map ProcessingQuote() const;')
change('Public/WayfarerGameplay.h','    bool StartProcessing(const WFData::Map& Quote);','    bool RestoreRelay(const WFData::Map& Quote);\n    bool StartProcessing(const WFData::Map& Quote);')
change('Public/WayfarerCatalog.h','LatestSaveSchema=15','LatestSaveSchema=16')
change('Public/WayfarerSaveStore.h','LatestEnvelopeVersion=24','LatestEnvelopeVersion=25')
change('Private/WayfarerSaveStore.cpp','EnvelopeVersion(const Map& State){if(I(State,"state_schema")>=15)return 24;','EnvelopeVersion(const Map& State){if(I(State,"state_schema")>=16)return 25;if(I(State,"state_schema")>=15)return 24;')
for rel in ['Private/WayfarerEconomy.cpp','Private/WayfarerSession.cpp','Private/WayfarerClientHUD.cpp']:include(rel)
change('Private/WayfarerCatalog.cpp','TEXT("silent_relay")}\n    };','TEXT("silent_relay")},\n        {TEXT("relay_supply"),TEXT("中继备件补给"),{TEXT("中继备件 A"),TEXT("中继备件 B")},1100,false,TEXT("silent_relay"),1,70,50,false,TEXT("outer_hub")}\n    };')
change('Private/WayfarerCatalog.cpp','int32 ContractSchema(const FString& Id){','int32 ContractSchema(const FString& Id){if(Id==TEXT("relay_supply"))return 16;')
change('Private/WayfarerCatalog.cpp','    if(Has(M(D,"economy"),"outer_market")','    if(Has(M(D,"economy"),"relay_project")&&(Schema<16||!Equal(Get(M(M(D,"economy"),"relay_project"),"rules"),V(1).Data)))return false;\n    if(Has(M(D,"economy"),"outer_market")')
change('Private/WayfarerCatalog.cpp','bool UnsupportedState(const Map& D)\n{','bool UnsupportedState(const Map& D)\n{\n    if(Number(Get(M(M(D,"economy"),"relay_project"),"rules"))&&N(M(M(D,"economy"),"relay_project"),"rules")>1)return true;')
change('Private/WayfarerSession.cpp','    if(Reason.IsEmpty())Reason=WFTransport::SupplyReason(E,Id);','    if(Reason.IsEmpty()&&Id==TEXT("relay_supply"))Reason=WFRelayProject::SupplyReason(E);\n    if(Reason.IsEmpty())Reason=WFTransport::SupplyReason(E,Id);')
change('Private/WayfarerSession.cpp','Message=TEXT("委托已接取，可一键装货。");','if(!WFRelayProject::Reserve(M(D,"economy"),M(D,"contract_terms")))return Failure(TEXT("中继补给需求已变化。"));Message=TEXT("委托已接取，可一键装货。");')
old='bool FWayfarerGameplay::StartProcessing(const Map& Quote)'
change('Private/WayfarerGameplay.cpp',old,'bool FWayfarerGameplay::RestoreRelay(const Map& Quote){if(!RemoteServices()||Cargo.Busy())return false;auto Before=Clone(Session.Data());auto Result=Session.RestoreRelay(Quote);Message=Result.Message;if(Result.Ok)Cargo.Enqueue(Before,Session.Data());return Result.Ok;}\n'+old)

change('Private/WayfarerEconomy.cpp','if(Port==TEXT("outer_hub")&&G>=0','if((Port==TEXT("outer_hub")||Port==TEXT("silent_relay"))&&G>=0')
change('Private/WayfarerEconomy.cpp','Map TradeInventory(const Map& E,const FString& Port){return','Map TradeInventory(const Map& E,const FString& Port){if(Port==TEXT("silent_relay"))return M(M(E,"relay_project"),"stock");return')
change('Private/WayfarerEconomy.cpp','int32 TradeRules(const FString& Port){return','int32 TradeRules(const FString& Port){if(Port==TEXT("silent_relay"))return 6;return')
change('Private/WayfarerEconomy.cpp','    if(!Goods(E).Contains(Good))return false;','    if(!Goods(E).Contains(Good))return false;\n    if(Port==TEXT("silent_relay"))return Buying&&Good==TEXT("parts")&&WFRelayProject::Online(E);')
change('Private/WayfarerEconomy.cpp','int32 Stock(const Map& E,const FString& Port,const FString& Good)\n{','int32 Stock(const Map& E,const FString& Port,const FString& Good)\n{\n    if(Port==TEXT("silent_relay"))return Good==TEXT("parts")?I(M(M(E,"relay_project"),"stock"),"parts"):0;')
change('Private/WayfarerEconomy.cpp','    WFMining::Advance(E);','    WFRelayProject::Advance(E);WFMining::Advance(E);')
change('Private/WayfarerEconomy.cpp','if(!WFAgriculture::Settle(M(D,"economy"),M(D,"contract_terms"))','if(!WFRelayProject::Settle(M(D,"economy"),M(D,"contract_terms"))||!WFAgriculture::Settle(M(D,"economy"),M(D,"contract_terms"))')
change('Private/WayfarerEconomy.cpp','int64 Balance=I(E,"opening");','int64 Balance=I(E,"opening");bool RelayRecovered=false;')
change('Private/WayfarerEconomy.cpp','if(I(Entry,"delta")!=Expected||!WFAgriculture::Settle(Replay,M(Entry,"terms"))','if(I(Entry,"delta")!=Expected||!WFRelayProject::Settle(Replay,M(Entry,"terms"))||!WFAgriculture::Settle(Replay,M(Entry,"terms"))')
change('Private/WayfarerEconomy.cpp','            if(Order==TEXT("meadow_return"))','            if(Order==TEXT("relay_recovery"))RelayRecovered=true;\n            if(Order==TEXT("meadow_return"))')
change('Private/WayfarerEconomy.cpp','        else if(Kind==TEXT("upgrade"))','        else if(Kind==TEXT("relay_install")){if(I(D,"state_schema")<16||!WFRelayProject::ApplyInstall(Replay,Entry,RelayRecovered))return false;}\n        else if(Kind==TEXT("relay_accept")){if(I(D,"state_schema")<16||Contains(Paid,S(M(Entry,"terms"),"instance"))||!WFRelayProject::Reserve(Replay,M(Entry,"terms"))||!Equal(Item,A(Replay,"ledger").Last()))return false;}\n        else if(Kind==TEXT("upgrade"))')
change('Private/WayfarerEconomy.cpp','            bool Buying=Kind==TEXT("buy");','            if(Port==TEXT("silent_relay")&&(I(D,"state_schema")<16||S(M(Replay,"market"),"last_port")!=Port))return false;\n            bool Buying=Kind==TEXT("buy");')
change('Private/WayfarerEconomy.cpp','    return WFProcessing::Valid(D,Replay)','    return WFRelayProject::Valid(D,Replay)&&WFProcessing::Valid(D,Replay)')

change('Private/WayfarerBusiness.cpp','CrewCost=0,Investment=0;','CrewCost=0,Investment=0,RegionCost=0;')
change('Private/WayfarerBusiness.cpp','        else if(Kind==TEXT("upgrade"))Investment-=Delta;','        else if(Kind==TEXT("upgrade"))Investment-=Delta;\n        else if(Kind==TEXT("relay_install"))RegionCost+=N(R,"cost");')
change('Private/WayfarerBusiness.cpp','{"realized",Freight+Sales-Cost-Maintenance-CrewCost}','{"regionCost",RegionCost},{"realized",Freight+Sales-Cost-Maintenance-CrewCost-RegionCost}')
change('Private/WayfarerBusiness.cpp','        const bool Parts=S(Row,"good")==TEXT("parts");','        const bool Parts=S(Row,"good")==TEXT("parts");\n        if(Kind==TEXT("relay_install")){if(Remaining>0)return {};HeldParts-=I(Row,"qty");}')
change('Private/WayfarerUILayout.cpp','    if(Kind==TEXT("processing_collect"))','    if(Kind==TEXT("relay_install"))return TEXT("中继阵列 · 投入工程配件 4 U");\n    if(Kind==TEXT("relay_accept"))return S(M(E,"terms"),"instance")+TEXT(" · 接单");\n    if(Kind==TEXT("processing_collect"))')
change('Private/WayfarerClientHUD.cpp','Entry.Kind==TEXT("processing_collect")&&Entry.Cost.IsSet()','In(Entry.Kind,{"processing_collect","relay_install"})&&Entry.Cost.IsSet()')
change('Private/WayfarerViewTrade.cpp','        else if(Kind==TEXT("processing_collect"))','        else if(Kind==TEXT("relay_install"))Line=FString::Printf(TEXT("中继阵列 · 配件 4 U · 成本 %d CR"),I(Row,"cost"));\n        else if(Kind==TEXT("relay_accept"))Line=S(M(Row,"terms"),"instance")+TEXT(" · 接单");\n        else if(Kind==TEXT("processing_collect"))')

change('Private/WayfarerWorkbench298.inl','    FString Refusal,SupplyError,PumpSupplyError;','    FString Refusal,SupplyError,PumpSupplyError,RelayError;')
change('Private/WayfarerWorkbench298.inl','    void Factory348(','''    void Relay435(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Detail){
        auto& G=*Runtime->Game;const auto D=G.Session.Data(),State=WFRelayProject::Status(D);
        const FString Phase=S(State,"phase");Line(Mid,TEXT("寂静中继站"),30);
        Line(Mid,Phase==TEXT("recovery")?TEXT("待回收设备"):Phase==TEXT("materials")?TEXT("待安装"):Phase==TEXT("installing")?TEXT("安装中"):TEXT("阵列已恢复"),22);
        if(Phase==TEXT("recovery")){Line(Detail,TEXT("中继设备回收"),24);Line(Detail,TEXT("将存储组件送回北辰，解锁阵列恢复。"),18);return;}
        if(Phase==TEXT("installing")){Line(Detail,TEXT("设备安装中"),24);Line(Detail,TEXT("完成下一段航程后可查看结果。"),18);return;}
        if(Phase==TEXT("online")){
            Row298(Detail,TEXT("备件库存"),FString::Printf(TEXT("%d / 24 U"),I(State,"stock")));
            Line(Detail,TEXT("北辰已开放中继备件补给委托。"),18);
            BenchAction(TEXT("relay:services"),G.Session.Dock()==TEXT("silent_relay")?TEXT("查看补给"):TEXT("查看委托"),[this](){DockPage(Runtime->Game->Session.Dock()==TEXT("silent_relay")?TEXT("supply"):TEXT("orders"));},true,true);return;
        }
        Row298(Detail,TEXT("工程配件"),FString::Printf(TEXT("%d / 4 U"),I(State,"held")));
        const auto Q=G.Session.RelayQuote();const bool Ready=B(Q,"ok");
        if(Ready)Row298(Detail,TEXT("投入成本"),CR298(I(M(Q,"event"),"cost")));
        if(!RelayError.IsEmpty())Line(Detail,RelayError,18);
        else if(!Ready)Line(Detail,S(Q,"message"),18);
        BenchAction(TEXT("relay:install"),RelayError.IsEmpty()?TEXT("交付配件并安装"):TEXT("重试交付"),[this,Q](){
            auto& Game=*Runtime->Game;const bool Ok=Game.RestoreRelay(Q);
            RelayError=Ok?FString():Game.Message;Rebuild();
        },Ready&&G.RemoteServices()&&!G.Cargo.Busy()&&!G.Session.ReadOnly,true);
    }
    void Factory348(''')
change('Private/WayfarerWorkbench298.inl','{TEXT("factory"),TEXT("委托加工")}}','{TEXT("factory"),TEXT("委托加工")},{TEXT("relay_project"),TEXT("中继恢复")}}')
change('Private/WayfarerWorkbench298.inl','                    if(Id==TEXT("factory")','                    if(Id==TEXT("relay_project")&&!In(G.Flight.State.Dock,{"outer_hub","silent_relay"}))continue;\n                    if(Id==TEXT("factory")')
change('Private/WayfarerWorkbench298.inl','                else Factory348(Mid,Right);','                else if(DockSection==TEXT("relay_project"))Relay435(Mid,Right);\n                else Factory348(Mid,Right);')
change('Private/WayfarerWorkbench298.inl','        if(I(Window,"investment")>0)','        if(I(Window,"regionCost")>0)Row298(Mid,TEXT("地区建设"),CR298(-I(Window,"regionCost")));\n        if(I(Window,"investment")>0)')

new=[SRC/'Public/WayfarerRelayProject.h',SRC/'Private/WayfarerRelayProject.cpp',SRC/'Private/WayfarerSessionRelay.cpp']
paths=[str(p.relative_to(LAB)).replace('\\','/') for p in [*edits,*new,Path(__file__).resolve()]]
plan=create(paths,task='MAIN435',publish=False,test_only=False,impacts=['transaction'],surfaces=2,scope_review='恢复中继阵列、可重放账本及可选schema16；现有货运/加工/补给复用。旧档只在实际投入时升级，升级前原件由现有SaveStore保存。完整核心原生回归及持久航次/拒写/重进；普通客户端与作者恢复态实拍另走发布计划。')
out=LAB/'Automation/Evidence/Relay435';out.mkdir(parents=True,exist_ok=True)
(out/'development-plan.json').write_bytes(json.dumps(plan,ensure_ascii=False,indent=2).encode('utf8'))
for p,(before,text) in edits.items():
    assert p.read_bytes()==before,p
    encoded=text.encode('utf8');p.write_bytes(crlf(encoded) if b'\r\n' in before else encoded)
block='''**MAIN435 工程实施中**：回收结算解锁准备；自备4U配件在寂静提交，复用卸货，完成下一次异港到站后阵列上线。只开一个备件补给点，初始库存0；北辰新增8U补给委托，交付入库，上限24U，购买配件/抢修包扣同一库存，未开放完整市场/船坞。加工复用启明4矿料+80CR→4配件，也允许购买现成件。材料成本计地区建设，不重复扣现金。新项目按操作选择schema16/envelope25，旧档读取不升级；SaveStore升级前原字节副本与拒写回滚保留。代码/原生/画面/发布分别记录；当前桌面仍434。单写者Codex，作者MAIN435范围不变。'''
for p in [LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md']:
    before=p.read_bytes();anchor=crlf('## MAIN434 · 北辰服务区通行与服务接入')
    assert before.count(anchor)==1 and 'MAIN435 工程实施中'.encode('utf8') not in before
    at=before.index(anchor);atomic_write(p,before[:at]+crlf(block+'\n\n')+before[at:],expected=before)
print('MAIN435 implementation applied; development plan and shared checkpoint written.')
