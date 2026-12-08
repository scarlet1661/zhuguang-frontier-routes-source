#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerVesselInterior.h"
#include "WayfarerCargoPresentation.h"
#include "WayfarerEconomy.h"
#include "GameFramework/WorldSettings.h"
#include "Components/StaticMeshComponent.h"
#include "Components/BoxComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "Engine/OverlapResult.h"
#include "PhysicsEngine/BodyInstance.h"
#include "Misc/ScopeExit.h"
#include "Misc/FileHelper.h"
using namespace WFData;
namespace {Map Read457(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return Parse(T);}FVector3f Vec457(const List& L){return FVector3f(L[0]->AsNumber(),L[1]->AsNumber(),L[2]->AsNumber());}List Pt(const FVector& P){return Array({P.X,P.Y,P.Z});}}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const auto Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF457_OUT"));bool Passed=true;List Checks,Trace,Contacts;double JointError=0;TSet<FString> Seen;double MaxGap=0,MaxTilt=0;FString RigError;int Frames=0;
    auto Check=[&](const FString& N,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",N},{"passed",OK}})).Data);return OK;};
    auto Finish=[&](){FFileHelper::SaveStringToFile(Json(Make({{"task","MAIN457"},{"passed",Passed},{"checks",Checks},{"contacts",Contacts},{"trace",Trace},{"frames",Frames},{"supportJointMaxCm",JointError},{"maxWheelGapCm",MaxGap},{"maxTiltDegrees",MaxTilt},{"rigError",RigError},{"gpuVerified",false},{"mode","Actual cargo presentation and 8U queue in isolated C03 native geometry. No personal save, GPU or full playable ship."}})),*(Out/TEXT("native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
    auto IV=UWorld::InitializationValues().AllowAudioPlayback(false).RequiresHitProxies(false).CreatePhysicsScene(true).CreateNavigation(false).CreateAISystem(false).ShouldSimulatePhysics(true);
    auto W=UWorld::CreateWorld(EWorldType::Game,false,FName(TEXT("Vessel457Cargo")),nullptr,true,ERHIFeatureLevel::Num,&IV);if(!W)return 2;
    auto& Context=GEngine->CreateNewWorldContext(EWorldType::Game);Context.SetCurrentWorld(W);
    ON_SCOPE_EXIT {W->BeginTearingDown();W->EndPlay(EEndPlayReason::Quit);W->DestroyWorld(false);GEngine->DestroyWorldContext(W);};
    WFVesselInterior::FScene Scene;FString Error;
    if(!Check(TEXT("actual C03 scene binds"),Scene.Build(*W,Read457(FPlatformMisc::GetEnvironmentVariable(TEXT("WF457_SCENE"))),Error)))return Finish();
    auto Ground=W->SpawnActor<AActor>();auto Floor=NewObject<UBoxComponent>(Ground);Ground->AddInstanceComponent(Floor);Ground->SetRootComponent(Floor);Floor->SetBoxExtent(FVector(4000,4000,10));Floor->SetWorldLocation(FVector(0,0,-270));Floor->SetCollisionProfileName(TEXT("BlockAll"));Floor->RegisterComponent();
    TArray<FWayfarerCargoTrack> Routes;
    for(auto R:A(Read457(FPlatformMisc::GetEnvironmentVariable(TEXT("WF457_ROUTES"))),"routes")){
        FWayfarerCargoTrack T;for(auto V0:A(R->AsObject(),"keys")){auto V1=V0->AsObject();FWayfarerCargoKey K;K.Time=N(V1,"time");K.CaseCm=Vec457(A(V1,"caseCm"));K.RoverCm=Vec457(A(V1,"roverCm"));K.Platform=N(V1,"platform");K.DeckFlaps=N(V1,"deck");K.GroundFlap=N(V1,"ground");K.Door=N(V1,"door");T.Keys.Add(K);}Routes.Add(T);
    }
    auto MakeCargo=[&](int U){auto Hold=Make();for(const char* G:{"water","food","medicine","ore","parts"})Set(Hold,G,Make({{"units",FString(G)==TEXT("parts")?U:0},{"cost",FString(G)==TEXT("parts")?U*37:0},{"quality",100.}}));return Make({{"stage","available"},{"loaded",0},{"economy",Make({{"hold",Hold},{"ledger",Array()},{"industry",Make()}})}});};
    auto Empty=MakeCargo(0),Full=MakeCargo(8);auto Visual=W->SpawnActor<AWayfarerCargoPresentation>();
    FFileHelper::LoadFileToString(Visual->BindingData,*FPlatformMisc::GetEnvironmentVariable(TEXT("WF457_BINDINGS")));
    const auto* Def=WFVessel::Find(TEXT("snowowl_c03"),1,false);
    if(!Check(TEXT("real cargo assets bind all four declared bays"),Def&&Visual->InitializeBindings()&&Visual->ConfigureVessel(*Def,32,Routes,Empty)))return Finish();
    Visual->BindVesselInterior(Scene);
    W->InitializeActorsForPlay(FURL());W->BeginPlay();W->GetWorldSettings()->NotifyBeginPlay();
    auto& M=Visual->Model;
    const double W0=FMath::Sqrt(190.*190.-2.2*2.2);const FString Prefix=TEXT("SM_C03_CargoLift_Support");
    struct FJoint {FString A,B;FVector P;};
    const TArray<FJoint> Joints={
        {"Mount","Arm1A",FVector(-880,-436,-23.3)}, {"SliderTop","Arm1B",FVector(-880,-436+W0,-23.3)},
        {"Arm1A","Arm1B",FVector(-880,-436+W0/2,-24.4)}, {"Arm1B","Arm2A",FVector(-880,-436,-25.5)},
        {"Arm1A","Arm2B",FVector(-880,-436+W0,-25.5)}, {"Arm2A","Arm2B",FVector(-880,-436+W0/2,-26.6)},
        {"Rail","Arm2B",FVector(-880,-436,-27.7)}, {"SliderBottom","Arm2A",FVector(-880,-436+W0,-27.7)}};
    for(const auto& J:Joints)if(!Check(TEXT("support joints bind actual parents"),Scene.Part(Prefix+J.A)&&Scene.Part(Prefix+J.B)))return Finish();
    // Gameplay cargo intentionally ignores WorldStatic; the engineering query must
    // still test its actual body geometry against the ship. Prove this with penetration.
    auto Probe=NewObject<UBoxComponent>(Visual);Visual->AddInstanceComponent(Probe);Probe->SetupAttachment(Visual->GetRootComponent());Probe->SetBoxExtent(FVector(5));Probe->SetCollisionProfileName(TEXT("BlockAll"));Probe->RegisterComponent();
    TArray<FOverlapResult> Positive;FComponentQueryParams PQ(SCENE_QUERY_STAT(Cargo457Positive));PQ.AddIgnoredActor(Visual);
    Probe->GetBodyInstance()->OverlapMulti(Positive,W,nullptr,FVector(0,0,-275),FQuat::Identity,ECC_Pawn,PQ,FCollisionResponseParams::DefaultResponseParam);
    Check(TEXT("geometry overlap oracle detects known floor penetration"),Positive.ContainsByPredicate([&](const FOverlapResult& H){return H.GetActor()==Ground;}));Probe->DestroyComponent();
    auto Fingerprint=[&](){return Json(Make({{"rover",Pt(FVector(M.RoverPosition))},{"case",Pt(FVector(M.CarrierPosition))},{"platform",M.Platform},{"deck",M.DeckFlaps},{"ground",M.GroundFlap},{"door",M.EntryOpening},{"pending",M.PendingUnits()},{"received",M.ReceivedThisBatch()},{"travel",M.Travel}}));};
    auto Step=[&](){
        Visual->Advance(1.f/30.f,true);++GFrameCounter;W->Tick(LEVELTICK_All,1.f/30.f);++Frames;
        for(const auto& J:Joints)for(double X:{-880.,-640.}){const FVector P(X,J.P.Y,J.P.Z);JointError=FMath::Max(JointError,FVector::Dist(Scene.Part(Prefix+J.A)->GetComponentTransform().TransformPosition(P),Scene.Part(Prefix+J.B)->GetComponentTransform().TransformPosition(P)));}
        RigError=Visual->RigError;MaxGap=FMath::Max(MaxGap,Visual->WheelGapCm);
        auto Pose=Visual->RoverPoseInShip();MaxTilt=FMath::Max(MaxTilt,FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Pose.GetRotation().GetUpVector().Z,-1.,1.))));
        if(Frames%3==0){
            TArray<UPrimitiveComponent*> Parts;Visual->GetComponents(Parts);
            for(auto C:Parts){if(!C->ComponentHasTag(TEXT("CargoCollision"))||C->GetCollisionEnabled()==ECollisionEnabled::NoCollision)continue;
                FComponentQueryParams Q(SCENE_QUERY_STAT(Cargo457Contact));Q.AddIgnoredActor(Visual);Q.bTraceComplex=false;TArray<FOverlapResult> Hits;
                C->GetBodyInstance()->OverlapMulti(Hits,W,nullptr,C->GetComponentLocation(),C->GetComponentQuat(),ECC_Pawn,Q,FCollisionResponseParams::DefaultResponseParam);
                for(const auto& H:Hits){auto Other=H.GetComponent();if(!Other)continue;auto Mesh=Cast<UStaticMeshComponent>(C);const FString Name=Mesh?Mesh->GetStaticMesh()->GetName():C->GetName();
                    const auto Key=Name+TEXT(" -> ")+Other->GetName();if(Seen.Contains(Key))continue;Seen.Add(Key);
                    Contacts.Add(V(Make({{"frame",Frames},{"outbound",M.TransferOutbound()},{"phase",int(M.UnloadPhase())},{"remaining",M.RemainingTransfers()},{"part",Name},{"against",Other->GetName()},{"rover",Pt(Pose.GetLocation())},{"case",Pt(FVector(M.CarrierPosition.Z,M.CarrierPosition.X,M.CarrierPosition.Y)*100)},{"platform",M.Platform},{"deck",M.DeckFlaps},{"ground",M.GroundFlap}})).Data);
                }
            }
        }
        if(Frames%15==0)Trace.Add(V(Make({{"frame",Frames},{"outbound",M.TransferOutbound()},{"phase",int(M.UnloadPhase())},{"remaining",M.RemainingTransfers()},{"pending",M.PendingUnits()},{"received",M.ReceivedThisBatch()},{"rover",Pt(Pose.GetLocation())},{"up",Pt(Pose.GetRotation().GetUpVector())},{"case",Pt(FVector(M.CarrierPosition.Z,M.CarrierPosition.X,M.CarrierPosition.Y)*100)},{"platform",M.Platform},{"deck",M.DeckFlaps},{"ground",M.GroundFlap},{"door",M.EntryOpening},{"wheelGapCm",Visual->WheelGapCm}})).Data);
    };
    Visual->Enqueue(Empty,Full);if(!Check(TEXT("loading uses one 8U transfer with all new support parents"),M.Busy()&&M.PendingUnits()==8))return Finish();
    for(int J=0;J<18000&&M.Busy()&&RigError.IsEmpty();++J)Step();
    // Self-owned trade fills from the back; contract cargo fills from the front.
    bool Loaded=!M.Busy();for(int J=0;J<M.Visible.Num();++J)Loaded&=M.Visible[J].Units==(J==3?8:0)&&M.BayVisible[J]==(J==3);
    Check(TEXT("one bay loaded with repaired carriage and all support parts"),Loaded&&!M.BoardingOpen&&!M.RoverVisible);
    if(!RigError.IsEmpty())return Finish();
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF457_LOAD_ONLY"))==TEXT("1")){Check(TEXT("loaded cycle has no contact or disconnected joint"),Contacts.IsEmpty()&&JointError<.01);Visual->Destroy();Scene.Clear();return Finish();}
    Visual->Enqueue(Full,Empty);
    for(int J=0;J<5000&&M.UnloadPhase()!=FWayfarerCargo::EUnloadPhase::LoadedTrip&&RigError.IsEmpty();++J)Step();
    const auto Before=Fingerprint();auto Crew=M.RoverPosition;Visual->Advance(.5f,true,&Crew);
    Check(TEXT("blocked loaded transfer preserves cargo and mechanism poses"),M.Waiting&&Fingerprint()==Before);
    Step();Check(TEXT("clearing path resumes same transfer"),!M.Waiting&&Fingerprint()!=Before);
    bool FinalPark=false;
    for(int J=0;J<18000&&M.Busy()&&RigError.IsEmpty();++J){Step();if(M.FinalReturn()&&M.PendingUnits()==0)FinalPark=true;}
    Check(TEXT("received 8U still waits for last rover return"),FinalPark&&M.ReceivedThisBatch()==8);
    Check(TEXT("unload finishes with one receipt and all mechanisms stowed"),!M.Busy()&&M.Received.Num()==1&&!M.BoardingOpen&&M.Platform==0&&M.DeckFlaps==0&&M.GroundFlap==0&&M.EntryOpening==0);
    Check(TEXT("no rig failure or unsupported wheel pose"),RigError.IsEmpty()&&MaxGap<1.);
    Check(TEXT("actual cargo and rover never overlap ship or ground"),Contacts.IsEmpty());
    Check(TEXT("both support chains stay joined through actual cargo motion"),JointError<.01);Visual->Destroy();Scene.Clear();return Finish();
}
