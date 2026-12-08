#pragma once
#include "WayfarerData.h"
namespace WFAgriculture
{
WAYFARERRUNTIME_API bool IsContract(const FString& Id);
WAYFARERRUNTIME_API bool Enable(const WFData::Map& E);
WAYFARERRUNTIME_API void Advance(const WFData::Map& E);
WAYFARERRUNTIME_API FString OrderReason(const WFData::Map& E,const FString& Id);
WAYFARERRUNTIME_API bool Reserve(const WFData::Map& E,const WFData::Map& Terms);
WAYFARERRUNTIME_API bool Settle(const WFData::Map& E,const WFData::Map& Terms);
WAYFARERRUNTIME_API bool Valid(const WFData::Map& D,const WFData::Map& Replay);
WAYFARERRUNTIME_API WFData::Map Status(const WFData::Map& E);
WAYFARERRUNTIME_API FString Headline(const WFData::Map& E);
WAYFARERRUNTIME_API FString Brief(const WFData::Map& E);
}
