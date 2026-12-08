#pragma once
#include "CoreMinimal.h"
#include "WayfarerStellar.h"

// MAIN261 candidate presentation only. No actors, collisions, travel or saves.
namespace WFWorldLayers
{
enum class ESurface : uint8 { Disabled, KeepPrevious, FarFill, LocalTerrain };
struct FReadiness
{
    FString ResourceKey;
    int32 ExpectedChunks=36,ReadyChunks=0;
    bool FarHeight=false,NearHeight=false,Ownership=false,RegionalColour=false,DepthCoverage=false;
};
struct FSurfaceInput
{
    FString RequestedKey,VisibleKey;
    bool Enabled=false,WantsLocal=false,Frozen=false,HasVisibleFrame=false;
    FReadiness Resources;
};
struct FSurfacePlan
{
    ESurface Mode=ESurface::Disabled;
    bool UseOwnershipMask=false,DrawLocalTerrain=false,MayReleasePrevious=false;
    FString Reason;
};
struct FSun
{
    bool Valid=false;
    FVector3d ToSunShip=FVector3d::ZeroVector,LightForwardShip=FVector3d::ZeroVector;
};
WAYFARERRUNTIME_API FSurfacePlan PlanSurface(const FSurfaceInput& Input);
// ShipRotation transforms ship-local to the existing location UE frame.
// Camera rotation is deliberately not an argument: free look cannot turn a sun.
WAYFARERRUNTIME_API FSun Sun(FVector3d StarSystemMetres,FVector3d ObserverSystemMetres,
                            const WFStellar::FFrame& Frame,const FQuat4d& ShipRotation);
}
