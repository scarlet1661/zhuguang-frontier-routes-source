#pragma once
#include "CoreMinimal.h"

// Simulation metres, Y up. This describes the ship reference point, not its
// hull clearance. The caller must provide a swept, whole-ship clearance policy.
// No production port enables this until its pad/collision contract is accepted.
struct FWayfarerSurfaceProfile
{
    FString Port;
    float Height=120.f, GateDistance=300.f;
    float ClimbSpeed=12.f, AlignSpeed=20.f, DescentSpeed=4.f;
    bool IsValid() const;
};
struct FWayfarerSurfaceStep
{
    bool Valid=false, Complete=false;
    FVector3f Position=FVector3f::ZeroVector;
    FString Phase;
    float Speed=0;
};
namespace WFSurface
{
WAYFARERRUNTIME_API FWayfarerSurfaceProfile AgriculturalProfile();
WAYFARERRUNTIME_API FWayfarerSurfaceProfile MiningProfile();
WAYFARERRUNTIME_API FVector3f Gate(const FWayfarerSurfaceProfile& Profile,FVector3f Pad);
WAYFARERRUNTIME_API bool InFunnel(const FWayfarerSurfaceProfile& Profile,FVector3f Pad,FVector3f Position);
// Each leg has a unique geometric segment. Resume derives its leg from the
// persisted position and origin/destination; never from an unsaved timer.
WAYFARERRUNTIME_API FWayfarerSurfaceStep Step(const FWayfarerSurfaceProfile& Profile,FVector3f Pad,FVector3f Position,bool Departing,float Delta,float SpeedLimit);
}
