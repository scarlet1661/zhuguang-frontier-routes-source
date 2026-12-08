#pragma once
#include "CoreMinimal.h"

// Runtime-only value API. Nothing here is a save record or an input to navigation.
namespace WFTransitPresentation
{
enum class ECue : uint8 { None, ChargeStarted, CruiseStarted, ExitStarted, Interrupted, ExitCompleted };
struct FSnapshot
{
    FGuid Epoch;
    uint64 Sequence=0;
    ECue Cue=ECue::None;
    // Phase is the original WFTransit::Phase key; inactive means no stellar transfer.
    FString Phase=TEXT("inactive"),Control=TEXT("none"),View=TEXT("external"),BlockReason;
    // Effect phase can remain quantum while the control phase is braking/rejoin.
    FString QuantumPhase;
    FString Origin,Destination;
    double ElapsedSeconds=0,PhaseSeconds=0,PhaseDurationSeconds=0,PhaseProgress=0;
    // Derived from the canonical path, never persisted separately. -1 hides legacy legs.
    int32 QuantumLegIndex=-1,QuantumLegCount=0;
    double QuantumLegProgress=0,QuantumLegRemainingSeconds=0;
    bool HasTransit=false,Valid=true,Suspended=false,ShowQuantum=false,Animate=false,AllowCues=false;
};

// One cursor per presentation consumer, never shared with gameplay. First bind,
// new loaded session, and view changes establish a baseline without replaying.
struct WAYFARERRUNTIME_API FCursor
{
    ECue Poll(const FSnapshot& Snapshot);
private:
    FGuid Epoch;
    uint64 Sequence=0;
    FString View;
};
}
