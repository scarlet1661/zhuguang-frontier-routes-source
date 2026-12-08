#pragma once
#include "WayfarerData.h"

// Authority-side crew rules. Attendance comes from the physical executor,
// never from elapsed travel time or a UI command.
namespace WFEngineer
{
constexpr int32 Schema=12, Wage=80, PumpBudget=120;
struct FAttendance
{
    FString Station;
    bool AtStation=false, RouteBlocked=false;
};
WAYFARERRUNTIME_API bool Employed(const WFData::Map& D);
WAYFARERRUNTIME_API bool Unsupported(const WFData::Map& D);
WAYFARERRUNTIME_API bool Hire(const WFData::Map& D,FString& Note);
WAYFARERRUNTIME_API bool Dismiss(const WFData::Map& D,FString& Note);
// Material-only policy changes must not release a player's takeover or reset work.
WAYFARERRUNTIME_API bool Configure(const WFData::Map& D,bool Assist,bool Parts,int32 Budget,FString& Note,bool ChangeDuty=true);
WAYFARERRUNTIME_API bool Depart(const WFData::Map& D,const FString& Origin,FString& Note);
WAYFARERRUNTIME_API bool Arrive(const WFData::Map& D,const FString& Port);
WAYFARERRUNTIME_API bool Advance(const WFData::Map& D,double Delta,const FAttendance& Attendance,FString& Note);
WAYFARERRUNTIME_API void PlayerTakeover(const WFData::Map& D,const FString& Action);
WAYFARERRUNTIME_API FString Target(const WFData::Map& D);
WAYFARERRUNTIME_API FString Status(const WFData::Map& D);
// Economy replays only recognised events; final metadata must match the replay.
WAYFARERRUNTIME_API bool Replay(const WFData::Map& Entry,const WFData::Map& Economy);
WAYFARERRUNTIME_API bool Valid(const WFData::Map& D,const WFData::Map& ReplayedEconomy);
}
