#pragma once
#include "WayfarerData.h"
class FWayfarerGameplay;

// Presentation state only. The session owns every transaction and production rule.
struct WAYFARERRUNTIME_API FWayfarerManufacturingPanel
{
    void SelectRecipe(const FString& Id);
    void Synchronize(const FWayfarerGameplay& Game);
    WFData::Map Read(const FWayfarerGameplay& Game);
    bool Preview(FWayfarerGameplay& Game);
    void Cancel();
    bool Confirm(FWayfarerGameplay& Game);
    bool Install(FWayfarerGameplay& Game,int32 ExpectedJob);
private:
    WFData::Map Quote;
    FString Context,Feedback,Recipe=TEXT("cold_chain_v1");
    static FString ContextOf(const FWayfarerGameplay& Game);
    static FString Guard(const FWayfarerGameplay& Game);
};
