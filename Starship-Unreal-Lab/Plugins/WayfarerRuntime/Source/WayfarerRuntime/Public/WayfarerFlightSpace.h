#pragma once
#include "CoreMinimal.h"
#include "WayfarerData.h"
#include "WayfarerTransitPresentation.h"

class FWayfarerGameplay;
class AWayfarerGameRuntime;

// Presentation only: double-precision system metres -> ship-relative UE cm.
// Never feeds navigation/collision, creates a clock, or writes a save record.
namespace WFFlightSpace
{
inline constexpr double AgriAtmosphereHeightKm=60., AgriRayleighScaleHeightKm=8.;
struct FBody
{
    FString Id;
    FVector3d CenterFromShipCm=FVector3d::ZeroVector;
    double RadiusCm=0,AltitudeAboveReferenceRadiusMetres=0;
};
struct FReference
{
    FString Id,Port;
    FVector3d SystemMetres=FVector3d::ZeroVector,FromShipCm=FVector3d::ZeroVector;
};
struct FSnapshot
{
    bool Valid=false,Frozen=true;
    // Certified rapid-route matter phase, presentation only; never a collision/save gate.
    bool QuantumPassesMatter=false;
    FString FrameId,LocalContext,UnavailableReason;
    FVector3d ShipSystemMetres=FVector3d::ZeroVector;
    // Negative means legacy navigation does not expose an authoritative speed.
    double MotionSpeedMps=-1.;
    struct FLaneLight { int32 Slot; bool PortSide; FVector3d FromShipCm; };
    TArray<FLaneLight> LaneLights;
    static constexpr int LaneSlots=9*4;
    TArray<FBody> Bodies;
    // Candidate fixed route-side placements. No actors/collision or render
    // admission until the delivered mesh and physical clearance are reviewed.
    TArray<FReference> References;
    WFTransitPresentation::FSnapshot Transit;
};
struct FCameraBody
{
    bool Valid=false;
    FVector3d CenterCm=FVector3d::ZeroVector,Direction=FVector3d::ZeroVector;
    double AngularRadiusRadians=0;
};
WAYFARERRUNTIME_API FSnapshot Read(const FWayfarerGameplay& Game);
// The eye is the actual UE camera position relative to the stationary ship.
// Subtract before any float conversion. View rotation belongs to the renderer.
WAYFARERRUNTIME_API FCameraBody AtCamera(const FBody& Body,FVector3d EyeCm);
WAYFARERRUNTIME_API WFData::Map Audit(AWayfarerGameRuntime& Runtime);
}
