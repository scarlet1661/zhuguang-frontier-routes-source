#pragma once
#include "WayfarerData.h"

namespace WFNpcHaul
{
using namespace WFData;
inline constexpr int32 Schema=26, Fee=150, Payout=650, Cycles=2;
bool Reserved(const Map& Economy,const FString& Vessel);
Map Quote(const Map& State,const FString& Action,const FString& Target);
Map Status(const Map& State);
bool Replay(const Map& Economy,const Map& Entry);
bool Valid(const Map& State,const Map& ReplayedEconomy);
bool Unsupported(const Map& State);
}
