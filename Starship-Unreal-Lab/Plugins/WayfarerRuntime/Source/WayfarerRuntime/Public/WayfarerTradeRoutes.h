#pragma once
#include "WayfarerData.h"
// Detached information only: no executable quote, reservation, route change or I/O.
namespace WFTradeRoutes
{
WAYFARERRUNTIME_API WFData::Map Food(const WFData::Map& Campaign,bool RapidQuantum=false);
WAYFARERRUNTIME_API WFData::Map Parts(const WFData::Map& Campaign,int32 Quantity,bool RapidQuantum=false);
WAYFARERRUNTIME_API FString PartsBrief(const WFData::Map& Comparison);
// Requires a current food-buy quote. Applies it only to a detached campaign.
WAYFARERRUNTIME_API WFData::Map FoodPurchase(const WFData::Map& Campaign,const WFData::Map& PendingQuote,bool RapidQuantum=false);
WAYFARERRUNTIME_API FString Brief(const WFData::Map& Comparison);
}
