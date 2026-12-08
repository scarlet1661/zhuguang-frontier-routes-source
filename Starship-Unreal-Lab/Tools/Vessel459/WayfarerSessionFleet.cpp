#include "WayfarerSession.h"
#include "WayfarerFleet.h"
using namespace WFData;
Map FWayfarerSession::VesselQuote(const FString& Target) const
{
    if(!VesselCandidate||ReadOnly)return Reject("换船尚未开放。");
    return WFFleet::Quote(State,Target);
}
FWayfarerActionResult FWayfarerSession::SwitchVessel(const Map& Quote)
{
    if(!VesselCandidate||ReadOnly||!B(Quote,"ok"))return {false,TEXT("换船不可用。")};
    const auto Current=VesselQuote(S(Quote,"target"));
    if(!B(Current,"ok")||!Equal(V(Current).Data,V(Quote).Data))return {false,TEXT("船况已变化，请重新选择。")};
    auto D=Clone(State);if(!WFFleet::Apply(D,M(Current,"event")))return {false,TEXT("换船不可用。")};
    const auto Result=Commit(D,TEXT("已更换驾驶船舶。"));
    return Result.Ok?Result:FWayfarerActionResult{false,TEXT("换船未保存，原船保持不变。")};
}
