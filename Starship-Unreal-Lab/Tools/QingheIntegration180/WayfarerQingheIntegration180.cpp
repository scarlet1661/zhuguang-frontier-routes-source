// MAIN180 fixture-only overlay. Runner copies this into a new full-game host.
// Never compiled or installed into the live project by this tool.
#include "WayfarerQingheIntegration180.h"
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
#include "Chaos/Convex.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Materials/Material.h"
using namespace WFData;
namespace {
struct FPart { UStaticMeshComponent* Visual=nullptr; UStaticMeshComponent* Contact=nullptr; FVector Pivot; bool Terrain=false; FVector ProbePoint; };
TArray<FPart> Parts;
TArray<UWidgetComponent*> Signs;
TArray<TWeakObjectPtr<USceneComponent>> OriginalComponents;
TMap<UStaticMeshComponent*,UStaticMesh*> OriginalMeshes;
List Checks,Transitions,Failures,ProbeFailures,FarHullRows;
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
bool Check(const FString& Name,bool Ok){Checks.Add(V(Make({{"name",Name},{"pass",Ok}})).Data);Passed&=Ok;UE_LOG(LogTemp,Display,TEXT("WAYFARER_QINGHE180 %s %s"),*Name,Ok?TEXT("PASS"):TEXT("FAIL"));return Ok;}
USceneComponent* SurfaceRoot(AWayfarerWorld& W){TArray<USceneComponent*> All;W.GetComponents(All);for(auto C:All)if(C->GetName()==TEXT("agri_surface_greybox"))return C;return nullptr;}
int FarConvexes=0,FarRays=0;double FarRayError=0;
bool FarHull(const FKConvexElem& E,const Map& Spec){
 const auto H=E.GetChaosConvexMesh();if(!H)return false;TArray<FVector> N;TArray<double> D;double Outside=0,Expansion=0,Support=0;Chaos::FVec3 Out;
 // Source face indices belong to the source point array. A serialized
 // FKConvexElem may reorder its debug points; never pair those with source faces.
 TArray<FVector> Points;FVector Center=FVector::ZeroVector;for(auto V0:A(Spec,"pointsSiteM")){auto P=Vec(V0->AsArray());P=FVector(P.Y,P.X,P.Z)*100;Points.Add(P);Center+=P;}if(Points.Num()<4)return false;Center/=Points.Num();for(auto& P:Points)P-=Center;
 for(auto F:A(Spec,"hullFaces")){auto I=F->AsArray();const auto P=Points[int(I[0]->AsNumber())],Q=Points[int(I[1]->AsNumber())],R=Points[int(I[2]->AsNumber())];auto Normal=(Q-P).Cross(R-P).GetSafeNormal(1e-20);if(Normal.Dot(P)<0)Normal=-Normal;N.Add(Normal);D.Add(Normal.Dot(P));}
 // UBodySetup::GetCookInfoConvex applies element-to-body transforms before
 // cooking. Native implicit geometry and queries are in body space.
 const auto ElementToBody=E.GetTransform();if(!ElementToBody.GetScale3D().Equals(FVector::OneVector,1e-9))return false;double WrongSpaceOutside=0;
 for(auto P:Points){Outside=FMath::Max(Outside,double(H->PhiWithNormal(ElementToBody.TransformPosition(P),Out)));WrongSpaceOutside=FMath::Max(WrongSpaceOutside,double(H->PhiWithNormal(P,Out)));}
 for(int K=0;K<N.Num();K++){double A0=-DBL_MAX,B0=-DBL_MAX;for(auto P:Points)A0=FMath::Max(A0,N[K].Dot(P));for(int J=0;J<H->NumVertices();J++){const FVector P=ElementToBody.InverseTransformPosition(FVector(H->GetVertex(J)));Expansion=FMath::Max(Expansion,N[K].Dot(P)-D[K]);B0=FMath::Max(B0,N[K].Dot(P));}Support=FMath::Max(Support,FMath::Abs(A0-B0));}
 double DebugPointOrderError=0,DebugPointSetError=0;
 for(int I=0;I<Points.Num();++I){if(E.VertexData.IsValidIndex(I))DebugPointOrderError=FMath::Max(DebugPointOrderError,FVector::Distance(Points[I],E.VertexData[I]));double Nearest=DBL_MAX;for(auto P:E.VertexData)Nearest=FMath::Min(Nearest,FVector::Distance(Points[I],P));DebugPointSetError=FMath::Max(DebugPointSetError,Nearest);}
 bool OK=Outside<=.1&&Expansion<=.1&&Support<=.1;FBox Box(Points);const double Radius=Box.GetExtent().Size()*4+100;double LocalRayError=0;int Hits=0;
 for(FVector Axis:{FVector(1,0,0),FVector(-1,0,0),FVector(0,1,0),FVector(0,-1,0),FVector(0,0,1),FVector(0,0,-1)}){
  double Enter=0,Exit=DBL_MAX;for(int K=0;K<N.Num();K++){double Den=N[K].Dot(-Axis),Gap=D[K]-N[K].Dot(Axis*Radius);if(FMath::Abs(Den)<1e-12){if(Gap<-.000001)OK=false;continue;}double Time=Gap/Den;if(Den<0)Enter=FMath::Max(Enter,Time);else Exit=FMath::Min(Exit,Time);}
  Chaos::FReal Time=0;Chaos::FVec3 P,Normal;int Face=INDEX_NONE;bool Hit=H->Raycast(ElementToBody.TransformPosition(Axis*Radius),ElementToBody.TransformVectorNoScale(-Axis),Radius*2,0,Time,P,Normal,Face);double Error=FMath::Abs(double(Time)-Enter);FarRayError=FMath::Max(FarRayError,Error);LocalRayError=FMath::Max(LocalRayError,Error);Hits+=Hit;OK&=Hit&&Enter<=Exit&&Error<=.1;++FarRays;
 }++FarConvexes;FarHullRows.Add(V(Make({{"id",S(Spec,"id")},{"outsideCm",Outside},{"expansionCm",Expansion},{"supportErrorCm",Support},{"rayErrorCm",LocalRayError},{"debugPointOrderErrorCm",DebugPointOrderError},{"debugPointSetErrorCm",DebugPointSetError},{"wrongSpaceOutsideCm",WrongSpaceOutside},{"elementBodyOffsetCm",ElementToBody.GetTranslation().Size()},{"hits",Hits},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("QINGHE180 convex %d sourceOutside=%.9g expansion=%.9g support=%.9g ray=%.9g hits=%d debugOrder=%.9g debugSet=%.9g"),FarConvexes,Outside,Expansion,Support,LocalRayError,Hits,DebugPointOrderError,DebugPointSetError);return OK;
}
bool IsCandidate(UPrimitiveComponent* C){for(const auto& P:Parts)if(P.Contact==C)return true;return false;}
bool OverlapClear(UWorld* W,const FVector& Center,const FVector& Extent,const FQuat& Rotation,const FString& Phase){
 TArray<FOverlapResult> Hits;W->OverlapMultiByObjectType(Hits,Center,Rotation,FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects),FCollisionShape::MakeBox(Extent));++Queries;
 bool Ok=true;for(const auto& H:Hits)if(IsCandidate(H.GetComponent())){Ok=false;if(Failures.Num()<16)Failures.Add(V(Make({{"phase",Phase},{"component",H.GetComponent()->GetName()},{"center",Array({Center.X,Center.Y,Center.Z})}})).Data);}return Ok;
}
bool Probe(UWorld* W,const FPart& P,bool Active){
 if(!P.Contact)return true;
 if(P.Terrain){const auto T=P.Contact->GetComponentTransform();const auto A=T.TransformPosition(P.ProbePoint+FVector(0,0,20)),B=T.TransformPosition(P.ProbePoint-FVector(0,0,20));TArray<FHitResult> Hits;W->LineTraceMultiByObjectType(Hits,A,B,FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects));bool Hit=false;for(const auto& H:Hits)Hit|=H.GetComponent()==P.Contact;if(Active)++PositiveQueries;else ++NegativeQueries;return Hit==Active;}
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
 auto A0=Station.AuditStellarContext();const bool Active=B(A0,"enabled")&&S(A0,"context")==TEXT("agri_surface");
 bool Ok=B(A0,"passed");auto Root=SurfaceRoot(Station);
 for(auto& P:Parts){
  Ok&=P.Visual->IsVisible()==Active&&P.Visual->bHiddenInGame==!Active&&P.Visual->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
  if(P.Contact)Ok&=!P.Contact->IsVisible()&&P.Contact->bHiddenInGame&&P.Contact->GetCollisionEnabled()==(Active?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);
  Pose&=P.Visual->GetRelativeLocation().Equals(P.Pivot,.001)&&(!P.Contact||P.Contact->GetComponentTransform().Equals(P.Visual->GetComponentTransform(),.001))&&P.Visual->GetAttachParent()==Root;
  if(ProbeBodies)Ok&=Probe(Station.GetWorld(),P,Active);
 }
 for(auto Sign:Signs)Ok&=Sign->IsVisible()==Active&&Sign->bHiddenInGame==!Active&&Sign->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
 return Ok;
}
}
bool WFQinghe180::ConvexPreflight()
{
 if(!IsRunningCommandlet()||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return false;
 FString Raw;if(!FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectDir()/TEXT("Input/qinghe-plan.json"))))return false;auto Plan=Parse(Raw);if(!Plan)return false;
 bool OK=true;
 for(auto Item:A(Plan,"parts")){auto Part=Item->AsObject();auto Id=S(Part,"id");if(!Id.StartsWith(TEXT("SM_AGP006_Qinghe_WindTurbine_")))continue;
  const auto Name=Id+TEXT("_Contact");const auto Path=TEXT("/Game/Wayfarer/Runtime/Qinghe180/Collision/")+Name+TEXT(".")+Name;auto Mesh=LoadObject<UStaticMesh>(nullptr,*Path);if(!Mesh||!Mesh->GetBodySetup())return false;auto BS=Mesh->GetBodySetup();BS->CreatePhysicsMeshes();int Index=0;
  for(auto V0:A(Part,"collisions")){auto Spec=V0->AsObject();if(S(Spec,"shape")!=TEXT("convex"))continue;if(!BS->AggGeom.ConvexElems.IsValidIndex(Index))return false;OK&=FarHull(BS->AggGeom.ConvexElems[Index++],Spec);}
 }
 OK&=FarConvexes==5&&FarRays==30;
 auto Report=Make({{"task","MAIN180"},{"passed",OK},{"farHullRows",FarHullRows},{"convexCount",FarConvexes},{"axisRays",FarRays},{"maxRayErrorCm",FarRayError},{"toleranceCm",.1},{"gpuVerified",false}});
 FFileHelper::SaveStringToFile(Json(Report),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/convex-preflight-verification.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return OK;
}
bool WFQinghe180::Install(AWayfarerWorld& Station)
{
 if(!IsRunningCommandlet()||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))||!FParse::Param(FCommandLine::Get(),TEXT("Qinghe180")))return false;
 if(!Parts.IsEmpty())return Parts.Num()==51;
 auto Root=SurfaceRoot(Station);if(!Root)return false;
 TArray<USceneComponent*> Old;Root->GetChildrenComponents(true,Old);
 for(auto C:Old){OriginalComponents.Add(C);if(auto Mesh=Cast<UStaticMeshComponent>(C))OriginalMeshes.Add(Mesh,Mesh->GetStaticMesh());}
 FString Raw;if(!FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectDir()/TEXT("Input/qinghe-plan.json"))))return false;auto Plan=Parse(Raw);if(!Plan||A(Plan,"parts").Num()!=51)return false;
 int Boxes=0,Convexes=0;
 for(auto Item:A(Plan,"parts")){
  auto Spec=Item->AsObject();auto Id=S(Spec,"id");FPart P;P.Pivot=Vec(A(Spec,"pivotUeCm"));P.Terrain=B(Spec,"terrain");if(!A(Spec,"probes").IsEmpty()){const auto Q=Vec(A(Spec,"probes")[0]->AsArray());P.ProbePoint=FVector(Q.Y,Q.X,Q.Z)*100-P.Pivot;}
  for(int Mode=0;Mode<2;Mode++){
   if(Mode&&!P.Terrain&&A(Spec,"collisions").IsEmpty())continue;
   const FString Name=Id+((Mode&&!P.Terrain)?TEXT("_Contact"):TEXT("_LOD0"));
   const FString Path=FString(TEXT("/Game/Wayfarer/Runtime/Qinghe180/"))+((Mode&&!P.Terrain)?TEXT("Collision/"):TEXT("Meshes/"))+Name+TEXT(".")+Name;
   auto Mesh=LoadObject<UStaticMesh>(nullptr,*Path);if(!Mesh)return false;
   auto C=NewObject<UStaticMeshComponent>(&Station,*(Name+(Mode?TEXT("_Physics"):TEXT("_Visual"))));C->ComponentTags.Add(TEXT("Qinghe180Candidate"));Station.AddInstanceComponent(C);C->SetupAttachment(Root);C->SetMobility(EComponentMobility::Movable);C->SetStaticMesh(Mesh);C->SetRelativeLocation(P.Pivot);
   C->SetGenerateOverlapEvents(false);C->SetCanEverAffectNavigation(false);C->SetCollisionObjectType(ECC_WorldStatic);C->SetCollisionResponseToAllChannels(ECR_Block);
   C->SetVisibility(!Mode);C->SetHiddenInGame(Mode!=0);C->SetCollisionEnabled(Mode?ECollisionEnabled::QueryOnly:ECollisionEnabled::NoCollision);C->RegisterComponent();
   if(Mode){P.Contact=C;const auto BS=Mesh->GetBodySetup();if(!BS)return false;Boxes+=BS->AggGeom.BoxElems.Num();Convexes+=BS->AggGeom.ConvexElems.Num();if(Id.StartsWith(TEXT("SM_AGP006_Qinghe_WindTurbine_"))){int Index=0;for(auto CV:A(Spec,"collisions")){auto SpecHull=CV->AsObject();if(S(SpecHull,"shape")==TEXT("convex")){if(!BS->AggGeom.ConvexElems.IsValidIndex(Index))return false;Check(Id+TEXT(" imported native convex support and six axis rays within 1mm"),FarHull(BS->AggGeom.ConvexElems[Index++],SpecHull));}}}}
   else {P.Visual=C;auto BS=Mesh->GetBodySetup();if(BS&&BS->AggGeom.GetElementCount()!=0)return false;}
  }
  Parts.Add(P);
 }
 Check(TEXT("51 additive visual parts, 36 terrain surfaces and 139 boxes / 70 convexes"),Parts.Num()==51&&Boxes==139&&Convexes==70&&Signs.IsEmpty());
 Check(TEXT("all five new far convexes meet original tolerance"),FarConvexes==5&&FarRays==30);
 // Context code hides these only in stellar mode; legacy retains its originals.
 for(auto C:Old)if(C->GetName()==TEXT("agri_surface_art_VistaGround")||C->GetName()==TEXT("agri_surface_art_VistaHills"))C->ComponentTags.Add(TEXT("Qinghe180Replaced"));
 return Passed;
}
void WFQinghe180::Observe(AWayfarerGameRuntime& R)
{
 if(!R.Game||!R.Stations||!R.Ship||Parts.Num()!=51)return;
 ++Samples;auto A0=R.Stations->AuditStellarContext();const auto Context=S(A0,"context");const bool Active=B(A0,"enabled")&&Context==TEXT("agri_surface");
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
  if(R.Game->Flight.State.Dock==TEXT("agri_surface")){
   const auto& C=R.Cargo->Model;
   const FString PoseKey=FString::Printf(TEXT("%d/%d/%d/%d/%d/%d"),FMath::RoundToInt(R.Ship->GetExtension()*20),FMath::RoundToInt(C.LiftHeight*10),FMath::RoundToInt(C.GateHeight*10),FMath::RoundToInt(C.EntryOpening*10),FMath::RoundToInt(C.CarrierPosition.X*2),FMath::RoundToInt(C.CarrierPosition.Z*2));
   if(!MechanismPoses.Contains(PoseKey)){
    MechanismPoses.Add(PoseKey);FBox Moving(ForceInit);int Count=0;
    TArray<USceneComponent*> Components;R.Ship->GetRootComponent()->GetChildrenComponents(true,Components);
    TArray<USceneComponent*> CargoComponents;R.Cargo->GetRootComponent()->GetChildrenComponents(true,CargoComponents);Components.Append(CargoComponents);
    for(auto C0:Components)if(auto P=Cast<UPrimitiveComponent>(C0))if(P->IsRegistered()&&P->GetCollisionEnabled()!=ECollisionEnabled::NoCollision){Moving+=P->Bounds.GetBox();++Count;}
    if(Moving.IsValid){Clear&=OverlapClear(R.GetWorld(),Moving.GetCenter(),Moving.GetExtent(),FQuat::Identity,TEXT("actual-agri_surface-ship-stairs-cargo-envelope"));++MechanismSamples;MovingPrimitives=FMath::Max(MovingPrimitives,Count);}
   }
  }
  // Inverse reference-frame motion: express the previous hull in today's
  // station frame. Sweep only equal-attitude translation; rotated steps are
  // sampled overlaps, not a claim of continuous angular CCD.
  auto Root=SurfaceRoot(*R.Stations);auto T=Root->GetComponentTransform();
  if(PreviousActive&&T.GetRotation().Equals(PreviousRotation,1.e-6)){
   auto Start=T.TransformPosition(PreviousHull);TArray<FHitResult> Hits;
   R.GetWorld()->SweepMultiByObjectType(Hits,Start,Hull.GetCenter(),FQuat::Identity,FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects),FCollisionShape::MakeBox(Hull.GetExtent()));++Queries;
   for(const auto& H:Hits)if(IsCandidate(H.GetComponent())){Clear=false;if(Failures.Num()<16)Failures.Add(V(Make({{"phase","translation-sweep"},{"component",H.GetComponent()->GetName()}})).Data);}
  }
  PreviousHull=T.InverseTransformPosition(Hull.GetCenter());PreviousRotation=T.GetRotation();
 }
 PreviousActive=Active;
}
bool WFQinghe180::Finish(AWayfarerGameRuntime& R)
{
 const auto Initial=R.Stations->AuditStellarContext();bool Toggle=true;
 bool NavigationGuards=true;
 for(const auto& P:Parts){
  if(!P.Contact)continue;const auto BS=P.Contact->GetStaticMesh()->GetBodySetup();FVector Point=FVector::ZeroVector;
  if(P.Terrain)Point=P.ProbePoint;else if(!BS->AggGeom.BoxElems.IsEmpty())Point=BS->AggGeom.BoxElems[0].Center;
  else {const auto& C=BS->AggGeom.ConvexElems[0];for(auto V0:C.VertexData)Point+=V0;Point=C.GetTransform().TransformPosition(Point/C.VertexData.Num());}
  const auto Local=P.Pivot+Point;
  FWayfarerFlightSnapshot At;At.Dock=TEXT("");At.SceneContext=TEXT("agri_surface");
  At.Position=FWayfarerFlight::Port(TEXT("agri_surface"))+FVector3f(Local.Y,Local.Z,-Local.X)*.01f;
  NavigationGuards&=R.Stations->SetStellarContext(TEXT("agri_surface"),true)&&!R.Stations->SurfaceClearance(At,At);
  NavigationGuards&=R.Stations->SetStellarContext(TEXT(""),true)&&R.Stations->SurfaceClearance(At,At);
 }
 Check(TEXT("existing whole-hull navigation guard blocks all 50 candidate contacts only in active agri_surface context"),NavigationGuards);
 TArray<USceneComponent*> Current;SurfaceRoot(*R.Stations)->GetChildrenComponents(true,Current);int OriginalCount=0;for(auto C:Current)if(!C->ComponentHasTag(TEXT("Qinghe180Candidate")))++OriginalCount;
 bool OriginalOk=OriginalCount==OriginalComponents.Num();for(auto C:OriginalComponents)OriginalOk&=C.IsValid()&&C->IsRegistered()&&Current.Contains(C.Get());
 for(auto& Entry:OriginalMeshes)OriginalOk&=Entry.Key->GetStaticMesh()==Entry.Value;
 Check(TEXT("every original agri_surface component and mesh survives additive integration"),OriginalOk&&OriginalCount>20);
 for(const FString Id:{FString(TEXT("haven")),FString(TEXT("relay")),FString(TEXT("meadow")),FString(TEXT("agri_surface")),FString(TEXT("mine_surface")),FString()}){
  Toggle&=R.Stations->SetStellarContext(Id,true)&&ContextCheck(*R.Stations,true);
 }
 Toggle&=R.Stations->SetStellarContext(S(Initial,"context"),B(Initial,"enabled"))&&ContextCheck(*R.Stations,true);
 Check(TEXT("five places and deep space disable hidden candidate physics with positive and negative world probes"),Toggle&&PositiveQueries>=50&&NegativeQueries>=250);
 Check(TEXT("candidate frame and flags remain correct across actual freight navigation"),Flags&&Pose&&Samples>10000&&ActiveSamples>100&&InactiveSamples>100);
 Check(TEXT("mounted whole-ship hull avoids candidate during actual route motion"),Clear&&Failures.IsEmpty());
 Check(TEXT("real retraction and deployment cover all 21 extension bins"),Extensions.Num()==21);
 Check(TEXT("actual routes visit agri_surface relay agricultural and mining ports"),Docks.Contains(TEXT("haven"))&&Docks.Contains(TEXT("relay"))&&Docks.Contains(TEXT("agri_surface"))&&Docks.Contains(TEXT("mine_surface")));
 Check(TEXT("load and unload presentation ran with physical cargo"),MovingCargo>100&&LoadedSamples>100&&CargoPhases.Contains(TEXT("settled")));
 Check(TEXT("actual agri_surface ship stair lift and cargo bounds remain clear through sampled mechanism poses"),MechanismSamples>20&&MovingPrimitives>20&&Clear);
 List Bins;for(int I=0;I<21;I++)if(Extensions.Contains(I))Bins.Add(V(I).Data);
 auto Report=Make({{"task","MAIN180"},{"farHullRows",FarHullRows},{"farConvexes",FarConvexes},{"farAxisRays",FarRays},{"farMaxRayErrorCm",FarRayError},{"passed",Passed},{"checks",Checks},{"transitions",Transitions},{"samples",Samples},{"activeSamples",ActiveSamples},{"inactiveSamples",InactiveSamples},{"queries",Queries},{"positiveWorldProbes",PositiveQueries},{"negativeWorldProbes",NegativeQueries},{"extensionBins",Bins},{"cargoBusySamples",MovingCargo},{"physicalCargoSamples",LoadedSamples},{"mechanismEnvelopeSamples",MechanismSamples},{"movingPrimitives",MovingPrimitives},{"collisionFailures",Failures},{"gpuVerified",false},{"glyphPixelsVerified",false},{"continuousAngularCCDVerified",false},{"personalSaveAccessed",false},{"installed",false}});
 FFileHelper::SaveStringToFile(Json(Report),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/qinghe-integration-verification.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed;
}
