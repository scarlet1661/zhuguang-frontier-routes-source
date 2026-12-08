#pragma once
#include "WayfarerData.h"
namespace WFRelayProject
{
using namespace WFData;
constexpr int32 Schema=16,Parts=4,Delivery=8,StockLimit=24;
WAYFARERRUNTIME_API bool Recovered(const Map& E);
WAYFARERRUNTIME_API bool Online(const Map& E);
WAYFARERRUNTIME_API Map Status(const Map& D);
WAYFARERRUNTIME_API Map Quote(const Map& D);
WAYFARERRUNTIME_API Map InstallEntry(const Map& E,bool RecoveryDone);
WAYFARERRUNTIME_API bool ApplyInstall(const Map& E,const Map& Entry,bool RecoveryDone);
WAYFARERRUNTIME_API void Advance(const Map& E);
WAYFARERRUNTIME_API FString SupplyReason(const Map& E);
WAYFARERRUNTIME_API bool Reserve(const Map& E,const Map& Terms);
WAYFARERRUNTIME_API bool Settle(const Map& E,const Map& Terms);
WAYFARERRUNTIME_API bool Valid(const Map& D,const Map& Replay);
}
