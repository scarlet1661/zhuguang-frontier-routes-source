#pragma once
#include "WayfarerData.h"

// Read-only progression from committed deliveries. No counters or migrations.
namespace WFContractProgression
{
WAYFARERRUNTIME_API int32 Completed(const WFData::Map& Economy);
// Progress comes only from committed contract rows, never a separate save counter.
WAYFARERRUNTIME_API int32 SupplyCompleted(const WFData::Map& Economy);
WAYFARERRUNTIME_API WFData::Map SupplyOffer(const WFData::Map& Economy,const FString& Contract);
WAYFARERRUNTIME_API FString AdmissionReason(const WFData::Map& Economy,const FString& Contract);
}
