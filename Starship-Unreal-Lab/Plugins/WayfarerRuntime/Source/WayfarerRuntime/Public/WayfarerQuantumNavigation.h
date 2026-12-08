#pragma once
#include "WayfarerStellarTransit.h"

// Versioned rapid-departure route. Opt-in at a NEW departure; existing flights
// retain their original canonical path, timing and save identity.
namespace WFQuantumNavigation {
constexpr double LegRangeMetres=25.e9;
WAYFARERRUNTIME_API FVector3d DepartureGate(const FString& Origin);
WAYFARERRUNTIME_API bool AdmitEntry(const FString& Origin,FVector3d Entry,bool Manual=false);
WAYFARERRUNTIME_API WFTransit::FPlan Plan(const FString& Origin,const FString& Destination,FVector3d Entry,bool Manual=false);
WAYFARERRUNTIME_API bool MaterialPhase(const WFTransit::FPlan& P,double Elapsed);
WAYFARERRUNTIME_API bool InQuantum(const WFTransit::FPlan& P,const WFTransit::FState& S);
struct FMaterialSegment { FVector3d From,To; };
// Clip only canonical quantum motion; all manual/rejoin motion remains solid.
WAYFARERRUNTIME_API TArray<FMaterialSegment> MaterialSegments(const WFTransit::FPlan& P,const WFTransit::FState& From,const WFTransit::FState& To);
WAYFARERRUNTIME_API bool SafePoint(FVector3d Position,double HullRadius=20.);
WAYFARERRUNTIME_API bool SafeStop(const WFTransit::FPlan& P,double Elapsed,double HullRadius=20.);
WAYFARERRUNTIME_API double BrakeSeconds(const WFTransit::FPlan& P,double Elapsed,double Rate);
struct FLeg { int32 Index=-1,Count=0; double Progress=0,RemainingSeconds=0; };
WAYFARERRUNTIME_API FLeg Leg(const WFTransit::FPlan& P,double Elapsed);
}
