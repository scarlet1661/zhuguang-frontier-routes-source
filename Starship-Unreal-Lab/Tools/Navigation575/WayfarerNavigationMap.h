#pragma once
#include "WayfarerData.h"
class FWayfarerGameplay;

// UI-local selection. Only Confirm calls the existing destination transaction.
struct FWayfarerNavigationMap
{
    WFData::Map Read(const FWayfarerGameplay& Game);
    bool Select(const FWayfarerGameplay& Game,const FString& Place);
    WFData::Map SelectTask(const FWayfarerGameplay& Game,const FString& Task);
    void Cancel(const FWayfarerGameplay& Game);
    bool Confirm(FWayfarerGameplay& Game);
private:
    FString Context,Selected,Feedback;
    void Synchronize(const FWayfarerGameplay& Game);
    static WFData::List Tasks(const FWayfarerGameplay& Game);
};
