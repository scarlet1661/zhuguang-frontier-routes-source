#pragma once
#include "WayfarerRobotPresentation.h"
#include "WayfarerBenchMotion.h"
class UPoseableMeshComponent;
class AWayfarerGameRuntime;
class AWayfarerEngineerPawn;
namespace WFRobotVisual
{
    // Candidate-only reusable joint driver; never moves the pawn or writes saves.
    bool Apply(UPoseableMeshComponent& Mesh,const WFRobot::FPose& Pose,const WFRobot::FBenchMotion* Bench=nullptr);
    // Actual posed probe witness compared with the authored contact, in component centimetres.
    double ExtendedTipError(UPoseableMeshComponent& Mesh);
    WFData::Map Audit(AWayfarerGameRuntime& Runtime);
    // Conservative full ready/stowed envelope, including visible NoCollision
    // surfaces and current blocking actors. Missing cooked buffers reject.
    bool ClearFoldSpace(const AWayfarerEngineerPawn& Pawn,const FVector& Feet,FString& Reason);
    WFData::Map AuditDuty(AWayfarerGameRuntime& Runtime);
}
