#include "WayfarerManufacturing.h"
#include "WayfarerEconomy.h"
#include "WayfarerShipProfile.h"
using namespace WFData;
namespace WFManufacturing
{
namespace
{
Map Book(const Map& E){return Has(E,"manufacturing")?M(E,"manufacturing"):Make({{"rules",1},{"next_id",1},{"job",Make()}});}
bool ProcessingOccupied(const Map& E){return !M(M(E,"processing"),"job")->Values.IsEmpty();}
}
bool Occupied(const Map& E){return !M(Book(E),"job")->Values.IsEmpty();}
Map StartEntry(const Map& E)
{
    const auto P=Book(E),Parts=M(M(E,"hold"),"parts");const int Cycle=I(M(E,"market"),"cycle");
    if(I(P,"rules")!=1||I(P,"next_id")<1||I(P,"next_id")==MAX_int32||Occupied(E)||ProcessingOccupied(E)||WFShipProfile::OwnedCold(E)||
       !Has(E,"industry")||!Has(E,"market")||S(M(E,"market"),"last_port")!=TEXT("haven")||Cycle>MAX_int32-Cycles||I(Parts,"units")<Input)return nullptr;
    const int Cost=int32(int64(I(Parts,"cost"))*Input/I(Parts,"units"));
    if(Cost<0||Cost>MAX_int32-Fee)return nullptr;
    return Make({{"kind","module_start"},{"rules",1},{"id",I(P,"next_id")},{"recipe","cold_chain_v1"},{"port","haven"},
        {"cycle",Cycle},{"ready_cycle",Cycle+Cycles},{"input_units",Input},{"input_cost",Cost},{"fee",Fee},{"delta",-Fee}});
}
Map FitEntry(const Map& E,int32 JobId)
{
    const auto J=M(Book(E),"job");
    if(!Occupied(E)||I(J,"id")!=JobId||WFShipProfile::OwnedCold(E)||S(M(E,"market"),"last_port")!=TEXT("haven")||
       I(M(E,"market"),"cycle")<I(J,"ready_cycle")||WFEconomy::Units(E)!=0)return nullptr;
    return Make({{"kind","module_fit"},{"rules",1},{"id",JobId},{"recipe","cold_chain_v1"},{"port","haven"},
        {"cycle",I(M(E,"market"),"cycle")},{"from",WFShipProfile::Current(E)},{"to","cold_chain"},{"cost",I(J,"input_cost")+I(J,"fee")},{"delta",0}});
}
bool Replay(const Map& E,const Map& Entry)
{
    const auto Kind=S(Entry,"kind");if(!In(Kind,{"module_start","module_fit"}))return false;
    const bool Start=Kind==TEXT("module_start");const auto Expected=Start?StartEntry(E):FitEntry(E,I(Entry,"id"));
    if(!Expected||!Equal(V(Expected).Data,V(Entry).Data))return false;
    auto P=Clone(Book(E));
    if(Start){
        auto Parts=M(M(E,"hold"),"parts");Set(Parts,"units",I(Parts,"units")-Input);Set(Parts,"cost",I(Parts,"cost")-I(Entry,"input_cost"));
        Set(P,"next_id",I(P,"next_id")+1);Set(P,"job",Clone(Entry));
    }else Set(P,"job",Make());
    Set(E,"manufacturing",P);Add(E,"ledger",Clone(Entry));return true;
}
Map Quote(const Map& D)
{
    const auto E=M(D,"economy");
    if(S(M(D,"flight"),"dock")!=TEXT("haven"))return Reject("请到启明港制造。");
    if(!In(S(D,"stage"),{"available","settled"}))return Reject("请先完成当前委托。");
    if(WFShipProfile::OwnedCold(E))return Reject("已拥有冷链组件。");
    if(!Has(E,"industry"))return Reject("完成矿场补给后开放制造。");
    if(Occupied(E))return Reject("已有制造工单。");
    if(ProcessingOccupied(E))return Reject("请先领取加工成品。");
    if(I(M(M(E,"hold"),"parts"),"units")<Input)return Reject("需要自备 4 U 工程配件。");
    if(I(D,"credits")<Fee)return Reject("制造费不足，需要 150 CR。");
    const auto Event=StartEntry(E);if(!Event)return Reject("暂时无法制造。");
    return Make({{"ok",true},{"event",Event},{"price",Fee},{"revision",A(E,"ledger").Num()}});
}
Map Status(const Map& D)
{
    const auto E=M(D,"economy"),J=M(Book(E),"job");if(!Occupied(E))return Make({{"active",false}});
    const int Remaining=FMath::Max(0,I(J,"ready_cycle")-I(M(E,"market"),"cycle"));FString Reason;
    if(S(M(D,"flight"),"dock")!=TEXT("haven"))Reason=TEXT("请回启明港安装。");
    else if(Remaining)Reason=TEXT("组件制造中。");
    else if(!In(S(D,"stage"),{"available","settled"}))Reason=TEXT("请先完成当前委托。");
    else if(WFEconomy::Units(E)!=0)Reason=TEXT("请先清空货舱。");
    else if(!FitEntry(E,I(J,"id")))Reason=TEXT("暂时无法安装，组件保留。");
    return Make({{"active",true},{"id",I(J,"id")},{"recipe","cold_chain_v1"},{"port","haven"},{"remaining",Remaining},
        {"ready",Remaining==0},{"cost",I(J,"input_cost")+I(J,"fee")},{"canInstall",Reason.IsEmpty()},{"reason",Reason}});
}
bool Valid(const Map& D,const Map& ReplayE)
{
    const auto E=M(D,"economy");if(Has(E,"manufacturing")!=Has(ReplayE,"manufacturing"))return false;
    return !Has(E,"manufacturing")||(I(D,"state_schema")>=Schema&&Equal(Get(E,"manufacturing"),Get(ReplayE,"manufacturing")));
}
bool Unsupported(const Map& D)
{
    if(Number(Get(M(M(D,"economy"),"manufacturing"),"rules"))&&N(M(M(D,"economy"),"manufacturing"),"rules")>1)return true;
    for(auto Item:A(M(D,"economy"),"ledger"))if(Item->Type==EJson::Object){auto R=Item->AsObject();if(S(R,"kind").StartsWith(TEXT("module_"))&&Number(Get(R,"rules"))&&N(R,"rules")>1)return true;}
    return false;
}
}
