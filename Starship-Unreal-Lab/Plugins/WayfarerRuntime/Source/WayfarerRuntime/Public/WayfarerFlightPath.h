#pragma once
#include "WayfarerStellarTransit.h"

// Candidate only. Does not reinterpret rules2 records or move scene actors.
// System metres, seconds, double precision. Curves share position/velocity/
// acceleration at cruise joins and stop smoothly at charge/exit boundaries.
namespace WFFlightPath {
struct FPiece {
    FVector3d Origin=FVector3d::ZeroVector;
    // Local offsets: never differentiate astronomical absolute coordinates.
    FVector3d P[6];
    double Begin=0,Seconds=0;
    FVector3d StartForward=FVector3d::XAxisVector,StartUp=FVector3d::YAxisVector;
};
struct FPath {
    bool Valid=false;
    int32 RecordRules=2;
    FString Rejection,SourceSignature;
    WFTransit::FPlan Legacy;
    TArray<FPiece> Pieces;
    double HullRadiusMetres=0,VelocityScale=0;
    int32 ClearanceLeaves=0;
};
struct FSample {
    bool Valid=false;
    FVector3d Position=FVector3d::ZeroVector,Velocity=FVector3d::ZeroVector,Acceleration=FVector3d::ZeroVector;
    FVector3d Forward=FVector3d::XAxisVector,Up=FVector3d::YAxisVector;
    FString Phase;
};
WAYFARERRUNTIME_API FPath Build(const WFTransit::FPlan& Legacy,double HullRadiusMetres);
WAYFARERRUNTIME_API FSample Sample(const FPath& Path,double Elapsed);
// Describes a candidate for independent replay, not a campaign save format.
WAYFARERRUNTIME_API WFData::Map Record(const FPath& Path);
WAYFARERRUNTIME_API bool Restore(const WFData::Map& Record,FPath& Out);
WAYFARERRUNTIME_API WFData::Map Audit();
}
