// MAIN176 fixture-only overlay. Runner copies this into a new full-game host.
// Never compiled or installed into the live project by this tool.
#include "WayfarerHavenIntegration176.h"
#include "WayfarerGameRuntime.h"
#include "WayfarerWorld.h"
#include "WayfarerMechanisms.h"
#include "WayfarerCargoPresentation.h"
#include "Components/StaticMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshSocket.h"
#include "Engine/OverlapResult.h"
#include "PhysicsEngine/BodySetup.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Materials/Material.h"
using namespace WFData;
namespace {
struct FPart { UStaticMeshComponent* Visual=nullptr; UStaticMeshComponent* Contact=nullptr; FVector Pivot; };
TArray<FPart> Parts;
TArray<UWidgetComponent*> Signs;
TArray<TWeakObjectPtr<USceneComponent>> OriginalComponents;
TMap<UStaticMeshComponent*,UStaticMesh*> OriginalMeshes;
List Checks,Transitions,Failures,ProbeFailures;
TSet<FString> Contexts,Docks,CargoPhases;
TSet<int> Extensions;
TSet<FString> MechanismPoses;
int MechanismSamples=0,MovingPrimitives=0;
bool Passed=true,Flags=true,Pose=true,Clear=true;
int Samples=0,Queries=0,ActiveSamples=0,InactiveSamples=0,LoadedSamples=0,MovingCargo=0,PositiveQueries=0,NegativeQueries=0;
FString PreviousContext;
FBox Hull(ForceInit);
FVector PreviousHull; FQuat PreviousRotation; bool PreviousActive=false;
FVector Vec(const List& A0){return FVector(A0[0]->AsNumber(),A0[1]->AsNumber(),A0[2]->AsNumber());}
bool Check(const FString& Name,bool Ok){Checks.Add(V(Make({{"name",Name},{"pass",Ok}})).Data);Passed&=Ok;UE_LOG(LogTemp,Display,TEXT("WAYFARER_HAVEN176 %s %s"),*Name,Ok?TEXT("PASS"):TEXT("FAIL"));return Ok;}
bool IsCandidate(UPrimitiveComponent* C){for(const auto& P:Parts)if(P.Contact==C)return true;return false;}
bool OverlapClear(UWorld* W,const FVector& Center,const FVector& Extent,const FQuat& Rotation,const FString& Phase){
 TArray<FOverlapResult> Hits;W->OverlapMultiByObjectType(Hits,Center,Rotation,FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects),FCollisionShape::MakeBox(Extent));++Queries;
 bool Ok=true;for(const auto& H:Hits)if(IsCandidate(H.GetComponent())){Ok=false;if(Failures.Num()<16)Failures.Add(V(Make({{"phase",Phase},{"component",H.GetComponent()->GetName()},{"center",Array({Center.X,Center.Y,Center.Z})}})).Data);}return Ok;
}
bool Probe(UWorld* W,const FPart& P,bool Active){
 const auto BS=P.Contact->GetStaticMesh()->GetBodySetup();if(!BS)return false;
 FVector Center=FVector::ZeroVector;double Length=0;FTransform Local;
 if(!BS->AggGeom.BoxElems.IsEmpty()){const auto& Box=BS->AggGeom.BoxElems[0];Local=Box.GetTransform();Length=Box.Z*.5+2;}
 else if(!BS->AggGeom.ConvexElems.IsEmpty()){
  const auto& Convex=BS->AggGeom.ConvexElems[0];if(Convex.VertexData.IsEmpty())return false;Local=Convex.GetTransform();
  for(auto V0:Convex.VertexData)Center+=V0;Center/=Convex.VertexData.Num();
  for(auto V0:Convex.VertexData)Length=FMath::Max(Length,FMath::Abs(V0.Z-Center.Z)+2);
 }else return false;
 auto T=Local*P.Contact->GetComponentTransform();
 auto A0=T.TransformPosition(Center-FVector(0,0,Length)),B0=T.TransformPosition(Center+FVector(0,0,Length));
 TArray<FHitResult> Hits;W->LineTraceMultiByObjectType(Hits,A0,B0,FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects));
 bool Hit=false;for(const auto& H:Hits)Hit|=H.GetComponent()==P.Contact;
 if(Active)++PositiveQueries;else ++NegativeQueries;
 if(Hit!=Active&&ProbeFailures.Num()<16)ProbeFailures.Add(V(Make({{"component",P.Contact->GetName()},{"expected",Active},{"hit",Hit}})).Data);
 return Hit==Active;
}
bool ContextCheck(AWayfarerWorld& Station,bool ProbeBodies){
 auto A0=Station.AuditStellarContext();const bool Active=!B(A0,"enabled")||S(A0,"context")==TEXT("haven");
 bool Ok=B(A0,"passed");auto Root=Station.Resolve(TEXT("world/haven"));
 for(auto& P:Parts){
  Ok&=P.Visual->IsVisible()==Active&&P.Visual->bHiddenInGame==!Active&&P.Visual->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
  Ok&=!P.Contact->IsVisible()&&P.Contact->bHiddenInGame&&P.Contact->GetCollisionEnabled()==(Active?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
  Pose&=P.Visual->GetRelativeLocation().Equals(P.Pivot,.001)&&P.Contact->GetComponentTransform().Equals(P.Visual->GetComponentTransform(),.001)&&P.Visual->GetAttachParent()==Root;
  if(ProbeBodies)Ok&=Probe(Station.GetWorld(),P,Active);
 }
 for(auto Sign:Signs)Ok&=Sign->IsVisible()==Active&&Sign->bHiddenInGame==!Active&&Sign->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
 return Ok;
}
}
bool WFHaven176::Install(AWayfarerWorld& Station)
{
 if(!IsRunningCommandlet()||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))||!FParse::Param(FCommandLine::Get(),TEXT("Haven176")))return false;
 if(!Parts.IsEmpty())return Parts.Num()==21;
 auto Root=Station.Resolve(TEXT("world/haven"));if(!Root)return false;
 TArray<USceneComponent*> Old;Root->GetChildrenComponents(true,Old);
 for(auto C:Old){OriginalComponents.Add(C);if(auto Mesh=Cast<UStaticMeshComponent>(C))OriginalMeshes.Add(Mesh,Mesh->GetStaticMesh());}
 FString Raw;if(!FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectDir()/TEXT("Input/haven-plan.json"))))return false;auto Plan=Parse(Raw);if(!Plan||A(Plan,"parts").Num()!=21)return false;
 int Boxes=0,Convexes=0;
 for(auto Item:A(Plan,"parts")){
  auto Spec=Item->AsObject();auto Id=S(Spec,"id");FPart P;P.Pivot=Vec(A(Spec,"pivotUeCm"));
  for(int Mode=0;Mode<2;Mode++){
   const FString Name=Id+(Mode?TEXT("_Contact"):TEXT("_LOD0"));
   const FString Path=FString(TEXT("/Game/Wayfarer/Runtime/Haven175/"))+(Mode?TEXT("Collision/"):TEXT("Meshes/"))+Name+TEXT(".")+Name;
   auto Mesh=LoadObject<UStaticMesh>(nullptr,*Path);if(!Mesh)return false;
   auto C=NewObject<UStaticMeshComponent>(&Station,*Name);C->ComponentTags.Add(TEXT("Haven176Candidate"));Station.AddInstanceComponent(C);C->SetupAttachment(Root);C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Mesh);C->SetRelativeLocation(P.Pivot);
   C->SetGenerateOverlapEvents(false);C->SetCanEverAffectNavigation(false);C->SetCollisionObjectType(ECC_WorldStatic);C->SetCollisionResponseToAllChannels(ECR_Block);
   C->SetVisibility(!Mode);C->SetHiddenInGame(Mode!=0);C->SetCollisionEnabled(Mode?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);C->RegisterComponent();
   if(Mode){P.Contact=C;const auto BS=Mesh->GetBodySetup();if(!BS)return false;Boxes+=BS->AggGeom.BoxElems.Num();Convexes+=BS->AggGeom.ConvexElems.Num();}
   else {P.Visual=C;auto BS=Mesh->GetBodySetup();if(BS&&BS->AggGeom.GetElementCount()!=0)return false;}
  }
  Parts.Add(P);
 }
 for(const auto& P:Parts)if(P.Visual->GetStaticMesh()->GetName()==TEXT("SM_AGP006_Haven_Berth07Marker_LOD0")){
  for(const auto Socket:{TEXT("Berth07Board_PosY"),TEXT("Berth07Board_NegY")}){
   if(!P.Visual->DoesSocketExist(Socket))return false;
   auto W=NewObject<UWidgetComponent>(&Station);W->ComponentTags.Add(TEXT("Haven176Candidate"));Station.AddInstanceComponent(W);W->SetupAttachment(P.Visual,Socket);W->SetMobility(EComponentMobility::Movable);
   W->SetWidgetSpace(EWidgetSpace::World);W->SetBlendMode(EWidgetBlendMode::Masked);W->SetTwoSided(false);W->SetManuallyRedraw(true);W->SetDrawSize({2048,288});W->SetRelativeScale3D(FVector(1770./2048.));
   W->SetCollisionEnabled(ECollisionEnabled::NoCollision);W->SetGenerateOverlapEvents(false);W->SetCanEverAffectNavigation(false);W->SetCastShadow(false);W->SetWindowFocusable(false);W->RegisterComponent();Signs.Add(W);
  }
 }
 Check(TEXT("21 additive visible parts and independent 480 boxes / 57 convexes under original haven root"),Parts.Num()==21&&Boxes==480&&Convexes==57&&Signs.Num()==2);
 // Protect the entire original hangar, warehouse and moving-assembly reserve.
 const FBox Reserve(FVector(-4885,-2900,-1200),FVector(8100,13190.8,2848.19));
 Check(TEXT("original assembly reserve has no new world collision overlap"),OverlapClear(Station.GetWorld(),Root->GetComponentTransform().TransformPosition(Reserve.GetCenter()),Reserve.GetExtent(),Root->GetComponentQuat(),TEXT("original-assembly")));
 return Passed;
}
void WFHaven176::Observe(AWayfarerGameRuntime& R)
{
 if(!R.Game||!R.Stations||!R.Ship||Parts.Num()!=21)return;
 ++Samples;auto A0=R.Stations->AuditStellarContext();const auto Context=S(A0,"context");const bool Active=!B(A0,"enabled")||Context==TEXT("haven");
 Contexts.Add(Context);if(!R.Game->Flight.State.Dock.IsEmpty())Docks.Add(R.Game->Flight.State.Dock);
 Extensions.Add(FMath::RoundToInt(R.Ship->GetExtension()*20));CargoPhases.Add(R.Game->Session.Stage());
 if(R.Game->Cargo.Busy())++MovingCargo;if(R.Cargo&&R.Cargo->CollisionCount()>0)++LoadedSamples;
 if(Active)++ActiveSamples;else ++InactiveSamples;
 const FString Key=(B(A0,"enabled")?TEXT("local:"):TEXT("legacy:"))+Context;
 const bool Changed=PreviousContext!=Key;Flags&=ContextCheck(*R.Stations,Changed);
 if(Changed){Transitions.Add(V(Make({{"context",Key},{"sample",Samples},{"active",Active}})).Data);PreviousContext=Key;}
 if(!Hull.IsValid){const auto H=R.Stations->AuditSurfacePort();Hull=FBox(Vec(A(H,"hullMinCm")),Vec(A(H,"hullMaxCm")));}
 if(Active){
  Clear&=OverlapClear(R.GetWorld(),Hull.GetCenter(),Hull.GetExtent(),FQuat::Identity,TEXT("mounted-hull"));
  if(R.Game->Flight.State.Dock==TEXT("haven")){
   const auto& C=R.Cargo->Model;
   const FString PoseKey=FString::Printf(TEXT("%d/%d/%d/%d/%d/%d"),FMath::RoundToInt(R.Ship->GetExtension()*20),FMath::RoundToInt(C.LiftHeight*10),FMath::RoundToInt(C.GateHeight*10),FMath::RoundToInt(C.EntryOpening*10),FMath::RoundToInt(C.CarrierPosition.X*2),FMath::RoundToInt(C.CarrierPosition.Z*2));
   if(!MechanismPoses.Contains(PoseKey)){
    MechanismPoses.Add(PoseKey);FBox Moving(ForceInit);int Count=0;
    TArray<USceneComponent*> Components;R.Ship->GetRootComponent()->GetChildrenComponents(true,Components);
    TArray<USceneComponent*> CargoComponents;R.Cargo->GetRootComponent()->GetChildrenComponents(true,CargoComponents);Components.Append(CargoComponents);
    for(auto C0:Components)if(auto P=Cast<UPrimitiveComponent>(C0))if(P->IsRegistered()&&P->GetCollisionEnabled()!=ECollisionEnabled::NoCollision){Moving+=P->Bounds.GetBox();++Count;}
    if(Moving.IsValid){Clear&=OverlapClear(R.GetWorld(),Moving.GetCenter(),Moving.GetExtent(),FQuat::Identity,TEXT("actual-haven-ship-stairs-cargo-envelope"));++MechanismSamples;MovingPrimitives=FMath::Max(MovingPrimitives,Count);}
   }
  }
  // Inverse reference-frame motion: express the previous hull in today's
  // station frame. Sweep only equal-attitude translation; rotated steps are
  // sampled overlaps, not a claim of continuous angular CCD.
  auto Root=R.Stations->Resolve(TEXT("world/haven"));auto T=Root->GetComponentTransform();
  if(PreviousActive&&T.GetRotation().Equals(PreviousRotation,1.e-6)){
   auto Start=T.TransformPosition(PreviousHull);TArray<FHitResult> Hits;
   R.GetWorld()->SweepMultiByObjectType(Hits,Start,Hull.GetCenter(),FQuat::Identity,FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects),FCollisionShape::MakeBox(Hull.GetExtent()));++Queries;
   for(const auto& H:Hits)if(IsCandidate(H.GetComponent())){Clear=false;if(Failures.Num()<16)Failures.Add(V(Make({{"phase","translation-sweep"},{"component",H.GetComponent()->GetName()}})).Data);}
  }
  PreviousHull=T.InverseTransformPosition(Hull.GetCenter());PreviousRotation=T.GetRotation();
 }
 PreviousActive=Active;
}
bool WFHaven176::Finish(AWayfarerGameRuntime& R)
{
 const auto Initial=R.Stations->AuditStellarContext();bool Toggle=true;
 bool NavigationGuards=true;
 for(const auto& P:Parts){
  const auto BS=P.Contact->GetStaticMesh()->GetBodySetup();FVector Point=FVector::ZeroVector;
  if(!BS->AggGeom.BoxElems.IsEmpty())Point=BS->AggGeom.BoxElems[0].Center;
  else {const auto& C=BS->AggGeom.ConvexElems[0];for(auto V0:C.VertexData)Point+=V0;Point=C.GetTransform().TransformPosition(Point/C.VertexData.Num());}
  const auto Local=P.Pivot+Point;
  FWayfarerFlightSnapshot At;At.Dock=TEXT("");At.SceneContext=TEXT("haven");
  At.Position=FWayfarerFlight::Port(TEXT("haven"))+FVector3f(Local.Y,Local.Z,-Local.X)*.01f;
  NavigationGuards&=R.Stations->SetStellarContext(TEXT("haven"),true)&&!R.Stations->SurfaceClearance(At,At);
  NavigationGuards&=R.Stations->SetStellarContext(TEXT(""),true)&&R.Stations->SurfaceClearance(At,At);
 }
 Check(TEXT("existing whole-hull navigation guard blocks all 21 candidate contacts only in active haven context"),NavigationGuards);
 TArray<USceneComponent*> Current;R.Stations->Resolve(TEXT("world/haven"))->GetChildrenComponents(true,Current);int OriginalCount=0;for(auto C:Current)if(!C->ComponentHasTag(TEXT("Haven176Candidate")))++OriginalCount;
 bool OriginalOk=OriginalCount==OriginalComponents.Num();for(auto C:OriginalComponents)OriginalOk&=C.IsValid()&&C->IsRegistered()&&Current.Contains(C.Get());
 for(auto& Entry:OriginalMeshes)OriginalOk&=Entry.Key->GetStaticMesh()==Entry.Value;
 Check(TEXT("every original haven component and mesh survives additive integration"),OriginalOk&&OriginalCount>100);
 for(const FString Id:{FString(TEXT("haven")),FString(TEXT("relay")),FString(TEXT("meadow")),FString(TEXT("agri_surface")),FString(TEXT("mine_surface")),FString()}){
  Toggle&=R.Stations->SetStellarContext(Id,true)&&ContextCheck(*R.Stations,true);
 }
 Toggle&=R.Stations->SetStellarContext(S(Initial,"context"),B(Initial,"enabled"))&&ContextCheck(*R.Stations,true);
 Check(TEXT("five places and deep space disable hidden candidate physics with positive and negative world probes"),Toggle&&PositiveQueries>=21&&NegativeQueries>=105);
 Check(TEXT("candidate frame and flags remain correct across actual freight navigation"),Flags&&Pose&&Samples>10000&&ActiveSamples>100&&InactiveSamples>100);
 Check(TEXT("mounted whole-ship hull avoids candidate during actual route motion"),Clear&&Failures.IsEmpty());
 Check(TEXT("real retraction and deployment cover all 21 extension bins"),Extensions.Num()==21);
 Check(TEXT("actual routes visit haven relay agricultural and mining ports"),Docks.Contains(TEXT("haven"))&&Docks.Contains(TEXT("relay"))&&Docks.Contains(TEXT("agri_surface"))&&Docks.Contains(TEXT("mine_surface")));
 Check(TEXT("load and unload presentation ran with physical cargo"),MovingCargo>100&&LoadedSamples>100&&CargoPhases.Contains(TEXT("settled")));
 Check(TEXT("actual haven ship stair lift and cargo bounds remain clear through sampled mechanism poses"),MechanismSamples>20&&MovingPrimitives>20&&Clear);
 List Bins;for(int I=0;I<21;I++)if(Extensions.Contains(I))Bins.Add(V(I).Data);
 auto Report=Make({{"task","MAIN176"},{"passed",Passed},{"checks",Checks},{"transitions",Transitions},{"samples",Samples},{"activeSamples",ActiveSamples},{"inactiveSamples",InactiveSamples},{"queries",Queries},{"positiveWorldProbes",PositiveQueries},{"negativeWorldProbes",NegativeQueries},{"extensionBins",Bins},{"cargoBusySamples",MovingCargo},{"physicalCargoSamples",LoadedSamples},{"mechanismEnvelopeSamples",MechanismSamples},{"movingPrimitives",MovingPrimitives},{"collisionFailures",Failures},{"gpuVerified",false},{"glyphPixelsVerified",false},{"continuousAngularCCDVerified",false},{"personalSaveAccessed",false},{"installed",false}});
 FFileHelper::SaveStringToFile(Json(Report),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/haven-integration-verification.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed;
}
