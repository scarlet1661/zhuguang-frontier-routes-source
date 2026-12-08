#pragma once
#include "WayfarerData.h"

// MAIN450 isolated prototype. No actor swap or public purchase entry point.
namespace WFShipbuilding
{
constexpr int32 Schema=19,Input=40,Fee=4000,Cycles=4;
WAYFARERRUNTIME_API WFData::Map Book(const WFData::Map& Economy);
WAYFARERRUNTIME_API WFData::Map Entry(const WFData::Map& Economy,const FString& Action,int32 Qty,int32 JobId);
WAYFARERRUNTIME_API WFData::Map Quote(const WFData::Map& State,const FString& Action,int32 Qty,int32 JobId);
WAYFARERRUNTIME_API WFData::Map Status(const WFData::Map& State);
WAYFARERRUNTIME_API bool Replay(const WFData::Map& Economy,const WFData::Map& Entry);
WAYFARERRUNTIME_API bool Valid(const WFData::Map& State,const WFData::Map& ReplayedEconomy);
WAYFARERRUNTIME_API bool Unsupported(const WFData::Map& State);
}
