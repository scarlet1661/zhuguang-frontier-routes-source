#pragma once
#include "CoreMinimal.h"
#include "WayfarerData.h"
class FWayfarerGameplay;
namespace WFView
{
WAYFARERRUNTIME_API FString Station(const FString& Id);
WAYFARERRUNTIME_API FString Action(const FString& Id);
WAYFARERRUNTIME_API TArray<FString> Actions(const FWayfarerGameplay& G,const FString& Station);
WAYFARERRUNTIME_API FString Repair(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString ObjectiveStation(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString Objective(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString DepartureHint(const FWayfarerGameplay& G);
// Physical hold contents, shared with the manifest and cabin instruments.
WAYFARERRUNTIME_API int32 CargoOnboard(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString Manifest(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString Receipt(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString Terminal(const FWayfarerGameplay& G,const FString& Station);
WAYFARERRUNTIME_API FString Instrument(const FWayfarerGameplay& G,int32 Index);
WAYFARERRUNTIME_API bool IsScreen(const FString& Station);
WAYFARERRUNTIME_API FString Ledger(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString MarketRow(const FWayfarerGameplay& G,const FString& Good);
WAYFARERRUNTIME_API TArray<FString> MarketGoods(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString OreStockWarning(const FWayfarerGameplay& G,int32 Remaining);
FString FoodStockWarning(const FWayfarerGameplay& G,int32 Remaining);
WAYFARERRUNTIME_API FString QuoteSummary(const FWayfarerGameplay& G,const WFData::Map& Quote);
WAYFARERRUNTIME_API FString QuoteDetail(const FWayfarerGameplay& G,const WFData::Map& Quote);
WAYFARERRUNTIME_API FString CoolingDecision(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString UpgradeGain(const FString& Key,int32 Current);
WAYFARERRUNTIME_API FString OrderDetail(const FWayfarerGameplay& G,const FString& Key);
WAYFARERRUNTIME_API FString RiskBrief(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString RegionBrief(const FWayfarerGameplay& G,const WFData::Map& PendingQuote=WFData::Map());
WAYFARERRUNTIME_API FString SurfaceRoutes(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString RegionHeadline(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString Business(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString BusinessHeadline(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API FString NextBusiness(const FWayfarerGameplay& G);
WAYFARERRUNTIME_API double CoolingQuality(const FWayfarerGameplay& G);
}
