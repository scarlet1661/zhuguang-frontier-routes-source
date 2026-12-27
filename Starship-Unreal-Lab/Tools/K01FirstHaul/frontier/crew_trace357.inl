// Observer build only. Passive trace after each accepted worker simulation tick.
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
namespace Watch356 {
using namespace WFData;
static List Samples;
static WFRobotGround::FSurface Deck;
static bool Built=false;
static int Lost=0;
List Drain(){
    const int Count=FMath::Min(80,Samples.Num());
    List Batch;if(Count){Batch.Append(Samples.GetData(),Count);Samples.RemoveAt(0,Count,EAllowShrinking::No);}
    return Batch;
}
int Missing(){return Lost;}
void Step(AWayfarerGameRuntime& R,float Dt){
    AWayfarerEngineerPawn* W=R.Engineer.Get();
    if(!W||!W->RobotBody||Dt<=0.||Dt>.1f)return;
    if(Samples.Num()>=16384){++Lost;return;}
    if(!Built)Built=Deck.Build(*R.GetWorld(),nullptr);
    const auto& Pose=W->RobotPose();const auto& Tool=W->WorkPose();
    auto* Body=W->RobotBody.Get();
    const FVector Feet=W->Feet();
    const double Face=W->GetActorRotation().Yaw;
    WFRobotGround::FSolution Floor;
    const bool Level=Built&&Deck.Solve(Feet,Face,Floor,Pose.SteerDegrees);
    const auto Actual=Body->GetComponentTransform();
    const auto* Mesh=Cast<USkeletalMesh>(Body->GetSkinnedAsset());
    const auto& Skeleton=Mesh->GetRefSkeleton();
    int Bone=Skeleton.FindBoneIndex(TEXT("arm_tool"));
    FTransform Rest=Skeleton.GetRefBonePose()[Bone];
    while((Bone=Skeleton.GetParentIndex(Bone))!=INDEX_NONE)Rest=Rest*Skeleton.GetRefBonePose()[Bone];
    const auto Arm=Body->GetBoneTransformByName(TEXT("arm_tool"),EBoneSpaces::ComponentSpace);
    const auto Probe=Actual.TransformPosition(Arm.TransformPosition(Rest.InverseTransformPosition(FVector(2.4763141,21.4750004,115.))));
    const auto Mast=Body->GetBoneTransformByName(TEXT("sensor_tilt"),EBoneSpaces::ComponentSpace);
    const auto Hull=R.Player->GetActorLocation();
    const auto Job=M(M(R.Game->Session.Data(),"engineer"),"job");
    const auto Book=WFEconomy::WatchBook(M(R.Game->Session.Data(),"economy"));
    Samples.Add(V(Make({{"dt",Dt},{"foot",Array({Feet.X,Feet.Y,Feet.Z})},{"yaw",Face},{"z",Actual.GetLocation().Z},
      {"tip",Array({Probe.X,Probe.Y,Probe.Z})},{"mast",Mast.GetLocation().Z},{"tilt",Mast.Rotator().Pitch},{"eye",Array({Mast.GetLocation().X,Mast.GetLocation().Y,Mast.GetLocation().Z})},
      {"rot",Mast.Rotator().Yaw},{"optical",Tool.Reading},{"toward",Tool.Reading?FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Actual.TransformVectorNoScale(-Mast.GetUnitAxis(EAxis::X)),(Tool.ReadTarget-Actual.TransformPosition(Mast.GetLocation())).GetSafeNormal()),-1.,1.))):-1.},
      {"w",Array({Pose.WheelRadians[0],Pose.WheelRadians[1],Pose.WheelRadians[2],Pose.WheelRadians[3]})},
      {"steer",Array({Pose.SteerDegrees[0],Pose.SteerDegrees[1],Pose.SteerDegrees[2],Pose.SteerDegrees[3]})},
      {"gap",Level?Floor.GapCm:-1.},{"support",Level?FVector::Dist(Floor.Visual.GetLocation(),Actual.GetLocation()):-1.},
      {"look",Tool.Observe},{"pan",Tool.Pan},{"work",Tool.Work},{"retract",Tool.Releasing},{"fold",Pose.Fold},
      {"invalid",Pose.InvalidMotion},{"pause",Pose.Frozen},{"visible",W->HasEngineerRobot()},
      {"at",W->Attendance.AtStation},{"yield",W->Yielding},{"blocked",W->Blocked},{"post",W->Target},
      {"avatar",Array({Hull.X,Hull.Y,Hull.Z})},{"walk",!R.Player->Seated&&!R.Player->External},
      {"phase",S(Job,"phase")},{"action",S(Job,"action")},{"held",B(Job,"held")},{"step",N(Job,"progress")},
      {"duty",I(Book,"assignment")},{"ticks",I(Book,"ticks")}})).Data);
}
}