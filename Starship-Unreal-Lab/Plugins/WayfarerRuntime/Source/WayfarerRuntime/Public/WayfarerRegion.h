#pragma once
#include "WayfarerData.h"
namespace WFRegion
{
// Read models are detached projections of the existing durable economic ledger.
WAYFARERRUNTIME_API WFData::Map Customer(const WFData::Map& Economy,const FString& Id=TEXT("meadow_coop"));
WAYFARERRUNTIME_API WFData::Map Reservation(const WFData::Map& Economy);
WAYFARERRUNTIME_API FString ReturnReason(const WFData::Map& State);
// Called only on a transaction candidate (or independent ledger replay).
WAYFARERRUNTIME_API bool ReserveReturn(const WFData::Map& Economy,const WFData::Map& Terms);
}
