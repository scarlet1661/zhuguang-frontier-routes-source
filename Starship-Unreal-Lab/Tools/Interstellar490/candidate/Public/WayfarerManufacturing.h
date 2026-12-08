#pragma once
#include "WayfarerData.h"

// First commissioned module. Recipe version1 is immutable after publication.
namespace WFManufacturing
{
constexpr int32 Schema=18,Input=4,Fee=150,Cycles=2;
// Trial recipe; not a change to the published cold-chain recipe.
constexpr int32 JumpSchema=24,JumpInput=8,JumpFee=600,JumpCycles=2,JumpSpace=4;
WAYFARERRUNTIME_API bool OwnedJump(const WFData::Map& Economy);
WAYFARERRUNTIME_API bool Occupied(const WFData::Map& Economy);
WAYFARERRUNTIME_API WFData::Map Quote(const WFData::Map& State,const FString& Recipe=TEXT("cold_chain_v1"));
WAYFARERRUNTIME_API WFData::Map Status(const WFData::Map& State);
WAYFARERRUNTIME_API WFData::Map StartEntry(const WFData::Map& Economy,const FString& Recipe=TEXT("cold_chain_v1"));
WAYFARERRUNTIME_API WFData::Map FitEntry(const WFData::Map& Economy,int32 JobId);
WAYFARERRUNTIME_API bool Replay(const WFData::Map& Economy,const WFData::Map& Entry);
WAYFARERRUNTIME_API bool Valid(const WFData::Map& State,const WFData::Map& ReplayedEconomy);
WAYFARERRUNTIME_API bool Unsupported(const WFData::Map& State);
}
