// Fixed private test sequence. Switch component overrides only in this fixture.
Map MineGame283(AWayfarerGameRuntime& R)
{
    static FMineRuntime283 Mine;
    static TSharedPtr<FMineView283,ESPMode::ThreadSafe> Views;
    static int Shot=-1, Age=0, Travel=0;
    static bool Accepted=false, InTransit=false;
    static ACameraActor* Camera=nullptr;
    static TMap<FString,UMaterialInterface*> Variants;
    static List Images;
    auto& G=*R.Game; auto& P=*R.Player; auto PC=Cast<APlayerController>(P.GetController());
    auto Result=[&](){return Make({{"passed",Passed},{"images",Images},{"temporalFrames",Views?Views->TemporalFrames:0},{"actualPlayerViewport",true}});};
    if(!PC||!GEngine->GameViewport||!GEngine->GameViewport->Viewport){Check(TEXT("game viewport"),false);return Result();}
    if(!Accepted){
        auto HUD=Cast<AWayfarerClientHUD>(PC->GetHUD());
        if(!Check(TEXT("enter via Slate"),HUD&&HUD->ClickAuditButton(TEXT("进入游戏"))))return Result();
        Views=FSceneViewExtensions::NewExtension<FMineView283>();
        P.SetActorTickEnabled(false);P.SetExternal(false);
        P.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92));P.ToggleSeat();G.SetPresentationView(P.External,P.Seated);
        R.Execute(TEXT("order:mine_supply"));R.Execute(TEXT("act:accept"));R.Execute(TEXT("act:load"));
        Camera=R.GetWorld()->SpawnActor<ACameraActor>();
        for(FString Name:{TEXT("MI_W01_MoonRegolith_Local"),TEXT("MI_W01_MinePitRock_Local"),TEXT("MI_W03_DumpRock_Local"),TEXT("VPond_R35"),TEXT("VPond_R50")}){
            const FString Path=FString::Printf(TEXT("@VARIANT_FOLDER@/%s.%s"),*Name,*Name);
            auto MI=LoadObject<UMaterialInterface>(nullptr,*Path);
            if(!Check(TEXT("load component material ")+Name,MI!=nullptr))return Result();
            Variants.Add(Name,MI); MI->AddToRoot();
        }
        Accepted=true;return nullptr;
    }
    if(Shot<0){
        for(int i=0;i<30;++i){
            R.Simulate(.1f);if(R.Cabin)R.Cabin->Apply(G,.1f);
            if(++Travel>22000||G.Flight.SaveFailed){Check(TEXT("mine delivery route available"),false);return Result();}
            if(!InTransit&&!G.Cargo.Busy()){
                if(!Check(TEXT("mine supply loaded"),G.Session.Stage()==TEXT("rendezvous")))return Result();
                R.Execute(TEXT("travel"));InTransit=true;
            }
            if(InTransit&&G.Flight.State.Dock==TEXT("mine_surface")){
                if(!Check(TEXT("land and mount isolated terrain"),G.LocalSceneContext()==TEXT("mine_surface")&&Mine.Mount(R)))return Result();
                Shot=0;break;
            }
        }
        return nullptr;
    }
    struct FPose{int Pond;bool Local;int Frame;};
    static constexpr FPose Shots[]={{0,false,0},{35,false,0},{50,false,0},{0,false,0},
        {0,false,0},{0,false,1},{0,false,2},{0,true,0},{0,true,1},{0,true,2},{0,true,0}};
    if(Shot==UE_ARRAY_COUNT(Shots)){
        R.Stations->SetFlightPose(G.NavigationPosition(),G.NavigationRotation());
        Mine.Release(true);PC->SetViewTarget(&P);Camera->Destroy();
        for(auto& V:Variants)V.Value->RemoveFromRoot();
        R.Execute(TEXT("act:deliver"));for(int i=0;i<400&&G.Cargo.Busy();++i)R.Simulate(.1f);
        Check(TEXT("delivered and settled"),G.Session.Stage()==TEXT("settled")&&!G.Flight.SaveFailed);
        return Result();
    }
    const auto Setup=Shots[Shot];
    const bool PondView=Shot<4;
    const FVector EyeLocal=PondView?FVector(-52000,-39500,26000):FVector(38640,44230,3200);
    const FVector Aim=PondView?FVector(23000,-9500,-2500):FVector(39410,39730,2300);
    const FVector Shift=Setup.Frame?FVector(137,83,0):FVector::ZeroVector;
    const FQuat Rotation=Setup.Frame==2?FRotator(0,17,0).Quaternion()*G.NavigationRotation():G.NavigationRotation();
    R.Stations->SetFlightPose(G.NavigationPosition()+Shift,Rotation);
    const auto Frame=Mine.Root->GetComponentTransform();
    const auto WorldEye=Frame.TransformPosition(EyeLocal);
    Camera->SetActorLocationAndRotation(WorldEye,Frame.TransformVectorNoScale(Aim-EyeLocal).Rotation());
    if(Age==0){
        Camera->GetCameraComponent()->SetFieldOfView(PondView?62:50);PC->SetViewTarget(Camera);
        int PondSlots=0;TSet<FString> Surfaces;
        for(auto C:Mine.Pieces)for(int i=0;i<C->GetNumMaterials();++i){
            auto Original=C->GetStaticMesh()->GetMaterial(i);
            if(!Original){Check(TEXT("original material bound"),false);return Result();}
            const auto Name=Original->GetName();auto Next=Original;
            if(Name==TEXT("MI_AGP005B_VPond")){
                ++PondSlots;
                if(Setup.Pond)Next=Variants.FindChecked(Setup.Pond==35?TEXT("VPond_R35"):TEXT("VPond_R50"));
            }else if(Variants.Contains(Name+TEXT("_Local"))){
                Surfaces.Add(Name);if(Setup.Local)Next=Variants.FindChecked(Name+TEXT("_Local"));
            }
            if(C->GetMaterial(i)!=Next)C->SetMaterial(i,Next);
            if(C->GetMaterial(i)!=Next){Check(TEXT("component override applied"),false);return Result();}
        }
        if(!Check(TEXT("pond and three surface sources covered"),PondSlots>0&&Surfaces.Num()==3))return Result();
    }
    if(R.Cabin)R.Cabin->Apply(G,R.GetWorld()->GetDeltaSeconds());
    auto PCM=PC->PlayerCameraManager;
    if(!Mine.Update(R,PCM->GetCameraLocation(),GEngine->GameViewport->Viewport->GetSizeXY().X,PCM->GetFOVAngle(),true)){Check(TEXT("site presentation"),false);return Result();}
    const FString File=FString::Printf(TEXT("mine284-%02d.png"),Shot);
    ++Age;
    if(Age==48){
        const double Elevation=Frame.InverseTransformVectorNoScale(-Mine.Sun->GetForwardVector()).Rotation().Pitch;
        if(!Check(TEXT("same site-relative view, sun and TSR"),FVector::Dist(PCM->GetCameraLocation(),WorldEye)<.1&&
            FMath::Abs(Elevation-19.04477)<.02&&FMath::Abs(PCM->GetFOVAngle()-(PondView?62:50))<.01&&Views->Method==int(AAM_TSR)))return Result();
        Images.Add(V(Make({{"file",File},{"frame",Setup.Frame},{"localSampling",Setup.Local},{"roughness",Setup.Pond?Setup.Pond*.01:.20},
            {"siteEye",Array({EyeLocal.X,EyeLocal.Y,EyeLocal.Z})},{"worldEye",Array({WorldEye.X,WorldEye.Y,WorldEye.Z})},
            {"fov",PCM->GetFOVAngle()},{"elevation",Elevation},{"sunIntensity",Mine.Sun->Intensity},{"historyFrames",Views->TemporalFrames}})).Data);
        ShotPath=Directory/File;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);
    }
    if(Age>=50&&IFileManager::Get().FileSize(*(Directory/File))>1024){++Shot;Age=0;}
    if(Age>650){Check(TEXT("real screenshot on disk"),false);return Result();}
    return nullptr;
}
