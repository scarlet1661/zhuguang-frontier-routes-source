#pragma once
#include "WayfarerData.h"

class FWayfarerSession;

// Read-only stellar planning. No session mutation, reservation, RNG or I/O.
namespace WFRoutePreview
{
WAYFARERRUNTIME_API WFData::Map Query(const FString& Origin,const FString& Destination,bool RapidQuantum=false);
WAYFARERRUNTIME_API WFData::Map ForSession(const FWayfarerSession& Session,const FString& Destination);
WAYFARERRUNTIME_API FString Summary(const WFData::Map& Preview);
WAYFARERRUNTIME_API FString Detail(const WFData::Map& Preview);
WAYFARERRUNTIME_API FString Scope();
}
