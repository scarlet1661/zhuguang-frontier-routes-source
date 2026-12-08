// Isolated Shipping integration; MineSite283.inl is generated from the pinned delivery.
#include "MineSite283.inl"

class FMineView283 : public FSceneViewExtensionBase
{
public:
    FMineView283(const FAutoRegister& Init) : FSceneViewExtensionBase(Init) {}
    int Method=-1, TemporalFrames=0;
    virtual void BeginRenderViewFamily(FSceneViewFamily& Family) override
    {
        if (!GEngine || !GEngine->GameViewport || Family.RenderTarget!=GEngine->GameViewport->Viewport || Family.Views.IsEmpty()) return;
        auto View=Family.Views[0];
        Method=int(View->AntiAliasingMethod);
        if (View->State && Method==int(AAM_TSR) && !View->bCameraCut) ++TemporalFrames;
    }
};

struct FMineRuntime283
{
    USceneComponent* Root=nullptr;
    TArray<UStaticMeshComponent*> Pieces, Old;
    TArray<bool> PriorVisible;
    UDirectionalLightComponent* Sun=nullptr;
    FQuat OriginalSun;
    int Mounts=0;
    bool Mount(AWayfarerGameRuntime& R)
    {
        TInlineComponentArray<UStaticMeshComponent*> Components(R.Stations);
        for (auto C:Components) if (C->GetName()==TEXT("mine_surface_art_VistaGround") || C->GetName()==TEXT("mine_surface_art_VistaRidges")) Old.Add(C);
        if (Old.Num()!=2 || Old[0]->GetAttachParent()!=Old[1]->GetAttachParent()) return false;
        Root=Old[0]->GetAttachParent();
        TArray<UStaticMesh*> Meshes;
        for (const auto& Spec:MinePieces283) {
            auto M=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/World282/R130452/%s.%s"),Spec.Name,Spec.Name));
            if (!M || !M->GetRenderData() || M->GetRenderData()->LODResources.Num()!=(Spec.Terrain?3:1)) return false;
            Meshes.Add(M);
        }
        for (TActorIterator<AActor> It(R.GetWorld());It;++It) {
            TInlineComponentArray<UDirectionalLightComponent*> Lights(*It);
            for(auto L:Lights) if(L->IsVisible() && L->Intensity>0 && (!Sun || L->ForwardShadingPriority>Sun->ForwardShadingPriority ||
                (L->ForwardShadingPriority==Sun->ForwardShadingPriority && L->GetPathName()<Sun->GetPathName()))) Sun=L;
        }
        if (!Sun) return false;
        OriginalSun=Sun->GetComponentQuat();
        for(int i=0;i<Meshes.Num();++i) {
            auto C=NewObject<UStaticMeshComponent>(R.Stations);
            R.Stations->AddInstanceComponent(C); C->SetMobility(EComponentMobility::Movable); C->SetupAttachment(Root); C->SetStaticMesh(Meshes[i]);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetGenerateOverlapEvents(false); C->SetCanEverAffectNavigation(false);
            C->SetForcedLodModel(1); C->RegisterComponent(); Pieces.Add(C);
        }
        for(auto C:Old){PriorVisible.Add(C->IsVisible());C->SetVisibility(false,false);}
        ++Mounts;
        return true;
    }
    void Release(bool StillInMine)
    {
        for(auto C:Pieces) C->DestroyComponent();
        if(StillInMine) for(int i=0;i<Old.Num();++i) Old[i]->SetVisibility(PriorVisible[i],false);
        if(Sun) Sun->SetWorldRotation(OriginalSun);
        Pieces.Reset();Old.Reset();PriorVisible.Reset();Root=nullptr;Sun=nullptr;
    }
    bool Update(AWayfarerGameRuntime& R,const FVector& Eye,int Width,double Fov,bool NearView)
    {
        if(R.Game->LocalSceneContext()!=TEXT("mine_surface")) {if(!Pieces.IsEmpty()) Release(false);return true;}
        if(Pieces.IsEmpty() && !Mount(R)) return false;
        Sun->SetWorldRotation(Root->GetComponentQuat()*MineLight283.Quaternion());
        const FVector Local=Root->GetComponentTransform().InverseTransformPosition(Eye);
        const bool Valid=!Local.ContainsNaN() && Width>0 && FMath::IsFinite(Fov) && Fov>0 && Fov<180;
        const double Scale=Valid?FMath::Max(1.,Width/1920.)*FMath::Max(1.,FMath::Tan(FMath::DegreesToRadians(26.))/FMath::Tan(FMath::DegreesToRadians(.5*Fov))):1.;
        for(int i=0;i<Pieces.Num();++i) {
            const auto& S=MinePieces283[i];if(!S.Terrain)continue;
            const double Dist=Valid?FMath::Sqrt(S.Box.ComputeSquaredDistanceToPoint(Local))*.01:0.;
            const double First=30000.*Scale,Second=100000.*Scale;
            const int Finer=Dist<First?0:Dist<Second?1:2;
            const int Coarser=Dist<=1.10*First?0:Dist<=1.10*Second?1:2;
            const int Previous=Pieces[i]->GetForcedLodModel()-1;
            const int Next=NearView||!Valid?0:FMath::Clamp(Previous,Coarser,Finer);
            if(Next!=Previous)Pieces[i]->SetForcedLodModel(Next+1);
        }
        return true;
    }
};

