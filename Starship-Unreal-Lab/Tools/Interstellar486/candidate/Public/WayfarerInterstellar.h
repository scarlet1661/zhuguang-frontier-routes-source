#pragma once
#include "WayfarerStellar.h"
#include "WayfarerStellarTransit.h"
#include "WayfarerData.h"

// The first interstellar corridor. Each endpoint has its own system frame;
// coordinates in different systems must never be subtracted or interpolated.
// Admission, charging money and committing arrival belong to the session.
namespace WFInterstellar
{
enum class EPhase { Aligning, Crossing, Exiting, Arrived, Cancelled };
struct FEndpoint
{
    FString System, Port;
    WFStellar::FFrame Frame;
    FVector3d Gate = FVector3d::ZeroVector;
};
struct FPlan
{
    FEndpoint Origin, Destination;
    bool Valid = false;
    double AlignSeconds = 6, CrossSeconds = 18, ExitSeconds = 4;
    double Duration() const { return AlignSeconds + CrossSeconds + ExitSeconds; }
};
struct FState
{
    double Elapsed = 0;
    bool Paused = false, Cancelled = false;
};
struct FStep
{
    FState State;
    double Consumed = 0;
    bool Valid = false, JustArrived = false;
};
// Prototype timing/endpoint geometry is revision 1, not a published fare or
// equipment/cargo-space decision. No existing campaign format is changed.
WAYFARERRUNTIME_API FPlan Plan(const FString& OriginSystem);
WAYFARERRUNTIME_API FString SystemForPort(const FString& Port);
// Explicit corridor endpoints; a random port is not an interstellar entrance.
WAYFARERRUNTIME_API FPlan CorridorPlan(const FString& OriginPort, const FString& DestinationPort);
// Integration entry for ordinary quantum navigation: never joins frames from
// different systems. Existing home-system plans are returned unchanged.
WAYFARERRUNTIME_API WFTransit::FPlan LocalQuantumPlan(const FString& OriginPort,
    const FString& DestinationPort, FVector3d LocalEntry, bool Manual=false);
WAYFARERRUNTIME_API bool Valid(const FPlan& Plan, const FState& State);
WAYFARERRUNTIME_API EPhase Phase(const FPlan& Plan, const FState& State);
WAYFARERRUNTIME_API FString CurrentSystem(const FPlan& Plan, const FState& State);
WAYFARERRUNTIME_API bool CanCancel(const FPlan& Plan, const FState& State);
WAYFARERRUNTIME_API bool Cancel(const FPlan& Plan, FState& State);
WAYFARERRUNTIME_API FStep Advance(const FPlan& Plan, const FState& State, double Delta);
WAYFARERRUNTIME_API WFData::Map Record(const FPlan& Plan, const FState& State);
// Invalid/future input leaves both output arguments unchanged.
WAYFARERRUNTIME_API bool Restore(const WFData::Map& Data, FPlan& Plan, FState& State);
}
