#include "WayfarerShipbuilding.h"
#include "WayfarerEconomy.h"
#include "WayfarerVessel.h"
using namespace WFData;
namespace WFShipbuilding
{
namespace
{
const char* Recipe="snowowl_c03_trial_v1";
bool Occupied(const Map& P){return !M(P,"job")->Values.IsEmpty();}
bool ReadyModel(){const auto* Def=WFVessel::Find(TEXT("snowowl_c03"),1,false);return Def&&Def->Valid();}
}
Map Book(const Map& E){return Has(E,"shipbuilding")?M(E,"shipbuilding"):Make({{"rules",1},{"next_id",1},{"job",Make()},{"ships",Array()}});}
Map Entry(const Map& E,const FString& Action,int32 Qty,int32 JobId)
{
    const auto P=Book(E),J=M(P,"job"),Held=M(M(E,"hold"),"parts");
    const int Cycle=I(M(E,"market"),"cycle");const bool Active=Occupied(P);
    if(!ReadyModel()||I(P,"rules")!=1||!Has(E,"industry")||!Has(E,"market")||S(M(E,"market"),"last_port")!=TEXT("haven")||
       I(P,"next_id")<1||(!Active&&I(P,"next_id")==MAX_int32)||A(P,"ships").Num()!=0)return nullptr;
    if(Active?(I(J,"id")!=JobId||S(J,"recipe")!=Key(Recipe)):(Action!=TEXT("supply")||JobId!=0))return nullptr;
    const int Id=Active?JobId:I(P,"next_id");
    auto R=Make({{"kind",FString(TEXT("shipyard_"))+Action},{"rules",1},{"id",Id},{"recipe",Recipe},{"port","haven"},{"cycle",Cycle},{"delta",0}});
    if(Action==TEXT("supply")){
        if((Active&&S(J,"phase")!=TEXT("supply"))||Qty<=0||Qty>Input-I(J,"units")||Qty>I(Held,"units"))return nullptr;
        const int Cost=int32(int64(I(Held,"cost"))*Qty/I(Held,"units"));
        if(Cost<0||I(J,"input_cost")>MAX_int32-Fee-Cost)return nullptr;
        Set(R,"qty",Qty);Set(R,"cost",Cost);
    }else if(Action==TEXT("return")){
        if(!Active||S(J,"phase")!=TEXT("supply")||Qty<=0||Qty>I(J,"units")||Qty>WFEconomy::Capacity(E)-WFEconomy::Units(E))return nullptr;
        const int Cost=int32(int64(I(J,"input_cost"))*Qty/I(J,"units"));
        if(Cost<0||I(Held,"cost")>MAX_int32-Cost)return nullptr;
        Set(R,"qty",Qty);Set(R,"cost",Cost);
    }else if(Action==TEXT("start")){
        if(Qty!=0||!Active||S(J,"phase")!=TEXT("supply")||I(J,"units")!=Input||Cycle>MAX_int32-Cycles)return nullptr;
        Set(R,"ready_cycle",Cycle+Cycles);Set(R,"fee",Fee);Set(R,"delta",-Fee);
    }else if(Action==TEXT("collect")){
        if(Qty!=0||!Active||S(J,"phase")!=TEXT("building")||Cycle<I(J,"ready_cycle"))return nullptr;
        Set(R,"ship",FString::Printf(TEXT("commissioned-%d"),Id));Set(R,"model","snowowl_c03");Set(R,"definition_version",1);
        Set(R,"cost",I(J,"input_cost")+I(J,"fee"));
    }else return nullptr;
    return R;
}
bool Replay(const Map& E,const Map& Row)
{
    const FString Kind=S(Row,"kind");if(!In(Kind,{"shipyard_supply","shipyard_return","shipyard_start","shipyard_collect"}))return false;
    const FString Action=Kind.RightChop(9);const auto Prior=Book(E);
    const int Job=Occupied(Prior)?I(Row,"id"):0;
    const auto Expected=Entry(E,Action,I(Row,"qty"),Job);
    if(!Expected||!Equal(V(Expected).Data,V(Row).Data))return false;
    auto P=Clone(Prior),J=Clone(M(P,"job")),Held=M(M(E,"hold"),"parts");
    if(Action==TEXT("supply")){
        if(!Occupied(P)){
            J=Make({{"id",I(Row,"id")},{"recipe",Recipe},{"port","haven"},{"phase","supply"},{"units",0},{"input_cost",0},{"fee",0}});
            Set(P,"next_id",I(P,"next_id")+1);
        }
        Set(Held,"units",I(Held,"units")-I(Row,"qty"));Set(Held,"cost",I(Held,"cost")-I(Row,"cost"));
        Set(J,"units",I(J,"units")+I(Row,"qty"));Set(J,"input_cost",I(J,"input_cost")+I(Row,"cost"));
    }else if(Action==TEXT("return")){
        Set(Held,"units",I(Held,"units")+I(Row,"qty"));Set(Held,"cost",I(Held,"cost")+I(Row,"cost"));
        Set(J,"units",I(J,"units")-I(Row,"qty"));Set(J,"input_cost",I(J,"input_cost")-I(Row,"cost"));
        if(I(J,"units")==0)J=Make();
    }else if(Action==TEXT("start")){
        Set(J,"phase","building");Set(J,"fee",Fee);Set(J,"start_cycle",I(Row,"cycle"));Set(J,"ready_cycle",I(Row,"ready_cycle"));
    }else{
        Add(P,"ships",Make({{"instance",S(Row,"ship")},{"model","snowowl_c03"},{"definition_version",1},{"port","haven"},
            {"source_job",I(Row,"id")},{"construction_cost",I(Row,"cost")}}));
        J=Make();
    }
    Set(P,"job",J);Set(E,"shipbuilding",P);Add(E,"ledger",Clone(Row));return true;
}
Map Quote(const Map& D,const FString& Action,int32 Qty,int32 JobId)
{
    const auto E=M(D,"economy"),P=Book(E),J=M(P,"job");
    if(S(M(D,"flight"),"dock")!=TEXT("haven"))return Reject("请到启明港船坞办理。");
    if(!In(S(D,"stage"),{"available","settled"}))return Reject("请先完成当前委托。");
    if(!Has(E,"industry"))return Reject("完成矿场补给后开放建造。");
    if(A(P,"ships").Num())return Reject("本船型已建造。");
    if(Action==TEXT("supply")&&Qty>I(M(M(E,"hold"),"parts"),"units"))return Reject("自营工程配件不足。");
    if(Action==TEXT("return")&&Qty>WFEconomy::Capacity(E)-WFEconomy::Units(E)-WFEconomy::Reserved(D))return Reject("货舱空间不足。");
    if(Action==TEXT("start")&&I(J,"units")!=Input)return Reject("建造材料未齐。");
    if(Action==TEXT("start")&&I(D,"credits")<Fee)return Reject("建造费不足。");
    if(Action==TEXT("collect")&&S(J,"phase")==TEXT("building")&&I(M(E,"market"),"cycle")<I(J,"ready_cycle"))return Reject("飞船建造中。");
    const auto R=Entry(E,Action,Qty,JobId);if(!R)return Reject("工单已变化，请重新查看。");
    return Make({{"ok",true},{"action",Action},{"qty",Qty},{"job",JobId},{"event",R},{"revision",A(E,"ledger").Num()},{"afterCredits",I(D,"credits")+I(R,"delta")}});
}
Map Status(const Map& D)
{
    const auto P=Book(M(D,"economy")),J=M(P,"job");
    auto R=Make({{"active",Occupied(P)},{"ships",A(P,"ships")}});
    if(!Occupied(P))return R;
    const bool Building=S(J,"phase")==TEXT("building");const int Remaining=Building?FMath::Max(0,I(J,"ready_cycle")-I(M(M(D,"economy"),"market"),"cycle")):0;
    Set(R,"id",I(J,"id"));Set(R,"phase",Building?(Remaining?"building":"ready"):"supply");
    Set(R,"supplied",I(J,"units"));Set(R,"required",Input);Set(R,"remaining",Remaining);Set(R,"cost",I(J,"input_cost")+I(J,"fee"));
    return R;
}
bool Valid(const Map& D,const Map& Replayed)
{
    const auto E=M(D,"economy");if(Has(E,"shipbuilding")!=Has(Replayed,"shipbuilding"))return false;
    return !Has(E,"shipbuilding")||(I(D,"state_schema")>=Schema&&Equal(Get(E,"shipbuilding"),Get(Replayed,"shipbuilding")));
}
bool Unsupported(const Map& D)
{
    const auto E=M(D,"economy"),P=M(E,"shipbuilding");
    if(Number(Get(P,"rules"))&&N(P,"rules")>1)return true;
    auto Future=[](const Map& R){return (Number(Get(R,"rules"))&&N(R,"rules")>1)||
        (Number(Get(R,"definition_version"))&&N(R,"definition_version")>1);};
    if(Future(M(P,"job")))return true;
    for(auto V:A(P,"ships"))if(V->Type==EJson::Object&&Future(V->AsObject()))return true;
    for(auto V:A(E,"ledger"))if(V->Type==EJson::Object&&S(V->AsObject(),"kind").StartsWith(TEXT("shipyard_"))&&Future(V->AsObject()))return true;
    return false;
}
}
