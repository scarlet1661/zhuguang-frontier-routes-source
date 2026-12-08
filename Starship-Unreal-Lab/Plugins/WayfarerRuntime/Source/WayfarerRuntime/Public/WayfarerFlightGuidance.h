#pragma once
#include "WayfarerInterface225.h"
class FWayfarerGameplay;
namespace WFUI231 { struct FSnapshot; }
// UI-03 / MAIN233: projections only. No persistent tutorial or flight state.
namespace WFFlightGuidance {
struct FSnapshot { WFData::Map Card; FString Next; };
WAYFARERRUNTIME_API FString Copy(const FString& Id,const TMap<FString,FString>& Fields={});
WAYFARERRUNTIME_API WFData::List Keys(const FString& View);
WAYFARERRUNTIME_API FSnapshot Read(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FSnapshot Read(const FWayfarerGameplay& G,const WFUI225::FSnapshot& Base,const WFUI231::FSnapshot& Repair);
WAYFARERRUNTIME_API FString CardText(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString CardText(const FWayfarerGameplay& G,const FSnapshot& Snapshot);
WAYFARERRUNTIME_API FString Readout(const WFUI225::FSnapshot& S);
WAYFARERRUNTIME_API bool CanToggleView(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API WFData::Map Audit(FWayfarerGameplay& G);
}
