#include "WayfarerSession.h"
#include "WayfarerManufacturing.h"
using namespace WFData;
Map FWayfarerSession::ManufacturingQuote() const{return ReadOnly?Reject("存档已保护。"):WFManufacturing::Quote(State);}
FWayfarerActionResult FWayfarerSession::StartManufacturing(const Map& Q)
{
    if(ReadOnly)return {false,TEXT("存档已保护，操作未生效。")};
    const auto Current=ManufacturingQuote();if(!B(Current,"ok"))return {false,S(Current,"message")};
    if(!Q||!Equal(V(Q).Data,V(Current).Data))return {false,TEXT("制造报价已变化，请重新查看。")} ;
    auto D=Clone(State);if(!WFManufacturing::Replay(M(D,"economy"),M(Current,"event")))return {false,TEXT("制造未受理，物料保留。")};
    Set(D,"credits",I(D,"credits")+I(M(Current,"event"),"delta"));Set(D,"state_schema",FMath::Max(WFManufacturing::Schema,I(D,"state_schema")));
    return Commit(D,TEXT("冷链组件已开始制造。"));
}
FWayfarerActionResult FWayfarerSession::InstallManufacturedModule(int32 JobId)
{
    if(ReadOnly)return {false,TEXT("存档已保护，操作未生效。")};
    const auto Status=WFManufacturing::Status(State);
    if(!B(Status,"active")||I(Status,"id")!=JobId)return {false,TEXT("制造工单已变化，请重新查看。")};
    if(!B(Status,"canInstall"))return {false,S(Status,"reason")};
    auto D=Clone(State);const auto Event=WFManufacturing::FitEntry(M(D,"economy"),JobId);
    if(!Event||!WFManufacturing::Replay(M(D,"economy"),Event))return {false,TEXT("安装未完成，组件保留。")};
    return Commit(D,TEXT("冷链配置已安装。"));
}
