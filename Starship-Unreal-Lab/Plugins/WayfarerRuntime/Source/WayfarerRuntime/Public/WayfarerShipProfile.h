#pragma once
#include "WayfarerData.h"
namespace WFShipProfile
{
using namespace WFData;
constexpr int32 Schema=17;
WAYFARERRUNTIME_API FString Current(const Map& Economy);
WAYFARERRUNTIME_API bool OwnedCold(const Map& Economy);
WAYFARERRUNTIME_API int32 CapacityOffset(const Map& Economy);
WAYFARERRUNTIME_API double WarmRate(const Map& Economy,int32 Insulation);
WAYFARERRUNTIME_API Map Quote(const Map& Data,const FString& Key);
WAYFARERRUNTIME_API bool Apply(const Map& Economy,const Map& Entry);
WAYFARERRUNTIME_API bool Unsupported(const Map& Data);
}
