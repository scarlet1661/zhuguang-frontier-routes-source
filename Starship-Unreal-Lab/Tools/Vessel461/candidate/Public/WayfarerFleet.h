#pragma once
#include "WayfarerData.h"
namespace WFFleet
{
using namespace WFData;
inline constexpr int32 Schema=20;
FString Active(const Map& Economy);
FString Model(const Map& Economy);
List EquipmentRows(const Map& Economy);
Map Book(const Map& Economy);
Map Quote(const Map& State,const FString& Target);
bool Replay(const Map& Economy,const Map& Entry);
bool Apply(const Map& State,const Map& Entry);
bool Valid(const Map& State,const Map& ReplayedEconomy);
bool Unsupported(const Map& State);
bool HasDriveRule(const Map& State,const char* Rule);
}
