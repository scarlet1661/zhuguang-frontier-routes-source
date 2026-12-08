// Copied only into the isolated Shipping audit. Included beside PackageAudit::Finish.
// The flight, service, freight, save and player-camera paths are the game's own.
Map StationViews(AWayfarerGameRuntime& R)
{
    struct FState {
        bool Started=false, WaitingForImage=false;
        int View=0, Warmup=0;
        TMap<FString,TArray<UStaticMeshComponent*>> StationPieces;
        TMap<FString,UWidgetComponent*> Signs;
        List Images;
        USceneComponent* Frame=nullptr;
        TSharedPtr<FStationLodObserver,ESPMode::ThreadSafe> Observer;
        UStaticMeshComponent* Witness=nullptr;
    };
    static FState Test;
    auto& G=*R.Game;
    auto& P=*R.Player;
    auto PC=Cast<APlayerController>(P.GetController());
    auto HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    auto Result=[&](){return Make({{"passed",Passed},{"actualPackagedClient",true},{"actualPlayerViewport",true},
        {"images",Test.Images},{"phase",Phase},{"humanHandlingVerified",false},{"personalSaveAccessed",false}});};
    if(!Test.Started){
        Test.Started=true;
        if(!Check(TEXT("open game using existing Slate action"),HUD&&HUD->ClickAuditButton(TEXT("进入游戏"))))return Result();
        FString PlanText;
        if(!Check(TEXT("read cooked assembly plan"),FFileHelper::LoadFileToString(PlanText,*(FPaths::ProjectContentDir()/TEXT("World270Fixture/plan.json")))))return Result();
        auto Plan=Parse(PlanText);if(!Check(TEXT("assembly has 38 pieces"),Plan&&A(Plan,"units").Num()==38))return Result();
        USceneComponent* Frame=nullptr;
        TArray<USceneComponent*> Components;R.Stations->GetComponents(Components);
        for(auto C:Components)if(C->GetName()==TEXT("WorldFrame"))Frame=C;
        if(!Check(TEXT("installed station frame"),Frame!=nullptr))return Result();
        Test.Frame=Frame;
        for(auto V:A(Plan,"units")){
            auto Row=V->AsObject();const auto Id=S(Row,"unit"),Station=S(Row,"station");
            auto Mesh=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/World269Ready/Meshes/")+Id+TEXT(".")+Id));
            if(!Check(Id+TEXT(" cooked mesh and three LODs"),Mesh&&Mesh->GetNumLODs()==3))return Result();
            const auto Pivot=A(Row,"pivotUeCm");
            auto C=NewObject<UStaticMeshComponent>(R.Stations);
            R.Stations->AddInstanceComponent(C);C->SetupAttachment(Frame);C->SetMobility(EComponentMobility::Movable);
            C->SetStaticMesh(Mesh);C->SetCollisionProfileName(TEXT("NoCollision"));C->SetGenerateOverlapEvents(false);
            C->SetRelativeLocation(AWayfarerWorld::Port(Station)+FVector(Pivot[0]->AsNumber(),Pivot[1]->AsNumber(),Pivot[2]->AsNumber()));
            C->SetRelativeRotation(FRotator(0,90,0));C->SetVisibility(false);C->RegisterComponent();
            Test.StationPieces.FindOrAdd(Station).Add(C);
        }
        auto Font=LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/FreightArt132/HarmonyOSSans.HarmonyOSSans"));
        if(!Check(TEXT("installed sign typeface"),Font!=nullptr))return Result();
        for(auto& Group:Test.StationPieces){
            // Author text field: centre (1,48.75,18.3)m in station space,
            // 13.2 x 1.8m. Offset the text 1 mm along the panel front normal.
            auto W=NewObject<UWidgetComponent>(R.Stations);R.Stations->AddInstanceComponent(W);
            W->SetupAttachment(Frame);W->SetMobility(EComponentMobility::Movable);
            W->SetWidgetSpace(EWidgetSpace::World);W->SetManuallyRedraw(true);
            W->SetBlendMode(EWidgetBlendMode::Masked);W->SetTwoSided(false);W->SetWindowFocusable(false);
            W->SetPivot(FVector2D(.5,.5));W->SetDrawSize(FVector2D(2048,279));
            W->SetBackgroundColor(FLinearColor::Transparent);W->SetCollisionProfileName(TEXT("NoCollision"));
            W->SetGenerateOverlapEvents(false);W->SetCastShadow(false);W->SetCanEverAffectNavigation(false);
            W->SetRelativeLocation(AWayfarerWorld::Port(Group.Key)+FVector(4875.1,100,1830));W->SetRelativeScale3D(FVector(1320./2048.));
            const auto Name=Group.Key==TEXT("meadow")?TEXT("麦穗站"):TEXT("远望站");
            FSlateFontInfo Typeface(Font,166);Typeface.TypefaceFontName=TEXT("Medium");
            W->RegisterComponent();W->SetSlateWidget(SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
                [SNew(STextBlock).Font(Typeface).Text(FText::FromString(Name)).ColorAndOpacity(FLinearColor(.807,.8632,.8388,1))]);
            W->RequestRedraw();Test.Signs.Add(Group.Key,W);
        }
        P.SetActorTickEnabled(false);P.GetCharacterMovement()->DisableMovement();
        P.SetExternal(true);G.SetPresentationView(true,false);
        if(Phase==32){
            auto Found=Test.StationPieces[TEXT("relay")].FindByPredicate([](const auto C){return C->GetStaticMesh()->GetName()==TEXT("SM_W02_Relay_DishA");});
            if(!Check(TEXT("cooked telemetry witness"),Found!=nullptr))return Result();
            Test.Witness=*Found;
            Test.Observer=FSceneViewExtensions::NewExtension<FStationLodObserver>(Test.Witness->GetPrimitiveSceneId());
            FString State;FFileHelper::LoadFileToString(State,*(Directory/TEXT("world270-state.json")));
            Check(TEXT("second process restored campaign"),State==Json(G.Session.Data())&&G.Session.Dock()==TEXT("relay"));
        }
    }
    auto Context=[&](bool Crown=true){
        auto Id=G.LocalSceneContext();
        for(const auto& Group:Test.StationPieces)for(auto C:Group.Value){
            const bool Show=Group.Key==Id&&(Crown||!C->GetStaticMesh()->GetName().Contains(TEXT("ApproachCrown")));
            C->SetVisibility(Show);
        }
        for(auto& Sign:Test.Signs)Sign.Value->SetVisibility(Sign.Key==Id);
    };
    auto Step=[&](){R.Simulate(.1f);Context();if(P.External)P.UpdateOrbit(.1f);};
    auto Until=[&](TFunctionRef<bool()> Reached){
        for(int I=0;I<16000&&!Reached()&&!G.Flight.SaveFailed;++I)Step();
        return Reached()&&!G.Flight.SaveFailed;
    };
    // After reopening, compare a real cooked antenna's automatic LOD to each
    // forced LOD at three fixed distances. The first frame is normal gameplay.
    int Count=Phase==31?12:15;
    if(!Passed)return Result();
    if(Test.View==Count){
        if(Phase==31){
            Check(TEXT("approach checkpoint persisted"),G.PrepareExit());
            Check(TEXT("record state before independent reopen"),FFileHelper::SaveStringToFile(Json(G.Session.Data()),*(Directory/TEXT("world270-state.json"))));
        }
        return Result();
    }
    const int Part=Test.View%6;
    const bool LodView=Phase==32&&Test.View>0&&Test.View<=12;
    const bool GlassView=Phase==32&&Test.View>=13;
    const int Range=LodView?(Test.View-1)/4:-1;
    const int Forced=LodView?(Test.View-1)%4:-1;
    const FString Station=!GlassView&&(Phase==32||Test.View>=6)?TEXT("relay"):TEXT("meadow");
    if(Test.Warmup==0){
        if(Phase==31){
            if(Part==0){
                P.EnableFlightCameraCandidate(false);
                if(G.Session.Stage()==TEXT("settled"))R.Execute(TEXT("act:next"));
                R.Execute(FString(TEXT("port:"))+Station);
                R.Execute(TEXT("order:bulk"));R.Execute(TEXT("act:accept"));R.Execute(TEXT("act:load"));
                Check(TEXT("normal cargo loaded"),Until([&](){return !G.Cargo.Busy();})&&G.Session.Stage()==TEXT("rendezvous"));
                Check(TEXT("navigation uses bound C"),Press(P,EKeys::C)&&G.Flight.Cruise);
            }
            if(Part==1)P.EnableFlightCameraCandidate(true);
            if(Part<=1){
                const float Limit=Part==0?181.f:96.f;
                Check(TEXT("actual approach at requested distance"),Until([&](){return !G.Flight.State.StellarTransfer&&G.Flight.State.Dock.IsEmpty()&&G.Flight.State.SceneContext==Station&&G.Flight.Distance()<Limit&&G.Flight.Distance()>10;}));
            }
            if(Part==4)Check(TEXT("align and dock via existing navigator"),Until([&](){return G.Session.Dock()==Station;})&&G.Flight.Distance()<.05);
            if(Part==5){R.Execute(TEXT("act:deliver"));Check(TEXT("cargo completes at destination"),Until([&](){return !G.Cargo.Busy();})&&G.Session.Stage()==TEXT("settled"));}
        }
        if(GlassView&&Test.View==13){
            R.Execute(TEXT("port:meadow"));
            Check(TEXT("depart on existing free-flight route"),Press(P,EKeys::C)&&G.Flight.Cruise);
            Check(TEXT("greenhouse in actual Meadow approach context"),Until([&](){return !G.Flight.State.StellarTransfer&&G.LocalSceneContext()==Station&&G.Flight.Distance()<181.f;}));
        }
        Context(Phase!=31||Part!=3);
        if(Part==4||Phase==32)P.EnableFlightCameraCandidate(false);
        P.UpdateOrbit();
        if(Phase==31&&(Part==2||Part==3)){
            // Fixed station-space diagnostic pair, with the same player viewport,
            // exposure, station geometry and HUD. This is not a chase camera.
            const auto Port=AWayfarerWorld::Port(Station);
            const auto FrameToWorld=Test.Frame->GetComponentTransform();
            const auto Eye=FrameToWorld.TransformPosition(Port+FVector(14500,-1400,3900));
            const auto Aim=FrameToWorld.TransformPosition(Port+FVector(4000,0,2730));
            P.Camera->SetWorldLocationAndRotation(Eye,(Aim-Eye).Rotation());
        }
        if(GlassView){
            auto Found=Test.StationPieces[Station].FindByPredicate([](const auto C){return C->GetStaticMesh()->GetName()==TEXT("SM_W02_Meadow_GreenhouseA_Glass");});
            if(!Check(TEXT("greenhouse transparent witness"),Found!=nullptr))return Result();
            auto Glass=*Found;const auto Aim=Glass->Bounds.Origin;
            const auto Outward=Test.Frame->GetComponentQuat().RotateVector(FVector(.32,1.,.28).GetSafeNormal());
            const auto Eye=Aim+Outward*(2.85*Glass->Bounds.SphereRadius);
            Glass->SetVisibility(Test.View==13);P.Camera->SetWorldLocationAndRotation(Eye,(Aim-Eye).Rotation());
        }
        if(LodView){
            auto Found=Test.StationPieces[Station].FindByPredicate([](const auto C){return C->GetStaticMesh()->GetName()==TEXT("SM_W02_Relay_DishA");});
            if(!Check(TEXT("fixed LOD witness antenna"),Found!=nullptr))return Result();
            auto Dish=*Found;
            static const double RadiusMultipliers[]={4.,30.,120.};
            const auto Offset=Test.Frame->GetComponentQuat().RotateVector(FVector(1.,-.28,.37).GetSafeNormal());
            const auto Aim=Dish->Bounds.Origin;
            const auto Eye=Aim+Offset*(Dish->Bounds.SphereRadius*RadiusMultipliers[Range]);
            Dish->SetForcedLodModel(Forced); // 0 auto; 1,2,3 = LOD0,1,2
            P.Camera->SetWorldLocationAndRotation(Eye,(Aim-Eye).Rotation());
        }
        if(PC)PC->PlayerCameraManager->UpdateCamera(0);
        if(!Check(TEXT("station visible in local context"),G.LocalSceneContext()==Station&&Test.StationPieces[Station][0]->IsVisible()))return Result();
    }
    ++Test.Warmup;
    const FString Name=FString::Printf(TEXT("station-%02d-%02d.png"),Phase,Test.View);
    const FString Path=Directory/Name;
    if(!Test.WaitingForImage&&Test.Warmup==65){
        const FVector Eye=P.Camera->GetComponentLocation();
        auto Sign=Test.Signs[Station];FVector2D Screen;bool Projected=PC->ProjectWorldLocationToScreen(Sign->GetComponentLocation(),Screen);
        auto Image=Make({{"file",Name},{"port",Station},{"distanceM",G.Flight.Distance()},{"dock",G.Session.Dock()},
            {"crownOn",Phase!=31||Part!=3},{"diagnostic",GlassView||LodView||(Phase==31&&(Part==2||Part==3))},{"glassView",GlassView},{"glassOn",GlassView&&Test.View==13},{"lodRange",Range},{"forcedLodModel",Forced},{"cameraCandidate",P.FlightCameraCandidate},{"cameraPenetrating",P.OrbitStartPenetrating},
            {"signProjected",Projected},{"signPixel",Projected?Array({Screen.X,Screen.Y}):List()},
            {"signTargetReady",Sign->GetRenderTarget()!=nullptr},{"eyeCm",Array({Eye.X,Eye.Y,Eye.Z})},{"forward",P.Camera->GetForwardVector().ToString()},{"stage",G.Session.Stage()}});
        if(LodView){
            const auto RenderData=Test.Witness->GetStaticMesh()->GetRenderData();
            Image->SetArrayField(TEXT("cookedScreenSizes"),Array({RenderData->ScreenSize[0].GetValue(),RenderData->ScreenSize[1].GetValue(),RenderData->ScreenSize[2].GetValue()}));
            Image->SetNumberField(TEXT("renderThreadProxyLOD"),Test.Observer->Selected.Load());
            Image->SetNumberField(TEXT("renderViewSamples"),Test.Observer->Samples.Load());
            Check(TEXT("primary rendered view has valid LOD observation"),Test.Observer->Samples.Load()>0&&Test.Observer->Selected.Load()>=0);
            if(Forced>0)Check(TEXT("forced LOD positive control"),Test.Observer->Selected.Load()==Forced-1);
        }
        Test.Images.Add(V(Image).Data);
        FScreenshotRequest::RequestScreenshot(Path,true,false);Test.WaitingForImage=true;
    }
    if(Test.WaitingForImage&&IFileManager::Get().FileSize(*Path)>1024){
        ShotPath=Path;Test.View++;Test.Warmup=0;Test.WaitingForImage=false;
    }else if(Test.Warmup>320){Check(TEXT("player viewport capture timed out"),false);return Result();}
    return nullptr;
}
