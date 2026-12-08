#pragma once
#include "WayfarerData.h"
class FWayfarerSession;
namespace WFTransport
{
WAYFARERRUNTIME_API bool IsRoute(const FString& Id);
// Current inventories only: this is neither a reservation nor an arrival forecast.
WAYFARERRUNTIME_API FString SupplyReason(const WFData::Map& Economy,const FString& Id);
WAYFARERRUNTIME_API WFData::Map Choice(const FWayfarerSession& Session,const FString& Id);
WAYFARERRUNTIME_API WFData::List Choices(const FWayfarerSession& Session);
}
