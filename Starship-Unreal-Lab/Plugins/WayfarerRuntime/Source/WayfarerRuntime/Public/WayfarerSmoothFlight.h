#pragma once
#include "WayfarerFlightPath.h"
class AWayfarerGameRuntime;

// MAIN256 candidate. Admission is explicit; rules2 is never converted on load.
namespace WFSmoothFlight {
enum class EMode : uint8 { Auto, BrakeRoute, Manual, BrakeManual, Rejoin, Resume, Finished };
struct FControl {
    EMode Mode=EMode::Auto;bool TargetAuto=false;
    double Age=0,Length=2,StartElapsed=0,StartRate=1,RouteRate=1;
    FVector3d Position=FVector3d::ZeroVector,Velocity=FVector3d::ZeroVector;
    FVector3d Forward=FVector3d::XAxisVector,Up=FVector3d::YAxisVector;
    FVector3d StartPosition=FVector3d::ZeroVector,StartVelocity=FVector3d::ZeroVector;
    FVector3d StartForward=FVector3d::XAxisVector,StartUp=FVector3d::YAxisVector,Goal=FVector3d::ZeroVector;
};
WAYFARERRUNTIME_API bool Enable(WFTransit::FPlan& P,WFTransit::FState& S,double HullRadiusMetres);
WAYFARERRUNTIME_API bool Valid(const WFTransit::FPlan& P,const WFTransit::FState& S);
WAYFARERRUNTIME_API WFTransit::FStep Step(const WFTransit::FPlan& P,const WFTransit::FState& S,double Delta,FVector3f Input,bool AtHelm,double Limit,float Vertical);
WAYFARERRUNTIME_API bool Request(const WFTransit::FPlan& P,WFTransit::FState& S,bool Auto);
WAYFARERRUNTIME_API void EmergencyStop(const WFTransit::FPlan& P,WFTransit::FState& S);
// Sublight controller handoff; keeps the same canonical route and validates the pose.
WAYFARERRUNTIME_API bool AdoptManual(const WFTransit::FPlan& P,WFTransit::FState& S,FVector Position,FVector Velocity,FQuat Rotation,double Elapsed);
WAYFARERRUNTIME_API FQuat Rotation(const WFTransit::FPlan& P,const WFTransit::FState& S,const FString& Context);
WAYFARERRUNTIME_API WFData::Map Record(const WFTransit::FPlan& P,const WFTransit::FState& S);
WAYFARERRUNTIME_API bool Restore(const WFData::Map& D,WFTransit::FPlan& P,WFTransit::FState& S);
WAYFARERRUNTIME_API double RemainingSeconds(const WFTransit::FPlan& P,const WFTransit::FState& S,double Limit);
WAYFARERRUNTIME_API FString Phase(const WFTransit::FPlan& P,const WFTransit::FState& S);
WAYFARERRUNTIME_API WFData::Map Audit(AWayfarerGameRuntime& Runtime);
}
