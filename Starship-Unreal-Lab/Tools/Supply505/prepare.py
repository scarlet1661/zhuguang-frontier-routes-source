"""Three-batch supply agreement, using existing signed contracts and settlement."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Supply505'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before

changes={}
def edit(name,old,new):
    p=S/name;t=changes.get(p,p.read_text('utf-8-sig'))
    assert t.count(old)==1,(name,old[:90],t.count(old))
    changes[p]=t.replace(old,new,1)

assert not (E/'source-integration.json').exists(),'Review existing integration before rerunning'
edit('Public/WayfarerCatalog.h','    int32 Units() const',
     '    int32 SupplyBatch=0, CompletionBonus=0; // Immutable three-batch agreement terms; zero for ordinary jobs.\n    int32 Units() const')
edit('Private/WayfarerCatalog.cpp','TEXT("outer_hub")}\n    };',
'''TEXT("outer_hub")},
        {TEXT("belt_supply_1"),TEXT("矿带长期供货"),{TEXT("采掘组件"),TEXT("设备耗材")},1300,false,TEXT("belt_mine"),1,70,50,false,TEXT("outer_hub"),1,0},
        {TEXT("belt_supply_2"),TEXT("矿带长期供货"),{TEXT("采掘组件"),TEXT("设备耗材")},1300,false,TEXT("belt_mine"),1,70,50,false,TEXT("outer_hub"),2,0},
        {TEXT("belt_supply_3"),TEXT("矿带长期供货"),{TEXT("采掘组件"),TEXT("设备耗材")},1300,false,TEXT("belt_mine"),1,70,50,false,TEXT("outer_hub"),3,450}
    };''')
edit('Private/WayfarerCatalog.cpp','    return Make({{"contract",C.Id}', '    auto Result=Make({{"contract",C.Id}')
edit('Private/WayfarerCatalog.cpp','{"destination",Destination}});\n}\nbool ValidSnapshot',
'''{"destination",Destination}});
    if(C.SupplyBatch>0)Set(Result,"supply",Make({{"id","belt_equipment_v1"},{"batch",C.SupplyBatch},{"total",3},{"completion_bonus",C.CompletionBonus}}));
    return Result;
}
bool ValidSnapshot''')
edit('Private/WayfarerContractProgression.cpp','#include "WayfarerContractProgression.h"','#include "WayfarerContractProgression.h"\n#include "WayfarerCatalog.h"')
edit('Public/WayfarerContractProgression.h','WAYFARERRUNTIME_API FString AdmissionReason',
'''// Progress comes only from committed contract rows, never a separate save counter.
WAYFARERRUNTIME_API int32 SupplyCompleted(const WFData::Map& Economy);
WAYFARERRUNTIME_API WFData::Map SupplyOffer(const WFData::Map& Economy,const FString& Contract);
WAYFARERRUNTIME_API FString AdmissionReason''')
edit('Private/WayfarerContractProgression.cpp','FString AdmissionReason(const Map& Economy,const FString& Contract)',
'''int32 SupplyCompleted(const Map& Economy)
{
    int32 Done=0;
    for(const auto& Value:A(Economy,"ledger")){
        const auto Row=Value->AsObject();
        if(S(Row,"kind")!=TEXT("contract"))continue;
        const auto* C=WFCatalog::FindRevision(S(Row,"order"),I(M(Row,"terms"),"revision"));
        if(C&&C->SupplyBatch==Done+1)++Done;
    }
    return Done;
}
Map SupplyOffer(const Map& Economy,const FString& Contract)
{
    const auto* C=WFCatalog::FindContract(Contract);
    if(!C||C->SupplyBatch==0)return Make();
    const int Done=SupplyCompleted(Economy);
    return Make({{"id","belt_equipment_v1"},{"batch",C->SupplyBatch},{"total",3},{"completed",Done},
        {"completionReward",450},{"rewardPaid",Done==3},{"visible",C->SupplyBatch==FMath::Min(3,Done+1)}});
}
FString AdmissionReason(const Map& Economy,const FString& Contract)''')
edit('Private/WayfarerContractProgression.cpp','    if(Contract!=TEXT("industrial_bulk"))return FString();',
'''    if(const auto* C=WFCatalog::FindContract(Contract);C&&C->SupplyBatch>0){
        const int Done=SupplyCompleted(Economy);
        if(Done==3)return TEXT("三批供货已完成。");
        if(C->SupplyBatch!=Done+1)return TEXT("请先交付前一批货物。");
        return FString();
    }
    if(Contract!=TEXT("industrial_bulk"))return FString();''')
edit('Private/WayfarerSession.cpp','return Make({{"security",Risk?Risk:Make()}',
     'return Make({{"supply",WFContractProgression::SupplyOffer(E,Id)},{"security",Risk?Risk:Make()}')
edit('Private/WayfarerEconomy.cpp','#include "WayfarerCatalog.h"','#include "WayfarerCatalog.h"\n#include "WayfarerContractProgression.h"')
edit('Private/WayfarerEconomy.cpp','    return Make({{"gross",C.Gross},{"service",C.Service},{"parts",Parts},{"fuel",0},{"loss",Loss},{"quality",Quality},{"net",C.Gross-C.Service-Parts-Loss}});',
'''    auto Bill=Make({{"gross",C.Gross},{"service",C.Service},{"parts",Parts},{"fuel",0},{"loss",Loss},{"quality",Quality},{"net",C.Gross-C.Service-Parts-Loss+C.CompletionBonus}});
    if(C.CompletionBonus>0)Set(Bill,"completion_bonus",C.CompletionBonus);
    return Bill;''')
edit('Private/WayfarerEconomy.cpp','bool Settle(const Map& D,const FString& Id)\n{',
'''bool Settle(const Map& D,const FString& Id)
{
    const auto* Contract=WFCatalog::StateContract(D);
    if(Contract&&Contract->SupplyBatch>0&&Contract->SupplyBatch!=WFContractProgression::SupplyCompleted(M(D,"economy"))+1)return false;''')
edit('Private/WayfarerEconomy.cpp','int64 Balance=I(E,"opening");bool RelayRecovered=false;',
     'int64 Balance=I(E,"opening");bool RelayRecovered=false;int32 SupplyPaid=0;')
edit('Private/WayfarerEconomy.cpp','            int32 Gross=C->Gross,Expected=Gross-C->Service-120;',
'''            if(C->SupplyBatch>0){
                if(C->SupplyBatch!=SupplyPaid+1||!Has(Entry,"terms")||!Has(Entry,"rules"))return false;
                ++SupplyPaid;
            }
            int32 Gross=C->Gross,Expected=Gross-C->Service-120;''')
edit('Private/WayfarerEconomy.cpp','Expected=Gross+WFSecurity::Premium(M(Entry,"terms"))-C->Service-I(Entry,"parts")-Loss;',
     'Expected=Gross+WFSecurity::Premium(M(Entry,"terms"))-C->Service-I(Entry,"parts")-Loss+C->CompletionBonus;')
edit('Private/WayfarerEconomy.cpp','    return WFFleet::Valid(D,Replay)',
'''    if(const auto* C=WFCatalog::StateContract(D);C&&C->SupplyBatch>0&&S(D,"stage")!=TEXT("available")){
        if(C->SupplyBatch!=(S(D,"stage")==TEXT("settled")?SupplyPaid:SupplyPaid+1))return false;
    }
    return WFFleet::Valid(D,Replay)''')
edit('Private/WayfarerBusiness.cpp','    return Make({{"known",true},{"id",S(Row,"id")}',
     '    auto Result=Make({{"known",true},{"id",S(Row,"id")}')
edit('Private/WayfarerBusiness.cpp','{"terms",Clone(Terms)}});\n}',
'''{"terms",Clone(Terms)}});
    if(C->CompletionBonus>0)Set(Result,"completion_bonus",C->CompletionBonus);
    return Result;
}''')
edit('Private/WayfarerWorkbench298.inl','                auto Offer=G.Session.OrderOffer(Contract.Id);',
'''                auto Offer=G.Session.OrderOffer(Contract.Id);
                if(!M(Offer,"supply")->Values.IsEmpty()&&!B(M(Offer,"supply"),"visible"))continue;''')
edit('Private/WayfarerWorkbench298.inl','        Row298(Detail,TEXT("货量"),FString::Printf(TEXT("%d U"),I(Q,"units")));',
'''        const auto Supply=M(Q,"supply");
        if(!Supply->Values.IsEmpty())Row298(Detail,TEXT("供货批次"),B(Supply,"rewardPaid")?TEXT("已完成 3 / 3"):FString::Printf(TEXT("第 %d / 3 批"),I(Supply,"batch")));
        Row298(Detail,TEXT("货量"),FString::Printf(TEXT("%d U"),I(Q,"units")));''')
edit('Private/WayfarerWorkbench298.inl','        Row298(Detail,B(Q,"settled")?TEXT("已结算净收入"):TEXT("净收入上限"),CR298(I(Bill,"net")),WFBenchColor::Text,true);',
'''        if(!Supply->Values.IsEmpty())Row298(Detail,I(Supply,"batch")==3?TEXT("履约奖励"):TEXT("完成三批奖励"),CR298(I(Supply,"completionReward")));
        Row298(Detail,B(Q,"settled")?TEXT("已结算净收入"):TEXT("本批净收入上限"),CR298(I(Bill,"net")),WFBenchColor::Text,true);''')
# Ordinary jobs keep their existing label.
edit('Private/WayfarerWorkbench298.inl','B(Q,"settled")?TEXT("已结算净收入"):TEXT("本批净收入上限")',
     'B(Q,"settled")?TEXT("已结算净收入"):Supply->Values.IsEmpty()?TEXT("净收入上限"):TEXT("本批净收入上限")')
edit('Private/WayfarerWorkbench298.inl','            Lines.Add(FString::Printf(TEXT("报酬　%d CR"),I(Bill,"gross")));',
'''            Lines.Add(FString::Printf(TEXT("报酬　%d CR"),I(Bill,"gross")));
            if(I(Bill,"completion_bonus")>0)Lines.Add(FString::Printf(TEXT("履约奖励　%d CR"),I(Bill,"completion_bonus")));''')

rows=[]
for p,t in changes.items():
    before=p.read_bytes();back=E/'before'/p.relative_to(L)
    assert not back.exists();back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(before)
    p.write_bytes(t.encode('utf8'))
    rows.append(dict(path=p.relative_to(L).as_posix(),before=sha(back),after=sha(p),rollback=str(back)))
write(E/'source-integration.json',dict(task='MAIN505',files=rows,installed=False,scope='One three-batch supply agreement; no independent progress counter or new save schema. Immutable new contract IDs fence old readers.'))
block='''## MAIN505 · 三批长期供货工程接入（Codex，2026-11-13）

上轮MAIN504已完成设备材质与桌面/编辑器发布。本轮接三批长期供货：北辰→砾环，每批8U，基础报酬1300、服务70，沿现行III风险津贴455；前两批净上限1685，第三批另加履约奖励450、净上限2135。无时间限制，批间可做其它生意，三批完成后本协议关闭。新合同ID冻结条款，进度只读成功交付流水，不新存档计数，不把旧矿带补给追认成协议；接受/交付拒写均不推进。当前工程源修改待独立原生和普通客户端验证，桌面/编辑器仍MAIN504。

Claude仍按MAIN504完整阶段制作，任务未换；接口待本轮原生通过后给，不重复派新包。工程占用Catalog/ContractProgression/Session/Economy/Business/Workbench相关文件。个人档完全不访问，Unity/冻结包不变。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN504 · 设备材质已发布',block,identity='## MAIN505 · 三批长期供货工程接入')
print('MAIN505 candidate source integrated; ordinary release remains MAIN504.')
