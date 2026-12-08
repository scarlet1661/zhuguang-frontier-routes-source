#pragma once
#include "WayfarerData.h"
namespace WFEconomy
{
using namespace WFData;
WAYFARERRUNTIME_API Map Initial(int32 Balance=0,List Paid={},bool Dynamic=true);
WAYFARERRUNTIME_API Map Orders(); // Detached compatibility view; mutations never change content.
WAYFARERRUNTIME_API int32 Level(const Map& E,const FString& Key);
WAYFARERRUNTIME_API int32 Capacity(const Map& E);
WAYFARERRUNTIME_API int32 Units(const Map& E);
WAYFARERRUNTIME_API int32 Reserved(const Map& D);
WAYFARERRUNTIME_API FString Other(const FString& Port);
WAYFARERRUNTIME_API FString Destination(const Map& D);
WAYFARERRUNTIME_API FString PortName(const FString& Port);
WAYFARERRUNTIME_API FString GoodName(const FString& Good);
WAYFARERRUNTIME_API TArray<FString> Goods(const Map& E);
WAYFARERRUNTIME_API TArray<FString> Stations(const Map& E);
// Farm sales use the existing production stock, never a second market inventory.
WAYFARERRUNTIME_API bool CanTrade(const Map& E,const FString& Port,const FString& Good,bool Buying);
WAYFARERRUNTIME_API int32 Stock(const Map& E,const FString& Port,const FString& Good);
WAYFARERRUNTIME_API FString Focus(const Map& E,const FString& Port);
WAYFARERRUNTIME_API FString Availability(const Map& E,const FString& Port,const FString& Good);
WAYFARERRUNTIME_API bool AdvanceMarket(const Map& E,const FString& Port);
// v4 opt-in establishes the voyage origin for older, static-market saves.
// It does not add stock, reset a hold, or open the unrelated frontier economy.
WAYFARERRUNTIME_API bool EnableIndustrialMarket(const WFData::Map& Economy);
WAYFARERRUNTIME_API void EnableOuterMarket(const Map& E,const FString& Origin);
WAYFARERRUNTIME_API void EnableSurfaceNavigation(const Map& E,const FString& Origin);
WAYFARERRUNTIME_API Map ProjectedMarket(const Map& E,const FString& Port);
WAYFARERRUNTIME_API int32 TradeTotal(const Map& E,const FString& Port,const FString& Good,int32 Qty,bool Buying,double Quality=100);
WAYFARERRUNTIME_API Map Quote(const Map& D,const FString& Good,int32 Qty,bool Buying);
constexpr int32 KitCapacity=2;
WAYFARERRUNTIME_API bool ApplyKitEntry(const Map& Economy,const Map& Entry);
WAYFARERRUNTIME_API bool ApplyYardEntry(const Map& Economy,const Map& Entry);
WAYFARERRUNTIME_API Map UpgradeQuote(const Map& D,const FString& Key);
WAYFARERRUNTIME_API void ApplyTrade(const Map& D,const Map& Q);
WAYFARERRUNTIME_API Map Invoice(const Map& D);
WAYFARERRUNTIME_API Map PreviewContract(const FString& Id,bool Legacy=false);
WAYFARERRUNTIME_API bool Settle(const Map& D,const FString& Id);
WAYFARERRUNTIME_API bool Valid(const Map& D);
WAYFARERRUNTIME_API bool GreenhouseOffer(const Map& D);
WAYFARERRUNTIME_API const TArray<FString>& GreenhousePickupPorts();
WAYFARERRUNTIME_API int32 Remaining(const Map& E);
}