Map MineGame283(AWayfarerGameRuntime& R)
{
    static FMineRuntime283 Mine;
    static TSharedPtr<FMineView283,ESPMode::ThreadSafe> Views;
    static int Stage=0,Age=0,TravelSteps=0,SavedViewFrames=0;
    static List Images,Burst;
    static FString Pending;
    static ACameraActor* Camera=nullptr;
    static bool Entered=false;
    auto& G=*R.Game;auto& P=*R.Player;auto PC=Cast<APlayerController>(P.GetController());
    auto Result=[&](){return Make({{"passed",Passed},{"images",Images},{"transitions",Burst},{"actualPlayerViewport",true},{"temporalFrames",Views?Views->TemporalFrames:0},{"mounts",Mine.Mounts},{"acceleratedTravelSetup",true}});};
    if(!PC||!GEngine->GameViewport||!GEngine->GameViewport->Viewport){Check(TEXT("Game viewport ready"),false);return Result();}
    if(!Entered){
        auto HUD=Cast<AWayfarerClientHUD>(PC->GetHUD());
        if(!Check(TEXT("enter real game via Slate"),HUD&&HUD->ClickAuditButton(TEXT("进入游戏"))))return Result();
        Entered=true;Views=FSceneViewExtensions::NewExtension<FMineView283>();
        P.SetActorTickEnabled(false);P.SetExternal(false);
        P.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92));P.ToggleSeat();G.SetPresentationView(P.External,P.Seated);
        R.Execute(TEXT("order:mine_supply"));R.Execute(TEXT("act:accept"));R.Execute(TEXT("act:load"));
        Camera=R.GetWorld()->SpawnActor<ACameraActor>();return nullptr;
    }
    if(Stage==0 || Stage==1 || Stage==4){
        for(int i=0;i<30;++i){
            R.Simulate(.1f);if(R.Cabin)R.Cabin->Apply(G,.1f);++TravelSteps;
            if(Stage==0 && !G.Cargo.Busy()){if(!Check(TEXT("mine supply loaded"),G.Session.Stage()==TEXT("rendezvous")))return Result();R.Execute(TEXT("travel"));Stage=1;}
            if(Stage==1 && G.LocalSceneContext()==TEXT("mine_surface") &&
               (G.NavigationPosition()-AWayfarerWorld::Port(TEXT("mine_surface"))).Size()<50000.) {Stage=2;Age=0;break;}
            if(Stage==4 && G.Flight.State.Dock==TEXT("mine_surface")){Stage=5;Age=0;break;}
        }
        if(TravelSteps>22000||G.Flight.SaveFailed){Check(TEXT("mine approach and landing complete"),false);return Result();}
        if(Stage==0||Stage==1||Stage==4)return nullptr;
    }
    const auto Size=GEngine->GameViewport->Viewport->GetSizeXY();
    // Stages 2/3 hold a real navigation sample for the normal cockpit and chase views.
    // 5 is the landed ship, 6 the road and pad, 7 the ramp. Further views isolate LOD transitions.
    constexpr int FarStart=8;
    static const double Distances[]={29.,31.5,33.15,31.5,29.85,105.,111.,105.,99.,29.85};
    static const int Expected[]={0,0,1,1,0,1,2,2,1,0};
    constexpr int Junction=FarStart+UE_ARRAY_COUNT(Distances),Overview=Junction+1,FirstBurst=Overview+1,End=FirstBurst+2;
    const bool FarStep=Stage>=FarStart&&Stage<Junction;
    if(Stage==End){
        Check(TEXT("normal temporal AA active with persistent history"),Views->Method==int(AAM_TSR)&&Views->TemporalFrames>30);
        Check(TEXT("real landing"),G.Flight.State.Dock==TEXT("mine_surface"));
        R.Execute(TEXT("act:deliver"));for(int i=0;i<400&&G.Cargo.Busy();++i)R.Simulate(.1f);
        Check(TEXT("mining freight settled after real landing"),G.Session.Stage()==TEXT("settled"));
        const auto Items=Mine.Pieces;Mine.Release(true);PC->SetViewTarget(&P);
        Check(TEXT("temporary replacement removed and both original meshes restored"),
            !IsValid(Items[0]) && Mine.Pieces.IsEmpty() && [&](){int N=0;TInlineComponentArray<UStaticMeshComponent*> All(R.Stations);
                for(auto C:All)if(C->IsVisible()&&(C->GetName()==TEXT("mine_surface_art_VistaGround")||C->GetName()==TEXT("mine_surface_art_VistaRidges")))++N;
                return N==2;}());
        return Result();
    }
    const bool Diagnostic=Stage>=6;
    if(!Mine.Root && !Mine.Mount(R)){Check(TEXT("ten cooked pieces and source site found"),false);return Result();}
    const auto Frame=Mine.Root->GetComponentTransform();
    int West=0;while(West<8&&FString(MinePieces283[West].Name)!=TEXT("SM_W03_Far_W"))++West;
    if(West==8){Check(TEXT("west sentinel"),false);return Result();}
    if(R.Cabin)R.Cabin->Apply(G,R.GetWorld()->GetDeltaSeconds());
    if(Stage>=FirstBurst){
        // A sub-metre dolly through each downshift threshold keeps history
        // intact. Sample the scene before, at and after the actual LOD change.
        const bool First=Stage==FirstBurst;const double ThresholdM=First?33000.:110000.;
        const double OffsetM=Age<24?-.90:FMath::Clamp((Age-29)*.18,-.90,1.08);
        const auto& Box=MinePieces283[West].Box;
        const FVector LocalEye(89200,Box.Max.Y+100.*(ThresholdM+OffsetM),903);
        Camera->SetActorLocationAndRotation(Frame.TransformPosition(LocalEye),(Frame.TransformVectorNoScale(FVector(89200,-128400,903)-LocalEye)).Rotation());
        Camera->GetCameraComponent()->SetFieldOfView(52);PC->SetViewTarget(Camera);
        const auto Eye=PC->PlayerCameraManager->GetCameraLocation();
        if(!Mine.Update(R,Eye,Size.X,PC->PlayerCameraManager->GetFOVAngle(),false)){Check(TEXT("continuous sweep applied"),false);return Result();}
        if(Age>=25&&Age<=37){
            const int Lod=Mine.Pieces[West]->GetForcedLodModel()-1;
            const auto File=FString::Printf(TEXT("mine283-%02d-%02d.png"),Stage,Age);
            const double ActualM=FMath::Sqrt(Box.ComputeSquaredDistanceToPoint(Frame.InverseTransformPosition(Eye)))*.01;
            auto Row=Make({{"file",File},{"step",Stage},{"age",Age},{"diagnostic",true},{"westLod",Lod},{"distanceM",ActualM},{"aa",Views->Method},{"historyFrames",Views->TemporalFrames}});
            Burst.Add(V(Row).Data);Images.Add(V(Row).Data);FScreenshotRequest::RequestScreenshot(Directory/File,true,false);
            const int Before=First?0:1;
            if(Age==25||Age==37)if(!Check(TEXT("continuous sweep straddles correct tier"),Lod==Before+int(Age==37)))return Result();
        }
        ++Age;if(Age>=43){++Stage;Age=0;}return nullptr;
    }
    if(Age==0){
        if(Stage==2||Stage==3||Stage==5){
            P.SetExternal(Stage!=2);G.SetPresentationView(P.External,P.Seated);P.UpdateOrbit(1.f/60.f);
            if(!P.External)PC->SetControlRotation(FRotator(-12,0,0));PC->SetViewTarget(&P);
        }else{
            FVector Eye,At;double Fov=52;
            if(Stage==6){Eye=FVector(-5800,3500,12);At=FVector(13000,23000,0);Fov=76;}
            else if(Stage==7){Eye=FVector(38640,44230,3200);At=FVector(39410,39730,2300);Fov=50;}
            else if(Stage==Junction){Eye=FVector(6120,3100,680);At=FVector(7280,3450,-209);Fov=62;}
            else if(Stage==Overview){Eye=FVector(-52000,-39500,26000);At=FVector(23000,-9500,-2500);Fov=62;}
            else{
                const auto& Box=MinePieces283[West].Box;
                At=FVector(89200,-128400,903);Eye=FVector(89200,Box.Max.Y+Distances[Stage-FarStart]*100000.,903);
            }
            const auto WorldEye=Frame.TransformPosition(Eye);
            Camera->SetActorLocationAndRotation(WorldEye,(Frame.TransformPosition(At)-WorldEye).Rotation());
            Camera->GetCameraComponent()->SetFieldOfView(Fov);PC->SetViewTarget(Camera);
        }
    }
    ++Age;
    auto PCM=PC->PlayerCameraManager;const auto Eye=PCM->GetCameraLocation();const double Fov=PCM->GetFOVAngle();
    if(!Mine.Update(R,Eye,Size.X,Fov,!FarStep)){Check(TEXT("candidate context update"),false);return Result();}
    if(Age==16){
        const int Actual=Mine.Pieces[West]->GetForcedLodModel()-1;
        if(FarStep && !Check(FString::Printf(TEXT("viewport hysteresis step %d requests LOD%d"),Stage-FarStart,Expected[Stage-FarStart]),Actual==Expected[Stage-FarStart]))return Result();
        if(Stage<FarStart)for(int i=0;i<8;++i)if(Mine.Pieces[i]->GetForcedLodModel()!=1){Check(TEXT("near site stays LOD0"),false);return Result();}
        if(!Check(TEXT("site sun uses MAIN257 elevation"),FMath::Abs(Frame.InverseTransformVectorNoScale(-Mine.Sun->GetForwardVector()).Rotation().Pitch-19.04477)<.02))return Result();
        if(!Check(TEXT("actual temporal view"),Views->Method==int(AAM_TSR) && Views->TemporalFrames>SavedViewFrames))return Result();
        SavedViewFrames=Views->TemporalFrames;
        const auto File=FString::Printf(TEXT("mine283-%02d.png"),Stage);
        Images.Add(V(Make({{"file",File},{"step",Stage},{"diagnostic",Diagnostic},{"westLod",Actual},{"fov",Fov},{"eye",Array({Eye.X,Eye.Y,Eye.Z})},{"sunIntensity",Mine.Sun->Intensity},{"sunElevation",19.04477},{"aa",Views->Method},{"historyFrames",Views->TemporalFrames}})).Data);
        Pending=Directory/File;FScreenshotRequest::RequestScreenshot(Pending,true,false);ShotPath=Pending;
    }
    if(Age>=18 && !Pending.IsEmpty() && IFileManager::Get().FileSize(*Pending)>1024){Pending.Reset();++Stage;Age=0;}
    if(Age>650){Check(TEXT("captured viewport frame on disk"),false);return Result();}
    return nullptr;
}
