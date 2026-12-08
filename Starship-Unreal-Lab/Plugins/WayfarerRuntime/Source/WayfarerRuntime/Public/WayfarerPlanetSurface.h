#pragma once
#include "WayfarerStellar.h"

// MAIN428. Authoritative geometry is in double-precision system metres.
// Local mesh vertices are subtracted at their anchor before conversion to cm.
// No save writes, clock advancement, relocation of legacy ports or author edits.
namespace WFPlanetSurface
{
inline constexpr double TerrainDatumMetres=998.10;
struct FBody
{
    FString Id;
    FVector3d Center=FVector3d::ZeroVector;
    double RadiusMetres=0, AtmosphereMetres=0;
};
struct FColony
{
    FString Port, Body;
    WFStellar::FFrame Frame;
    // Actual landing-pad top is measured from the ship hull by the runtime.
    double PadOffsetMetres=-1.65;
};
struct FOrbit
{
    FString Port, Parent;
    FVector3d ParentCenter=FVector3d::ZeroVector;
    FVector3d EpochRadial=FVector3d::ZeroVector, Normal=FVector3d::ZeroVector;
    double RadiusMetres=0, ParentRadiusMetres=0;
};
struct FSample
{
    bool Valid=false;
    FString Body;
    FVector3d Point=FVector3d::ZeroVector, Up=FVector3d::ZeroVector;
    double AltitudeMetres=0;
};
struct FPatch
{
    bool Valid=false;
    FString Body;
    WFStellar::FFrame Anchor;
    TArray<FVector3d> VerticesMetres, Normals;
    TArray<int32> Triangles;
    double RadiusMetres=0;
};
WAYFARERRUNTIME_API const TArray<FBody>& Bodies();
WAYFARERRUNTIME_API const FBody* Find(const FString& Id);
WAYFARERRUNTIME_API TArray<FColony> Colonies(double PadOffsetMetres=-1.65);
WAYFARERRUNTIME_API TArray<FOrbit> StationOrbits();
// Fixed epoch remains the production location. This samples an orbital phase,
// not elapsed game time; persistent moving stations require a separate clock.
WAYFARERRUNTIME_API FVector3d OrbitAt(const FOrbit& Orbit,double Radians);
WAYFARERRUNTIME_API FSample Sample(const FBody& Body,FVector3d SystemMetres,double PadOffsetMetres=-1.65);
WAYFARERRUNTIME_API bool ClearSegment(FVector3d From,FVector3d To,double HullRadiusMetres=0);
WAYFARERRUNTIME_API double VisibleRadius(const FBody& Body,double AltitudeMetres);
WAYFARERRUNTIME_API FPatch BuildPatch(const FBody& Body,FVector3d SystemMetres,double RadiusMetres=64000.,double PadOffsetMetres=-1.65,int32 Segments=128);
WAYFARERRUNTIME_API FVector3d ToShipCm(const WFStellar::FFrame& Frame,FQuat Attitude,FVector3d Ship,FVector3d Point);
}
