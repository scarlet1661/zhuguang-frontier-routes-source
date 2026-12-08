#pragma once
#include "WayfarerQuantum.h"
namespace WFFlightPath {struct FPath;}
namespace WFSmoothFlight {struct FControl;}

// Joins a cleared local departure gate to the destination's local approach.
// This is not docking and owns no economy or scene actors.
namespace WFTransit
{
struct FPlan
{
    WFStellar::FRoute Route;
    FVector3d Entry=FVector3d::ZeroVector,Exit=FVector3d::ZeroVector;
    double EscapeSeconds=0,ApproachSeconds=0;
    bool Valid=false,ManualEntry=false,ShortCruise=false,RapidQuantum=false;
    TOptional<FVector3d> ReturnStart;
    TSharedPtr<WFFlightPath::FPath> Smooth;
    double Duration()const{return EscapeSeconds+Route.Duration()+ApproachSeconds;}
};
struct FState {
    double Elapsed=0;bool Running=true;
    // Sublight manual displacement is independent of progress along the route.
    FVector3d Offset=FVector3d::ZeroVector;
    double Yaw=0,Pitch=0,Speed=0;
    TSharedPtr<WFSmoothFlight::FControl> Smooth;
};
struct FStep {bool Valid=false,JustCompleted=false,Blocked=false;double Consumed=0;FState State;};
WAYFARERRUNTIME_API FPlan Plan(const FString& Origin,const FString& Destination,FVector3d LocalEntry,bool ManualEntry=false,bool ShortCruise=false);
WAYFARERRUNTIME_API bool Valid(const FPlan& Plan,const FState& State);
WAYFARERRUNTIME_API FPlan ReturnPlan(const FString& ApproachPort,const FString& NewPort,FVector3d Start);
WAYFARERRUNTIME_API FStep Advance(const FPlan& Plan,const FState& State,double Delta);
WAYFARERRUNTIME_API FStep Pilot(const FPlan& Plan,const FState& State,double Delta,FVector3f Input,bool AtHelm,double SpeedLimit,float Vertical=0);
WAYFARERRUNTIME_API FVector3d Position(const FPlan& Plan,const FState& State);
WAYFARERRUNTIME_API FString Phase(const FPlan& Plan,const FState& State);
WAYFARERRUNTIME_API FString Context(const FPlan& Plan,const FState& State);
WAYFARERRUNTIME_API WFData::Map Record(const FPlan& Plan,const FState& State);
WAYFARERRUNTIME_API bool Restore(const WFData::Map& Data,FPlan& Plan,FState& State);
}
