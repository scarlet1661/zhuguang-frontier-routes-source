#pragma once
#include "GameFramework/Actor.h"
#include "WayfarerPlanetSurface.h"
#include "WayfarerFlightSpace.h"
#include "WayfarerPlanetTerrain.generated.h"
class UProceduralMeshComponent;
class UMaterialInstanceDynamic;

// A bounded, camera-relative clip patch of an actual planetary surface. Distant
// curvature stays in WorldReference; this near surface writes real depth.
UCLASS()
class WAYFARERRUNTIME_API AWayfarerPlanetTerrain : public AActor
{
    GENERATED_BODY()
public:
    AWayfarerPlanetTerrain();
    void Apply(const WFFlightSpace::FSnapshot& Space,FQuat Attitude,double PadOffsetMetres);
    WFData::Map Inspect() const;
    FString RenderedBody() const;
    double BackgroundDepthCm() const;
private:
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Surface;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Material;
    WFPlanetSurface::FPatch Patch;
    FVector3d BuiltAt=FVector3d::ZeroVector;
    int32 Rebuilds=0;
    double BuiltPad=0;
    double HeightMetres=0;
};
