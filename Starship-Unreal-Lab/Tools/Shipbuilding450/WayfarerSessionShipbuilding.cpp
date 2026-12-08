#include "WayfarerSession.h"
#include "WayfarerShipbuilding.h"
using namespace WFData;
Map FWayfarerSession::ShipbuildingQuote(const FString& Action,int32 Qty,int32 JobId) const
{
    if(!ShipbuildingCandidate)return Reject("建造服务尚未开放。");
    return ReadOnly?Reject("存档已保护。"):WFShipbuilding::Quote(State,Action,Qty,JobId);
}
FWayfarerActionResult FWayfarerSession::ConfirmShipbuilding(const Map& Q)
{
    if(!ShipbuildingCandidate||ReadOnly||!Q)return {false,TEXT("建造操作未生效。")};
    const auto Current=ShipbuildingQuote(S(Q,"action"),I(Q,"qty"),I(Q,"job"));
    if(!B(Current,"ok"))return {false,S(Current,"message")};
    if(!Equal(V(Q).Data,V(Current).Data))return {false,TEXT("建造报价已变化，请重新查看。")};
    auto D=Clone(State);
    if(!WFShipbuilding::Replay(M(D,"economy"),M(Current,"event")))return {false,TEXT("建造操作未生效。")};
    Set(D,"credits",I(D,"credits")+I(M(Current,"event"),"delta"));Set(D,"state_schema",FMath::Max(WFShipbuilding::Schema,I(D,"state_schema")));
    const auto A=S(Current,"action");
    return Commit(D,A==TEXT("supply")?TEXT("材料已入库。"):A==TEXT("return")?TEXT("材料已取回。"):A==TEXT("start")?TEXT("建造已开始。"):TEXT("飞船已交付。"));
}
