#pragma once
#include "WayfarerData.h"

// Player-owned commissioned goods. Revision 1 never changes after release;
// factory public stock and contract cargo remain separate ownership domains.
namespace WFProcessing
{
constexpr int32 Schema=13;
constexpr int32 Input=4;
WAYFARERRUNTIME_API WFData::Map Quote(const WFData::Map& State);
WAYFARERRUNTIME_API WFData::Map Status(const WFData::Map& State);
WAYFARERRUNTIME_API WFData::Map StartEntry(const WFData::Map& Economy);
WAYFARERRUNTIME_API WFData::Map CollectEntry(const WFData::Map& Economy,int32 JobId);
// Exact canonical events, used both by commits and the existing ledger replay.
WAYFARERRUNTIME_API bool Replay(const WFData::Map& Economy,const WFData::Map& Entry);
WAYFARERRUNTIME_API bool Valid(const WFData::Map& State,const WFData::Map& ReplayEconomy);
}
