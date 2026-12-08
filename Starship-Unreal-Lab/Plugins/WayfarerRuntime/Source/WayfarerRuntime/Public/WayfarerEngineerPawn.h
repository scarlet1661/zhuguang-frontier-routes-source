#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WayfarerEngineer.h"
#include "WayfarerRobotPresentation.h"
#include "WayfarerBenchMotion.h"
#include "WayfarerRobotGround.h"
#include "WayfarerEngineerPawn.generated.h"
class UCapsuleComponent;
class UStaticMeshComponent;
class USkeletalMeshComponent;
class USkeletalMesh;
class UAnimSequence;
class UPoseableMeshComponent;
class AWayfarerGameRuntime;
// Transient presentation only: never serialized as work progress or attendance.
struct FWayfarerEngineerPose
{
    FName Clip=TEXT("idle");
    double Seconds=0,SpeedCmS=0,PlayRate=1;
    bool Frozen=true;
};
UCLASS()
class WAYFARERRUNTIME_API AWayfarerEngineerPawn : public AActor
{
    GENERATED_BODY()
public:
    AWayfarerEngineerPawn();
    UPROPERTY() TObjectPtr<UCapsuleComponent> Capsule;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Placeholder;
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
    UPROPERTY() TObjectPtr<UPoseableMeshComponent> RobotBody;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> PlaceholderParts;
    UPROPERTY() TObjectPtr<UAnimSequence> IdleClip;
    UPROPERTY() TObjectPtr<UAnimSequence> WalkClip;
    UPROPERTY() TObjectPtr<UAnimSequence> WaitClip;
    UPROPERTY() TObjectPtr<AWayfarerGameRuntime> Runtime;
    bool Initialize(AWayfarerGameRuntime* OwnerRuntime);
    // Call before Initialize, in the upright ship-local interior reference frame.
    // Supplies navigation only, never work attendance or a repair contact animation.
    bool ConfigureCabin(const FVector& HomeFeet,const FBox& WalkArea,const FBox& SurfaceArea);
    void RebaseCabinHeight(double DeltaCm);
    bool AdvanceTransit(float Delta,const FVector& FeetTarget);
    void Advance(float Delta);
    FVector Feet() const {return GetActorLocation()-FVector(0,0,89);}
    bool Blocked=false, Yielding=false;
    double Travelled=0;
    WFEngineer::FAttendance Attendance;
    FString Target;
    // Uses the same swept mover for idle/working/yield routes and CPU route audits.
    bool RequestWalk(const FVector& FeetTarget);
    bool AdvanceWalk(float Delta,double FinalToleranceCm=4.);
    bool AtGoal() const;
    // Exercises use the real mover and station sightline without ticking a campaign job.
    bool AdvanceToDriveConsole(float Delta,bool Returning,bool Authorized);
    // Ship-local physical work pose. The caller retains ownership of jobs,
    // authorization, completion and persistence; this only moves the robot.
    bool AdvanceAtService(float Delta,const FVector& ServiceFeet,const FVector& Contact,double FacingYaw,bool Returning,bool Authorized,const TCHAR* StationId=TEXT("engineering"));
    bool Supported(const FVector& FeetTarget,FVector& Center,bool Planning=false) const;
    const FWayfarerEngineerPose& Presentation() const {return Pose;}
    // Explicit accepted-asset installation hook. Missing/invalid clips retain
    // the current representation; this never changes the collision capsule.
    bool SetVisual(USkeletalMesh* Mesh,UAnimSequence* Idle,UAnimSequence* Walk,UAnimSequence* Wait);
    void FreezePresentation();
    WFRobot::FRequest RobotRequest() const;
    bool EnableRobotSupport(bool RequireFoldClearance=false);
    bool EnableRobotCandidate(USkeletalMesh* Mesh);
    bool HasEngineerRobot() const;
    const WFRobot::FPose& RobotPose() const {return RobotState.Pose();}
    const WFRobot::FBenchMotion& WorkPose() const {return Bench;}
    double ExtendedProbeError() const;
    FTransform RobotGroundTransform() const;
    FVector StandbyFeet() const;
    mutable FString RobotBlockReason;
private:
    WFRobot::FState RobotState;
    WFRobot::FBenchMotion Bench;
    void UpdateRobotShape(float Delta);
    void ApplyRobotPose();
    TSharedPtr<WFRobotGround::FSurface> RobotGround;
    FVector RobotHome=FVector::ZeroVector;
    double RobotSteer[4]={};
    FWayfarerEngineerPose Pose;
    void UpdatePresentation(float Delta,const FVector& From);
    void ApplyPresentation();
    TArray<FVector> Route;
    FVector Goal=FVector::ZeroVector, WorkPoint=FVector::ZeroVector;
    FString PlannedTarget;
    double WorkClock=0, StatusClock=0, RepathClock=0, YieldClock=0;
    bool Spawned=false,CabinConfigured=false;
    FVector CabinHome=FVector(200,-80,0);
    FBox WalkArea=FBox(FVector(-920,-200,-25),FVector(650,200,35));
    FBox SurfaceArea=FBox(FVector(-1000,-240,-5),FVector(700,240,25));
    FCollisionQueryParams Query(bool Planning) const;
    bool Clear(const FVector& A,const FVector& B,bool Planning) const;
    bool RobotRouteSupported(const FVector& A,const FVector& B) const;
    bool WorkGoal(const FString& Id,FVector& FeetTarget) const;
    bool CanWork() const;
    void YieldToPlayer(float Delta);
};
