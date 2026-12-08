#pragma once
#include "WayfarerData.h"
class FWayfarerGameplay;
namespace WFUI225 { struct FSnapshot; }
namespace WFUI226 {
struct FAction {FString Id,Name,Tag,Reason;int Key=0;bool Enabled=false;};
struct FDevice {FString Id,Title,Status,Cause,Next,Steps;TArray<TPair<FString,FString>> Rows;TArray<FAction> Actions;bool Fault=false,Warning=false;FString CrewLabel;int StepIndex=-1;double Progress=-1,Duration=-1;bool ProgressPaused=false;bool ReadoutOnly=false;};
WAYFARERRUNTIME_API FString Copy(const FString& Id,const TMap<FString,FString>& Fields={});
WAYFARERRUNTIME_API FString ShortText(const FString& Original);
WAYFARERRUNTIME_API FString CrewStatusId(const FWayfarerGameplay& G);
FString DriveSideStatus(const WFData::Map& Campaign,bool Starboard);
WAYFARERRUNTIME_API FString Crew(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString SuggestionId(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString Suggestion(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString Order(const FWayfarerGameplay& G,const FString& Id,bool Compact=false);
WAYFARERRUNTIME_API FString OrderOrigin(const FWayfarerGameplay& G,const FString& Id);
WAYFARERRUNTIME_API FString OrderRoute(const FWayfarerGameplay& G,const FString& Id);
WAYFARERRUNTIME_API FDevice Device(const FWayfarerGameplay& G,const FString& Id);
// One synchronous refresh of the five cabin screens. Nothing survives the call.
WAYFARERRUNTIME_API TArray<FDevice> Devices(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API TArray<FDevice> Devices(const FWayfarerGameplay& G,const WFUI225::FSnapshot& Base);
WAYFARERRUNTIME_API FString Semantic(const FDevice& D);
WAYFARERRUNTIME_API FString ErrorCode(const FString& Original,bool Startup);
WAYFARERRUNTIME_API WFData::Map Audit(FWayfarerGameplay& G);
}
