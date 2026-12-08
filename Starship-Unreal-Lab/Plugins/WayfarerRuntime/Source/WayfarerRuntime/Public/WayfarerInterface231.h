#pragma once
#include "WayfarerRepair.h"
#include "WayfarerInterface226.h"
class FWayfarerGameplay;
namespace WFUI231 {
struct FLine {FString Label,Text,State;};
struct FPanel {FString Title,Status,StatusKind;TArray<FLine> Lines;double Progress=-1,Duration=-1;bool Suspended=false;};
struct FSnapshot {WFRepairUI::FRepairPresentationSnapshot Repair;FString Next,Alert,TabLabel;FPanel Crew,Card;};
WAYFARERRUNTIME_API FString Copy(const FString& Id,const TMap<FString,FString>& Fields={});
WAYFARERRUNTIME_API FString ActionName(const FString& Id);
WAYFARERRUNTIME_API FSnapshot Read(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FSnapshot Read(const FWayfarerGameplay& G,const WFUI225::FSnapshot& Base);
WAYFARERRUNTIME_API FString Semantic(const FPanel& P);
WAYFARERRUNTIME_API void Device(const FWayfarerGameplay& G,WFUI226::FDevice& D);
WAYFARERRUNTIME_API void Device(const FWayfarerGameplay& G,WFUI226::FDevice& D,const WFRepairUI::FRepairPresentationSnapshot& Repair);
WAYFARERRUNTIME_API FString EventToast(const WFData::Map& E);
WAYFARERRUNTIME_API FString EventJournal(const WFData::Map& E);
WAYFARERRUNTIME_API WFData::Map Audit(FWayfarerGameplay& G);
}
