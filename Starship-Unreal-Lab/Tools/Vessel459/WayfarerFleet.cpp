#include "WayfarerFleet.h"
#include "WayfarerVessel.h"
#include "WayfarerShipbuilding.h"
#include "WayfarerEconomy.h"
#include "WayfarerColdChain.h"
#include "WayfarerDriveDamage.h"
#include "WayfarerManufacturing.h"
#include "WayfarerCatalog.h"
#include "WayfarerEngineer.h"
namespace WFFleet
{
namespace
{
const FString Legacy=TEXT("legacy-kestrel-0001");
const char* Supplies[]={"repair_kits","kit_issued","pump_cores","pump_issued"};
Map Child(const Map& D,const FString& K){const auto P=D->TryGetField(K);return P&&P->Type==EJson::Object?P->AsObject():Make();}
Map Condition(const Map& D){return Has(D,"ship_drive")?Make({{"ship_drive",Clone(M(D,"ship_drive"))}}):Make();}
bool ParkableCondition(const Map& C)
{
    if(C->Values.Num()>(Has(C,"ship_drive")?1:0))return false;
    auto Probe=Make({{"state_schema",Schema}});
    if(Has(C,"ship_drive")){
        if(!Type(C,"ship_drive",EJson::Object))return false;
        Set(Probe,"ship_drive",M(C,"ship_drive"));
    }
    return WFDriveDamage::ValidHull(Probe)&&!WFDriveDamage::HasFieldJob(Probe)&&!WFDriveDamage::CrewAssigned(Probe);
}
Map SuppliesOf(const Map& E){auto R=Make();for(auto K:Supplies)if(Has(E,K))Set(R,K,Get(E,K));return R;}
Map Event(const Map& E,const FString& Target,const FString& Port,const Map& Leaving)
{
    const auto Fleet=Book(E),Ships=M(Fleet,"ships"),Next=Child(Ships,Target);
    if(I(Fleet,"rules")!=1||Target==Active(E)||Next->Values.IsEmpty()||
       !WFCatalog::FindPlace(Port)||S(Next,"port")!=Port||WFEconomy::Units(E)!=0||
       WFManufacturing::Occupied(E)||!ParkableCondition(Leaving)||
       B(E,"kit_issued")||B(E,"pump_issued")||!WFVessel::Find(S(Next,"model"),I(Next,"definition"),false))return nullptr;
    return Make({{"kind","vessel_switch"},{"rules",1},{"from",Active(E)},{"to",Target},
        {"port",Port},{"condition",Clone(Leaving)},{"delta",0}});
}
}
Map Book(const Map& E)
{
    if(Has(E,"fleet"))return M(E,"fleet");
    auto Ships=Make();Ships->SetObjectField(Legacy,Make({{"model","kestrel_k01"},{"definition",1},{"port",""}}));
    for(auto V:A(WFShipbuilding::Book(E),"ships")){
        auto S0=V->AsObject();Ships->SetObjectField(S(S0,"instance"),Make({{"model",Get(S0,"model")},
            {"definition",Get(S0,"definition_version")},{"port",Get(S0,"port")},
            {"supplies",Make({{"repair_kits",0},{"kit_issued",false},{"pump_cores",0},{"pump_issued",false}})},
            {"condition",Make({{"ship_drive",WFDriveDamage::Healthy()}})}}));
    }
    return Make({{"rules",1},{"active",Legacy},{"ships",Ships}});
}
FString Active(const Map& E){return Has(E,"fleet")?S(M(E,"fleet"),"active"):Legacy;}
FString Model(const Map& E){return Has(E,"fleet")?S(Child(M(M(E,"fleet"),"ships"),Active(E)),"model"):TEXT("kestrel_k01");}
List EquipmentRows(const Map& E)
{
    // Old untagged rows belong to the original ship. A switch only changes
    // the owner of subsequent equipment rows; it never rewrites history.
    List Result;FString Owner=Legacy;const FString Selected=Active(E);
    for(auto V:A(E,"ledger"))if(V->Type==EJson::Object){auto R=V->AsObject();
        if(S(R,"kind")==TEXT("vessel_switch"))Owner=S(R,"to");
        else if(Owner==Selected&&In(S(R,"kind"),{"upgrade","ship_fit","module_fit"}))Result.Add(V);
    }
    return Result;
}
Map Quote(const Map& D,const FString& Target)
{
    const auto E=M(D,"economy"),Hull=M(D,"ship_drive");const FString Port=S(M(D,"flight"),"dock");
    if(Port.IsEmpty()||Has(M(D,"flight"),"stellar_transfer"))return Reject("请停靠后换船。");
    if(!In(S(D,"stage"),{"available","settled"}))return Reject("请先完成当前委托。");
    if(WFEconomy::Units(E)!=0)return Reject("请先清空货舱。");
    if(WFManufacturing::Occupied(E))return Reject("请先完成组件制造。");
    if(WFCold::Broken(D)||WFDriveDamage::HasFieldJob(D)||WFDriveDamage::CrewAssigned(D)||
       !WFEngineer::Target(D).IsEmpty())return Reject("请先结束维修作业。");
    if(B(E,"kit_issued")||B(E,"pump_issued")||B(D,"spare"))return Reject("请先归还已领备件。");
    if(Target==Active(E))return Reject("当前驾驶这艘船。");
    const auto Next=Child(M(Book(E),"ships"),Target);
    if(Next->Values.IsEmpty())return Reject("尚未拥有这艘船。");
    if(S(Next,"port")!=Port)return Reject("这艘船停在其他港口。");
    const auto Row=Event(E,Target,Port,Condition(D));if(!Row)return Reject("当前无法换船。");
    return Make({{"ok",true},{"target",Target},{"event",Row},{"revision",A(E,"ledger").Num()},
        {"supplies",SuppliesOf(E)},{"parked",Clone(Next)}});
}
bool Replay(const Map& E,const Map& Entry)
{
    if(!Type(Entry,"condition",EJson::Object))return false;
    const auto Expected=Event(E,S(Entry,"to"),S(Entry,"port"),M(Entry,"condition"));
    if(!Expected||!Equal(V(Expected).Data,V(Entry).Data))return false;
    auto Fleet=Clone(Book(E)),Ships=M(Fleet,"ships"),Old=Child(Ships,Active(E)),Next=Child(Ships,S(Entry,"to"));
    Set(Old,"port",Get(Entry,"port"));Set(Old,"supplies",SuppliesOf(E));Set(Old,"condition",Clone(M(Entry,"condition")));
    const auto Supply=M(Next,"supplies");
    for(auto K:Supplies){if(Has(Supply,K))Set(E,K,Get(Supply,K));else E->RemoveField(Key(K));}
    Next->RemoveField(TEXT("supplies"));Next->RemoveField(TEXT("condition"));Set(Next,"port","");
    Set(Fleet,"active",Get(Entry,"to"));Set(E,"fleet",Fleet);Add(E,"ledger",Clone(Entry));return true;
}
bool Apply(const Map& D,const Map& Entry)
{
    const auto E=M(D,"economy"),Next=Child(M(Book(E),"ships"),S(Entry,"to"));const auto C=Clone(M(Next,"condition"));
    if(!Equal(V(Condition(D)).Data,Get(Entry,"condition"))||!Replay(E,Entry))return false;
    if(Has(C,"ship_drive"))Set(D,"ship_drive",Get(C,"ship_drive"));else D->RemoveField(TEXT("ship_drive"));
    Set(D,"state_schema",FMath::Max(Schema,I(D,"state_schema")));return true;
}
bool Valid(const Map& D,const Map& ReplayE)
{
    const auto E=M(D,"economy");
    if(Has(E,"fleet")!=Has(ReplayE,"fleet"))return false;
    return !Has(E,"fleet")||(I(D,"state_schema")>=Schema&&Equal(Get(E,"fleet"),Get(ReplayE,"fleet")));
}
bool Unsupported(const Map& D)
{
    const auto F=M(M(D,"economy"),"fleet");
    if(Number(Get(F,"rules"))&&N(F,"rules")>1)return true;
    const auto Ships=M(F,"ships");
    for(const auto& Pair:Ships->Values)if(Pair.Value->Type==EJson::Object){auto R=Pair.Value->AsObject();
        if(Type(R,"model",EJson::String)&&Integer(Get(R,"definition"))&&!WFVessel::Find(S(R,"model"),I(R,"definition"),false))return true;
    }
    for(auto V:A(M(D,"economy"),"ledger"))if(V->Type==EJson::Object){auto R=V->AsObject();
        if(S(R,"kind")==TEXT("vessel_switch")&&Number(Get(R,"rules"))&&N(R,"rules")>1)return true;}
    return false;
}
bool HasDriveRule(const Map& D,const char* Rule)
{
    if(Has(M(D,"ship_drive"),Rule))return true;
    const auto Ships=M(M(M(D,"economy"),"fleet"),"ships");
    for(const auto& P:Ships->Values)if(P.Value->Type==EJson::Object&&Has(M(M(P.Value->AsObject(),"condition"),"ship_drive"),Rule))return true;
    return false;
}
}
