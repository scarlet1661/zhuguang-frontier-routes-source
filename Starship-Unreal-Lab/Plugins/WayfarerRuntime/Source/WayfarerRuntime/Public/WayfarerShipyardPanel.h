#pragma once
#include "WayfarerData.h"
class FWayfarerGameplay;

// Presentation of the existing shipbuilding/fleet transactions. No economy rules.
struct WAYFARERRUNTIME_API FWayfarerShipyardPanel
{
    WFData::Map Read(const FWayfarerGameplay& Game);
    bool Preview(FWayfarerGameplay& Game,const FString& Action,int32 Qty=0,const FString& Target=FString());
    bool Confirm(FWayfarerGameplay& Game);
    void Cancel();
    bool Quoted()const{return Quote.IsValid();}
private:
    WFData::Map Quote;
    FString Context,Feedback,HaulAction;
    bool Switching=false;
    void Synchronize(const FWayfarerGameplay& Game);
    static FString Guard(const FWayfarerGameplay& Game);
};
