#pragma once
#include "WayfarerData.h"

// Rule revision 1 is replayed from the economy ledger. Never edit these rules
// after release; add an explicit revision when production balance changes.
namespace WFMining
{
WAYFARERRUNTIME_API bool IsContract(const FString& Id);
WAYFARERRUNTIME_API bool Enable(const WFData::Map& Economy);
WAYFARERRUNTIME_API void Advance(const WFData::Map& Economy);
WAYFARERRUNTIME_API FString OrderReason(const WFData::Map& Economy,const FString& Id);
WAYFARERRUNTIME_API bool Reserve(const WFData::Map& Economy,const WFData::Map& Terms);
WAYFARERRUNTIME_API bool Settle(const WFData::Map& Economy,const WFData::Map& Terms);
WAYFARERRUNTIME_API bool Valid(const WFData::Map& State,const WFData::Map& ReplayedEconomy);
WAYFARERRUNTIME_API WFData::Map Status(const WFData::Map& Economy);
WAYFARERRUNTIME_API FString Headline(const WFData::Map& Economy);
WAYFARERRUNTIME_API FString Brief(const WFData::Map& Economy);
}
