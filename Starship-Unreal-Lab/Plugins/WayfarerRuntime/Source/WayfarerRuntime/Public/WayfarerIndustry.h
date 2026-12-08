#pragma once
#include "WayfarerData.h"
namespace WFIndustry
{
WAYFARERRUNTIME_API bool Enable(const WFData::Map& Economy);
WAYFARERRUNTIME_API void Advance(const WFData::Map& Economy);
WAYFARERRUNTIME_API FString SupplyReason(const WFData::Map& Economy);
WAYFARERRUNTIME_API bool ReserveSupply(const WFData::Map& Economy,int Quantity);
WAYFARERRUNTIME_API void DeliveredSupply(const WFData::Map& Economy,int Quantity);
WAYFARERRUNTIME_API bool Valid(const WFData::Map& State,const WFData::Map& ReplayedEconomy);
WAYFARERRUNTIME_API WFData::Map Status(const WFData::Map& Economy);
WAYFARERRUNTIME_API FString Brief(const WFData::Map& Economy);
}
