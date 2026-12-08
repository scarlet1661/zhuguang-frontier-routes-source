#pragma once
#include "WayfarerCargo.h"

struct FWayfarerCargoLabel
{
    FString Name, Good, IconKey, Ownership;
    int32 Units=0;
};

// Read-only presentation contract. Empty Good/IconKey means neutral cargo,
// never an inferred food/medicine type based on the container's appearance.
namespace WFCargoLabels
{
WAYFARERRUNTIME_API FWayfarerCargoLabel ContractBatch(const WFData::Map& State,int32 Batch);
WAYFARERRUNTIME_API FWayfarerCargoLabel Describe(const FWayfarerCase& Case);
}
