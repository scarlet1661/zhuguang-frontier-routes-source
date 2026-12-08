#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerVesselInterior.h"
#include "WayfarerCabinPresentation.h"
#include "WayfarerGameplay.h"
#include "WayfarerEconomy.h"
#include "WayfarerInterface225.h"
#include "WayfarerView.h"
#include "WayfarerPackageAudit.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "StaticMeshResources.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Misc/ScopeExit.h"
#include "Misc/FileHelper.h"
using namespace WFData;
namespace {
Map Read460(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return Parse(T);}
FVector Vec(const List& L){return FVector(L[0]->AsNumber(),L[1]->AsNumber(),L[2]->AsNumber());}
List Pt(FVector P){return Array({P.X,P.Y,P.Z});}
struct Tri {FVector A,E1,E2;FString Id;};
void Add(TArray<Tri>& Out,UStaticMesh* Mesh,const FString& Id){
 const auto& L=Mesh->GetRenderData()->LODResources[0];
 for(int I=0;I<L.IndexBuffer.GetNumIndices();I+=3){const FVector A0(L.VertexBuffers.PositionVertexBuffer.VertexPosition(L.IndexBuffer.GetIndex(I))),B0(L.VertexBuffers.PositionVertexBuffer.VertexPosition(L.IndexBuffer.GetIndex(I+1))),C0(L.VertexBuffers.PositionVertexBuffer.VertexPosition(L.IndexBuffer.GetIndex(I+2)));
  if(FMath::Max3(A0.X,B0.X,C0.X)<830||FMath::Max3(A0.Z,B0.Z,C0.Z)<100)continue;
  Out.Add({A0,B0-A0,C0-A0,Id});
 }
}
double Hit(const TArray<Tri>& Tris,FVector O,FVector D,FString* Id=nullptr){
 double Nearest=1.e20;
 for(const auto& T:Tris){const FVector H=FVector::CrossProduct(D,T.E2);const double Det=FVector::DotProduct(T.E1,H);if(FMath::Abs(Det)<1.e-10)continue;
  const double Inv=1/Det;const FVector S0=O-T.A;const double U=Inv*FVector::DotProduct(S0,H);if(U<0||U>1)continue;
  const FVector Q=FVector::CrossProduct(S0,T.E1);const double V0=Inv*FVector::DotProduct(D,Q);if(V0<0||U+V0>1)continue;
  const double At=Inv*FVector::DotProduct(T.E2,Q);if(At>.00001&&At<Nearest){Nearest=At;if(Id)*Id=T.Id;}
 }return Nearest;
}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params){
 if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
 const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF460_OUT"));bool Passed=true;List Checks,Mounts,Frames,Rays;int Writes=0;FString Error;
 auto Check=[&](const FString& Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",Name},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("CABIN460 %s %s"),*Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
 auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN460"},{"passed",Passed},{"checks",Checks},{"mounts",Mounts},{"frames",Frames},{"rays",Rays},{"writes",Writes},{"error",Error},{"gpuVerified",false},{"mode","Real native mesh and presentation actor, NullRHI. No widget pixel rendering or player input."}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
 auto IV=UWorld::InitializationValues().AllowAudioPlayback(false).RequiresHitProxies(false).CreatePhysicsScene(true).CreateNavigation(false).CreateAISystem(false);
 auto W=UWorld::CreateWorld(EWorldType::Game,false,FName(TEXT("Vessel460Cockpit")),nullptr,true,ERHIFeatureLevel::Num,&IV);if(!W)return 2;
 auto& Context=GEngine->CreateNewWorldContext(EWorldType::Game);Context.SetCurrentWorld(W);
 ON_SCOPE_EXIT{W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);W->DestroyWorld(false);GEngine->DestroyWorldContext(W);};
 WFVesselInterior::FScene Scene;if(!Check(TEXT("C03 assembled scene with windshield builds"),Scene.Build(*W,Read460(FPlatformMisc::GetEnvironmentVariable(TEXT("WF460_SCENE"))),Error)))return Finish();
 auto Cabin=W->SpawnActor<AWayfarerCabinPresentation>();Cabin->AttachToComponent(Scene.Actor()->GetRootComponent(),FAttachmentTransformRules::KeepRelativeTransform);
 const auto Bindings=Read460(FPlatformMisc::GetEnvironmentVariable(TEXT("WF460_MOUNTS")));
 if(!Check(TEXT("three native instrument mounts bind"),Cabin->InitializeVesselInstruments(Bindings)))return Finish();
 TArray<Tri> Glass,Opaque,Old;TArray<UStaticMeshComponent*> Comps;Scene.Actor()->GetComponents(Comps);
 for(auto C:Comps)if(auto Mesh=C->GetStaticMesh()){const auto Name=Mesh->GetName();if(Name==TEXT("SM_C03_Glass"))Add(Glass,Mesh,Name);else Add(Opaque,Mesh,Name);}
 auto OldHull=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Wayfarer/Inspection454/C03P1/SM_C03_Hull"));
 auto OldInterior=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Wayfarer/Inspection460/C03Cockpit/SM_C03_Interior"));
 if(!Check(TEXT("native old and new opaque geometry available"),OldHull&&OldInterior&&!Glass.IsEmpty()&&!Opaque.IsEmpty()))return Finish();
 Add(Old,OldHull,TEXT("oldHull"));Add(Old,OldInterior,TEXT("oldInterior"));
 const FVector Eye(842,0,220);const double Tan=FMath::Tan(FMath::DegreesToRadians(38.));
 for(auto Value:A(Bindings,"screens")){
  const auto Row=Value->AsObject();const auto Key=S(Row,"key");auto Mount=Cabin->Resolve(Key);if(!Check(Key+TEXT(" mount exists"),Mount!=nullptr))return Finish();
  const FVector P=Vec(A(Row,"position")),N0=Vec(A(Row,"normal")),Up=Vec(A(Row,"up"));
  Check(Key+TEXT(" native origin normal and up match author"),Mount->GetComponentLocation().Equals(P,.001)&&Mount->GetForwardVector().Equals(N0,.0001)&&Mount->GetUpVector().Equals(Up,.0001));
  const double Yaw=Key==TEXT("instrument1")?-30.5:Key==TEXT("instrument2")?30.5:0.;const auto Camera=FRotator(0,Yaw,0).Quaternion();
  double Margin=1.e20;int Blocked=0;const FVector Right=FVector::CrossProduct(N0,Up);
  for(double U:{-.5,0.,.5})for(double V0:{-.5,0.,.5}){auto Q=P+Right*(U*N(Row,"width"))+Up*(V0*N(Row,"height"));auto L=Camera.UnrotateVector(Q-Eye);
   Margin=FMath::Min(Margin,FMath::Min(L.X*Tan-FMath::Abs(L.Y),L.X*Tan*9/16-FMath::Abs(L.Z)));
   if(Hit(Opaque,Eye,(Q-Eye).GetSafeNormal())<(Q-Eye).Size()-.01)++Blocked;
  }
  Mounts.Add(V(Make({{"key",Key},{"position",Pt(P)},{"normal",Pt(N0)},{"headYaw",Yaw},{"sampleMinimumFrustumMarginCm",Margin},{"blockedScreenSamples",Blocked},{"sampleCount",9}})).Data);
  Check(Key+TEXT(" valid screen rectangle stays visible in declared head view"),Margin>0&&Blocked==0);
 }
 const FTransform ShipPose(FRotator(7,41,3),FVector(1234,-500,90));Scene.Actor()->SetActorTransform(ShipPose);
 bool Follow=true;for(auto V0:A(Bindings,"screens")){const auto R=V0->AsObject();const auto C=Cabin->Resolve(S(R,"key"));Follow&=C->GetComponentLocation().Equals(ShipPose.TransformPosition(Vec(A(R,"position"))),.001)&&C->GetForwardVector().Equals(ShipPose.TransformVectorNoScale(Vec(A(R,"normal"))),.0001);}
 Check(TEXT("ship motion carries instruments without double transform"),Follow);Scene.Actor()->SetActorTransform(FTransform::Identity);
 for(double Yaw:{0.,-30.5,30.5}){
  const auto Q=FRotator(0,Yaw,0).Quaternion();int Meet=0,Clear=0,WasClear=0;List Mask;
  // Same stated pixel-centre grid, evaluated against native LOD0 triangles,
  // double-sided, so a backface-culling artefact cannot pass as an aperture.
  for(int Y=0;Y<135;++Y)for(int X=0;X<240;++X){const FVector D=Q.RotateVector(FVector(1,(2.*(X+.5)/240-1)*Tan,(1-2.*(Y+.5)/135)*Tan*9/16).GetSafeNormal());
   const double TG=Hit(Glass,Eye,D);int Code=0;if(TG<1.e19){++Meet;const bool Open=Hit(Opaque,Eye,D)>=TG-.001;const bool Before=Hit(Old,Eye,D)>=TG-.001;Clear+=Open;WasClear+=Before;Code=Open?1:2;}
   Mask.Add(V(Code).Data);
  }
  Rays.Add(V(Make({{"headYaw",Yaw},{"width",240},{"height",135},{"meetingGlass",Meet},{"clear",Clear},{"beforeClear",WasClear},{"clearFraction",double(Clear)/FMath::Max(1,Meet)},{"mask",Mask}})).Data);
  Check(FString::Printf(TEXT("yaw %.1f real aperture replaces closed opaque shell"),Yaw),Meet>10000&&WasClear==0&&double(Clear)/Meet>(Yaw==0?.98:.85));
 }
 TArray<FWayfarerCargoTrack> Routes;
 for(auto R:A(Read460(FPlatformMisc::GetEnvironmentVariable(TEXT("WF460_ROUTES"))),"routes")){FWayfarerCargoTrack T;for(auto V0:A(R->AsObject(),"keys")){const auto R0=V0->AsObject();FWayfarerCargoKey K;K.Time=N(R0,"time");K.CaseCm=FVector3f(Vec(A(R0,"caseCm")));K.RoverCm=FVector3f(Vec(A(R0,"roverCm")));K.Platform=N(R0,"platform");K.DeckFlaps=N(R0,"deck");K.GroundFlap=N(R0,"ground");K.Door=N(R0,"door");T.Keys.Add(K);}Routes.Add(T);}
 const auto Seed=Read460(FPlatformMisc::GetEnvironmentVariable(TEXT("WF460_SEED")));const auto* Def=WFVessel::Find(TEXT("snowowl_c03"),1,false);FWayfarerCargo Cargo;
 FWayfarerGameplay G(Seed,Cargo,[&](const Map&){++Writes;return false;});G.Started=true;G.Paused=false;G.Seated=true;
 if(!Check(TEXT("accepted C03 save configures four physical bays"),G.Session.IsValid()&&Def&&Cargo.ConfigureVessel(*Def,32,Routes,G.Session.Data())))return Finish();
 const FString BeforeState=Json(G.Session.Data());
 auto Capture=[&](const FString& Id){Cabin->Apply(G,0);const auto R=WFUI225::Read(G);Frames.Add(V(Make({{"id",Id},{"mode",R.Mode},{"bayCount",R.BayCount},{"capacity",R.Capacity},{"units",R.Units},{"pending",Cargo.PendingUnits()},{"remaining",R.Remaining},{"transfer",R.Transfer},{"main",Cabin->Text(TEXT("instrument0"))},{"systems",Cabin->Text(TEXT("instrument1"))},{"cargo",Cabin->Text(TEXT("instrument2"))}})).Data);return R;};
 auto R=Capture(TEXT("empty"));bool Four=R.BayCount==4&&R.Capacity==32;for(int I=0;I<R.BayCount;++I)Four&=R.Bays[I].Capacity==8&&R.Bays[I].Installed;
 Check(TEXT("cargo screen shows four installed 8U bays and 32U capacity"),Four&&Cabin->TextVisible(TEXT("instrument2"))&&!WFView::Manifest(G).Contains(TEXT("货位 5"))&&WFView::Manifest(G).Contains(TEXT("货位 4：0 / 8 U")));
 G.Flight.State.Dock.Empty();G.Flight.State.StellarTransfer.Reset();G.Flight.Speed=47;Capture(TEXT("manual"));const auto Main=Cabin->Text(TEXT("instrument0"));G.Flight.Speed=48;Cabin->Apply(G,.02);
 Check(TEXT("flight value remains on shared 10Hz cadence"),Cabin->Text(TEXT("instrument0"))==Main);Cabin->Apply(G,.09);Check(TEXT("next scheduled flight sample updates"),Cabin->Text(TEXT("instrument0"))!=Main);
 G.Paused=true;R=Capture(TEXT("paused"));Check(TEXT("pause hides dynamic flight values"),!R.DynamicVisible&&R.ModeId==TEXT("paused"));G.Paused=false;G.Flight.SaveFailed=true;R=Capture(TEXT("save_failed"));Check(TEXT("save failure replaces flight status immediately"),R.ModeId==TEXT("save_failed")&&!R.DynamicVisible);G.Flight.SaveFailed=false;
 G.Flight.Destination=TEXT("meadow");Capture(TEXT("destination_changed"));Check(TEXT("destination changes reach native cabin text"),Cabin->Text(TEXT("instrument0")).Contains(TEXT("麦穗")));
 const auto Full=Clone(G.Session.Data());Set(M(M(M(Full,"economy"),"hold"),"parts"),"units",8);Set(M(M(M(Full,"economy"),"hold"),"parts"),"cost",296);
 // Presentation-only manifest stimulus; never committed or treated as valid ledger.
 Check(TEXT("real cargo queue starts one presentation transfer"),Cargo.Enqueue(G.Session.Data(),Full)&&Cargo.PendingUnits()==8);Capture(TEXT("loading"));
 auto Stop=Cargo.RoverPosition;Cargo.Tick(.1,true,&Stop);R=Capture(TEXT("blocked"));Check(TEXT("blocked transfer is shown by cargo instrument"),Cargo.Waiting&&R.Transfer==TEXT("等待通道"));
 for(int I=0;I<4000&&Cargo.Busy();++I)Cargo.Tick(.1,true);R=Capture(TEXT("loaded"));Check(TEXT("all four physical slot values update after arrival"),!Cargo.Busy()&&R.Units==8&&R.Bays[3].Units==8);
 Cargo.Enqueue(Full,G.Session.Data());bool SeenReturn=false;for(int I=0;I<4000&&Cargo.Busy();++I){Cargo.Tick(.1,true);if(Cargo.FinalReturn()&&Cargo.PendingUnits()==0){R=Capture(TEXT("final_return"));SeenReturn=R.Transfer==TEXT("卸货中")&&R.Units==0;break;}}
 Check(TEXT("received cargo still shows transfer until rover returns"),SeenReturn);for(int I=0;I<1000&&Cargo.Busy();++I)Cargo.Tick(.1,true);R=Capture(TEXT("idle"));Check(TEXT("return complete clears transfer"),R.Transfer==TEXT("空闲")&&R.Remaining==0);
 FWayfarerCargo OldCargo;FWayfarerGameplay K(WFPackageAudit::SyntheticSeed(),OldCargo,[](const Map&){return false;});const auto KR=WFUI225::Read(K);
 Check(TEXT("K01 retains five original slot capacities and base unlocks"),KR.BayCount==5&&KR.Bays[0].Capacity==8&&KR.Bays[2].Capacity==4&&KR.Bays[4].Capacity==4&&KR.Bays[0].Installed&&!KR.Bays[2].Installed&&!KR.Bays[4].Installed);
 Check(TEXT("screen and cargo presentation write no saves or campaign state"),Writes==0&&BeforeState==Json(G.Session.Data()));
 Cabin->Destroy();Scene.Clear();return Finish();
}
