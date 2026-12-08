#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerVesselInterior.h"
#include "WayfarerEngineerPawn.h"
#include "WayfarerRobotVisual.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerCharacter.h"
#include "WayfarerPackageAudit.h"
#include "Components/BoxComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkeletalMeshLODRenderData.h"
#include "StaticMeshResources.h"
#include "GameFramework/WorldSettings.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Misc/ScopeExit.h"
#include "Misc/FileHelper.h"
using namespace WFData;
namespace {
Map Read458(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return Parse(T);}
List Pt(const FVector& P){return Array({P.X,P.Y,P.Z});}
FVector Vec(const List& A){return FVector(A[0]->AsNumber(),A[1]->AsNumber(),A[2]->AsNumber());}
struct Triangle{FVector A,B,C;FBox Box;FString Name;};
bool Crossed(const FVector& P,const FVector& Q,const Triangle& T){
 const FVector D=Q-P,E1=T.B-T.A,E2=T.C-T.A,H=FVector::CrossProduct(D,E2);const double Det=FVector::DotProduct(E1,H);if(FMath::Abs(Det)<1e-10)return false;
 const double Inv=1/Det;const FVector S=P-T.A;const double U=Inv*FVector::DotProduct(S,H);if(U<0||U>1)return false;
 const FVector K=FVector::CrossProduct(S,E1);const double V0=Inv*FVector::DotProduct(D,K);if(V0<0||U+V0>1)return false;
 const double F=Inv*FVector::DotProduct(E2,K);return F>1.e-6&&F<.999999;
}
TArray<FVector> Skin(UPoseableMeshComponent& C){
 TArray<FVector3f> P;TArray<FMatrix44f> Matrices;C.GetCurrentRefToLocalMatrices(Matrices,0);
 const auto& L=Cast<USkeletalMesh>(C.GetSkinnedAsset())->GetResourceForRendering()->LODRenderData[0];
 USkinnedMeshComponent::ComputeSkinnedPositions(&C,P,Matrices,L,*C.GetSkinWeightBuffer(0));
 TArray<FVector> Out;Out.Reserve(P.Num());for(auto V0:P)Out.Add(C.GetComponentTransform().TransformPosition(FVector(V0)));return Out;
}
FVector Probe(UPoseableMeshComponent& C){
 const auto& R=Cast<USkeletalMesh>(C.GetSkinnedAsset())->GetRefSkeleton();int I=R.FindBoneIndex(TEXT("arm_tool"));FTransform Rest=R.GetRefBonePose()[I];
 while((I=R.GetParentIndex(I))!=INDEX_NONE)Rest=Rest*R.GetRefBonePose()[I];
 const auto Now=C.GetBoneTransformByName(TEXT("arm_tool"),EBoneSpaces::ComponentSpace);
 return C.GetComponentTransform().TransformPosition(Now.TransformPosition(Rest.InverseTransformPosition(FVector(2.4763141,21.4750004,115.))));
}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params){
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
 const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF458_OUT"));bool Passed=true;List Checks,Trace,Contacts,Sites;int Frames=0,Writes=0;FString Error;double MaxTipError=0;bool MoveWhileArm=false;
 auto Check=[&](const FString& N0,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",N0},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("SERVICE458 %s %s"),*N0,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
 auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN458"},{"passed",Passed},{"checks",Checks},{"trace",Trace},{"sites",Sites},{"movingVertexContacts",Contacts},{"frames",Frames},{"writes",Writes},{"maxLocalTipErrorCm",MaxTipError},{"error",Error},{"gpuVerified",false},{"mode","Transient C03 scene, installed robot pose and swept mover. Contact presentation only, no campaign work order or save mutation."}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
 auto IV=UWorld::InitializationValues().AllowAudioPlayback(false).RequiresHitProxies(false).CreatePhysicsScene(true).CreateNavigation(false).CreateAISystem(false).ShouldSimulatePhysics(true);
 auto W=UWorld::CreateWorld(EWorldType::Game,false,FName(TEXT("Vessel458Service")),nullptr,true,ERHIFeatureLevel::Num,&IV);if(!W)return 2;
 auto& Context=GEngine->CreateNewWorldContext(EWorldType::Game);Context.SetCurrentWorld(W);
 ON_SCOPE_EXIT{W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);W->DestroyWorld(false);GEngine->DestroyWorldContext(W);};
 WFVesselInterior::FScene Scene;if(!Check(TEXT("accepted C03 scene binds"),Scene.Build(*W,Read458(FPlatformMisc::GetEnvironmentVariable(TEXT("WF458_SCENE"))),Error)))return Finish();
 auto R=W->SpawnActor<AWayfarerGameRuntime>();R->SetActorTickEnabled(false);FWayfarerCargo Cargo;
 R->Game=MakeUnique<FWayfarerGameplay>(WFPackageAudit::SyntheticSeed(),Cargo,[&](const Map&){++Writes;return false;},[](int Lo,int){return Lo;});R->Game->Paused=false;
 const FString SaveBefore=Json(R->Game->Session.Data());
 R->Player=W->SpawnActor<AWayfarerCharacter>();R->Player->External=true;R->Player->SetActorTickEnabled(false);R->Player->SetActorLocation(FVector(3000,0,100));
 auto C=W->SpawnActor<AWayfarerEngineerPawn>();FTransform H;Scene.Marker(TEXT("robot_home"),H);
 C->ConfigureCabin(H.GetLocation(),FBox(FVector(-1450,-430,-40),FVector(420,290,25)),FBox(FVector(-1500,-470,-35),FVector(450,320,-20)));
 if(!Check(TEXT("installed robot initializes on actual C03 deck"),C->Initialize(R)&&C->HasEngineerRobot())){Error=C->RobotBlockReason;return Finish();}
 W->InitializeActorsForPlay(FURL());W->BeginPlay();W->GetWorldSettings()->NotifyBeginPlay();R->SetActorTickEnabled(false);R->Player->SetActorTickEnabled(false);R->Player->GetCharacterMovement()->SetComponentTickEnabled(false);
 TArray<Triangle> Near;TArray<UStaticMeshComponent*> Parts;Scene.Actor()->GetComponents(Parts);
 for(auto Comp:Parts){auto Mesh=Comp->GetStaticMesh();if(!Mesh)continue;const auto& L=Mesh->GetRenderData()->LODResources[0];const auto T=Comp->GetComponentTransform();
  for(int I=0;I+2<L.IndexBuffer.GetNumIndices();I+=3){Triangle V0;V0.A=T.TransformPosition(FVector(L.VertexBuffers.PositionVertexBuffer.VertexPosition(L.IndexBuffer.GetIndex(I))));V0.B=T.TransformPosition(FVector(L.VertexBuffers.PositionVertexBuffer.VertexPosition(L.IndexBuffer.GetIndex(I+1))));V0.C=T.TransformPosition(FVector(L.VertexBuffers.PositionVertexBuffer.VertexPosition(L.IndexBuffer.GetIndex(I+2))));V0.Box=FBox(ForceInit);V0.Box+=V0.A;V0.Box+=V0.B;V0.Box+=V0.C;V0.Name=Comp->GetName();if(V0.Box.Intersect(FBox(FVector(-910,180,-29),FVector(-275,300,160))))Near.Add(V0);}
 }
 Check(TEXT("native visible service surroundings available"),Near.Num()>0);
 const auto Input=Read458(FPlatformMisc::GetEnvironmentVariable(TEXT("WF458_SITES")));const auto SiteMap=M(Input,"sites");
 TArray<FVector> Previous;FString SiteId;FVector FeetTarget,Surface;double Facing=90;bool Sample=false;
 auto Step=[&](bool Returning,bool Authorized,int Count,float Dt=1.f/30.f){bool Ready=false;for(int I=0;I<Count;++I){
   const auto OldFeet=C->Feet();const bool ArmOut=C->WorkPose().Active;
   Ready=C->AdvanceAtService(Dt,FeetTarget,Surface,Facing,Returning,Authorized);++GFrameCounter;W->Tick(LEVELTICK_All,Dt);++Frames;
   MoveWhileArm|=ArmOut&&C->WorkPose().Active&&FVector::DistSquared(OldFeet,C->Feet())>.000001;
   if(Sample){const auto Verts=Skin(*C->RobotBody);if(Previous.Num()==Verts.Num())for(int K=0;K<Verts.Num();++K){const FVector A0=Previous[K],B0=Verts[K];if(A0.Equals(B0,.00001)||FMath::Min(A0.Z,B0.Z)<-29.9)continue;FBox Segment(ForceInit);Segment+=A0;Segment+=B0;for(const auto& Tri:Near)if(Tri.Box.Intersect(Segment)&&Crossed(A0,B0,Tri)&&Contacts.Num()<20)Contacts.Add(V(Make({{"site",SiteId},{"frame",Frames},{"component",Tri.Name},{"from",Pt(A0)},{"to",Pt(B0)}})).Data);}Previous=Verts;}
   if(Frames%5==0)Trace.Add(V(Make({{"site",SiteId},{"frame",Frames},{"feet",Pt(C->Feet())},{"yaw",C->GetActorRotation().Yaw},{"work",C->WorkPose().Work},{"observe",C->WorkPose().Observe},{"active",C->WorkPose().Active},{"releasing",C->WorkPose().Releasing},{"fold",C->RobotPose().Fold},{"blocked",C->Blocked},{"yielding",C->Yielding},{"ready",Ready},{"tip",Pt(Probe(*C->RobotBody))}})).Data);
  }return Ready;};
 for(const TCHAR* Id:{TEXT("cooling_a"),TEXT("cooling_b")}){
  SiteId=Id;const auto Site=SiteMap->GetObjectField(Id),Stand=M(Site,"stand"),Contact=M(Site,"contact");FeetTarget=Vec(A(Stand,"positionUECm"));Facing=N(Stand,"yawDeg");Surface=Vec(A(Contact,"pointUECm"));
  bool Arrived=false;for(int I=0;I<1500&&!Arrived;++I)Arrived=Step(false,false,1,.1f);
  if(!Check(SiteId+TEXT(" actual path reaches revised service stand"),Arrived&&FVector::Dist2D(C->Feet(),FeetTarget)<.05)){Error=C->RobotBlockReason;return Finish();}
  Sample=true;Previous=Skin(*C->RobotBody);Step(false,false,60);
  Check(SiteId+TEXT(" without material authorization arm stays retracted"),C->WorkPose().Work==0);
  if(SiteId==TEXT("cooling_a")){
   auto Ob=W->SpawnActor<AActor>();auto Box=NewObject<UBoxComponent>(Ob);Ob->AddInstanceComponent(Box);Ob->SetRootComponent(Box);Box->SetBoxExtent(FVector(4,4,4));Box->SetCollisionProfileName(TEXT("BlockAll"));Box->RegisterComponent();Box->SetWorldLocation(FMath::Lerp(FeetTarget+FVector(0,0,124),Surface,.5));
   Check(TEXT("new sightline obstacle prevents work authorization"),!Step(false,true,1)&&C->Blocked&&C->WorkPose().Work==0);Ob->Destroy();
   // The first blocked frame marks Blocked; withdrawal begins on the next tick.
   // Wait for actual withdrawal and reacquisition, not an assumed one-second delay.
   for(int I=0;I<150&&C->WorkPose().Active;++I)Step(false,false,1);
   bool Reacquired=false;for(int I=0;I<100&&!Reacquired;++I)Reacquired=Step(false,false,1);
   Check(TEXT("cleared contact obstruction returns to authorization wait"),Reacquired&&C->WorkPose().Work==0);
  }
  Step(false,true,30);const auto Partial=C->WorkPose();const auto Stopped=C->Feet();
  Check(SiteId+TEXT(" authorized probe begins smooth extension"),Partial.Work>0&&Partial.Work<1);
  R->Game->Paused=true;Step(false,true,15);Check(SiteId+TEXT(" pause freezes work and navigation"),C->WorkPose().Work==Partial.Work&&C->WorkPose().Observe==Partial.Observe&&C->Feet()==Stopped);R->Game->Paused=false;
  if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF458_RECOVERY_ONLY"))==TEXT("1")){Check(TEXT("targeted recovery grants no repair progress or save"),Writes==0&&SaveBefore==Json(R->Game->Session.Data()));C->Destroy();Scene.Clear();return Finish();}
  Step(false,true,100);const auto Tip=Probe(*C->RobotBody);const double TipError=C->ExtendedProbeError();MaxTipError=FMath::Max(MaxTipError,TipError);
  const double Gap=Surface.Y-Tip.Y;const auto Bounds=M(Contact,"panelBoundsUECm");const FVector Min=Vec(A(Bounds,"min")),Max=Vec(A(Bounds,"max"));
  Check(SiteId+TEXT(" native probe reaches panel without piercing"),C->WorkPose().Work>.999&&TipError<.02&&Gap>=.1&&Gap<=.3&&Tip.X>Min.X&&Tip.X<Max.X&&Tip.Z>Min.Z&&Tip.Z<Max.Z);
  Sites.Add(V(Make({{"id",SiteId},{"stand",Pt(C->Feet())},{"tip",Pt(Tip)},{"panelGapCm",Gap},{"localTipErrorCm",TipError}})).Data);
  if(SiteId==TEXT("cooling_a")){
   R->Player->External=false;R->Player->SetActorLocation(C->GetActorLocation()+FVector(100,0,0));const FVector Before=C->Feet();
   Step(false,true,1);Check(TEXT("player takeover starts retraction before moving"),C->WorkPose().Releasing&&C->Feet()==Before);
   for(int I=0;I<150&&C->WorkPose().Active;++I)Step(false,true,1);
   Check(TEXT("takeover finishes tool withdrawal at same stand"),!C->WorkPose().Active&&C->Feet()==Before);
   R->Player->External=true;R->Player->SetActorLocation(FVector(3000,0,100));
  }
  for(int I=0;I<150&&C->WorkPose().Active;++I)Step(true,false,1);
  Check(SiteId+TEXT(" departure retracts probe fully"),!C->WorkPose().Active);
  Sample=false;Previous.Empty();
  for(int I=0;I<1600;++I){Step(true,false,1,.1f);if(C->AtGoal()&&!C->Blocked&&FVector::Dist2D(C->Feet(),C->StandbyFeet())<.3)break;}
  Step(true,false,35,.1f);Check(SiteId+TEXT(" returns and folds at original berth"),C->RobotPose().Fold>.999&&FVector::Dist2D(C->Feet(),C->StandbyFeet())<.3);
 }
 Check(TEXT("work motion sampled native vertices do not cross cabin faces"),Contacts.IsEmpty());
 Check(TEXT("no movement before arm is retracted"),!MoveWhileArm);
 Check(TEXT("presentation grants no repair progress and never saves"),Writes==0&&SaveBefore==Json(R->Game->Session.Data())&&!C->Attendance.AtStation);
 C->Destroy();Scene.Clear();return Finish();
}
