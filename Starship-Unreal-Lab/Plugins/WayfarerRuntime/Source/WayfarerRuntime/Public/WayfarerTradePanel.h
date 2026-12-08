#pragma once
#include "WayfarerData.h"
class FWayfarerGameplay;

// Transient presentation state only. Never serialized into the campaign.
struct WAYFARERRUNTIME_API FWayfarerTradePanel
{
    WFData::Map Quote,LastSubmitted;
    FString Good, Feedback;
    FString LastOutcomeMessage;
    bool Buying=false,Completed=false;
    void Clear();
    void Synchronize(const FWayfarerGameplay& Game);
    void Preview(FWayfarerGameplay& Game,const FString& GoodId,int32 Quantity,bool Buying);
    bool CanConfirm(const FWayfarerGameplay& Game) const;
    bool Confirm(FWayfarerGameplay& Game);
private:
    FString Context;
    static FString ContextOf(const FWayfarerGameplay& Game);
};
