#pragma once
#include "CoreMinimal.h"

// MAIN165 prototype frame. Metres, Y-up, double precision. These are NOT the
// legacy FPlace.Position coordinates and must never be fed into its 18km box.
// Draft geometry/timing is not yet a persistent production navigation format.
namespace WFStellar
{
struct FBody {FString Id;FVector3d Center;double Radius=0;double Exclusion()const{return Radius+300000.;}};
struct FFrame
{
    FVector3d Origin=FVector3d::ZeroVector,Right=FVector3d::XAxisVector,Up=FVector3d::YAxisVector,Back=FVector3d::ZAxisVector;
    FVector3d ToSystem(FVector3d LocalMetres)const{return Origin+Right*LocalMetres.X+Up*LocalMetres.Y+Back*LocalMetres.Z;}
    FVector3d ToLocal(FVector3d SystemMetres)const{auto D=SystemMetres-Origin;return FVector3d(D.Dot(Right),D.Dot(Up),D.Dot(Back));}
};
struct FLocation {FString Id,Body;FFrame Frame;FVector3d QuantumGate;FString System=TEXT("home");};
struct FRoute
{
    FString Origin,Destination;int32 Revision=1;bool Valid=false;
    TArray<FVector3d> Points;double LengthMetres=0,ChargeSeconds=8,CruiseSeconds=0,ExitSeconds=4;
    double Duration()const{return ChargeSeconds+CruiseSeconds+ExitSeconds;}
};
WAYFARERRUNTIME_API const TArray<FBody>& Bodies();
WAYFARERRUNTIME_API const TArray<FLocation>& Locations();
WAYFARERRUNTIME_API const FLocation* Find(const FString& Id);
WAYFARERRUNTIME_API bool SegmentClear(FVector3d A,FVector3d B,const FString& System=TEXT("home"));
WAYFARERRUNTIME_API FRoute Plan(const FString& Origin,const FString& Destination,bool ShortCruise=false);
WAYFARERRUNTIME_API FVector3d Along(const FRoute& Route,double Fraction);
WAYFARERRUNTIME_API bool Validate(FString& Error);
}
