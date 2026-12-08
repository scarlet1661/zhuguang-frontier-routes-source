    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))) {
        struct FLivingPhoto {
            const TCHAR* File;
            FVector Eye;
            FVector Aim;
            float Fov;
            bool AppliancesOpen;
            bool WarmerOn;
        };
        static const FLivingPhoto Photos[] = {
            {TEXT("01-living-aisle.png"), {-181,100,156}, {132,-182,115}, 89.f, false, false},
            {TEXT("02-galley.png"), {-61,32,141}, {-64,-211,115}, 76.f, false, false},
            {TEXT("03-appliances-open.png"), {-61,32,141}, {-64,-211,115}, 76.f, true, false},
            {TEXT("04-fridge.png"), {-186,-35,120}, {-169,-205,94}, 74.f, true, false},
            {TEXT("05-hob-oven.png"), {-61,-84,123}, {-105,-211,44}, 64.f, true, false},
            {TEXT("06-dining.png"), {145,24,145}, {233,249,80}, 68.f, false, false},
            {TEXT("07-serving.png"), {273,153,147}, {308,219,77}, 67.f, false, true},
            {TEXT("08-berth.png"), {0,15,160}, {210,-234,98}, 76.f, false, false},
            {TEXT("09-pillow.png"), {167,-170,138}, {126,-293,88}, 55.f, false, false},
            {TEXT("10-ceiling.png"), {142,-232,105}, {242,-224,245}, 88.f, false, false},
        };
        static AActor* PhotoActor = nullptr;
        static UCameraComponent* Lens = nullptr;
        if (!ActionsDone) {
            if (!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("resume through title screen"))) return Result(false);
            if (Pilot.Seated) Pilot.ToggleSeat();
            Pilot.SetExternal(false);
            Pilot.SetActorTickEnabled(false);
            G.SetPresentationView(false,false);
            R.RefreshInput();
            Loaded=Clone(G.Session.Data());
            PhotoActor=R.GetWorld()->SpawnActor<AActor>();
            if (!Need(PhotoActor!=nullptr,TEXT("living area camera available"))) return Result(false);
            Lens=NewObject<UCameraComponent>(PhotoActor);
            PhotoActor->SetRootComponent(Lens);
            Lens->RegisterComponent();
            Lens->PostProcessSettings=Pilot.Camera->PostProcessSettings;
            Lens->PostProcessBlendWeight=Pilot.Camera->PostProcessBlendWeight;
            Lens->bConstrainAspectRatio=false;
            Lens->Activate();
            ActionsDone=true;
            return {};
        }
        const FLivingPhoto& View=Photos[Step];
        const FTransform Ship=R.Ship->GetActorTransform();
        const FVector EyeWorld=Ship.TransformPosition(View.Eye);
        const FRotator Angle=Ship.TransformRotation((View.Aim-View.Eye).Rotation().Quaternion()).Rotator();
        // Keep the player's body in the clear of the swinging appliance doors;
        // the photographic viewpoint is an independent camera at player height.
        Pilot.SetActorLocation(Ship.TransformPosition(FVector(311,74,85)),false,nullptr,ETeleportType::TeleportPhysics);
        PC->SetControlRotation(Angle);
        for (const TCHAR* Id : {TEXT("galley_fridge"),TEXT("galley_oven")}) {
            if (R.Cabin->GalleyDoorIsOpen(Id)!=View.AppliancesOpen) R.Cabin->ToggleGalleyDoor(Id);
        }
        if (R.Cabin->IsWarmerOn()!=View.WarmerOn) R.Cabin->ToggleWarmer();
        R.Cabin->Apply(G,1.f/60,R.VesselBoardingExtension());
        PhotoActor->SetActorLocationAndRotation(EyeWorld,Angle);
        Lens->SetFieldOfView(View.Fov);
        PC->SetViewTarget(PhotoActor);
        if (++Warm<90) return {};
        if (!Pending) {
            FVector ActualEye;
            FRotator ActualAngle;
            PC->GetPlayerViewPoint(ActualEye,ActualAngle);
            if (!Need(ActualEye.Equals(EyeWorld,.2)&&ActualAngle.Equals(Angle,.05),TEXT("photographed viewpoint matches plan"))) return Result(false);
            const bool Fridge=R.Cabin->GalleyDoorIsOpen(TEXT("galley_fridge"));
            const bool Oven=R.Cabin->GalleyDoorIsOpen(TEXT("galley_oven"));
            if (!Need(Fridge==View.AppliancesOpen && Oven==View.AppliancesOpen && R.Cabin->IsWarmerOn()==View.WarmerOn,
                      TEXT("installed appliances reached the requested display state"))) return Result(false);
            Name=View.File;
            Images.Add(V(Make({{"file",Name},{"cameraLocal",View.Eye.ToString()},{"targetLocal",View.Aim.ToString()},
                {"renderEye",Ship.InverseTransformPosition(ActualEye).ToString()},{"fov",View.Fov},
                {"fridgeOpen",Fridge},{"ovenOpen",Oven},{"warmerOn",R.Cabin->IsWarmerOn()}})).Data);
            ShotPath=Directory/Name;
            FScreenshotRequest::RequestScreenshot(ShotPath,false,false);
            Pending=true;
            return {};
        }
        if (IFileManager::Get().FileSize(*ShotPath)<=1024) {
            if (Warm<300) return {};
            Need(false,*FString::Printf(TEXT("screenshot did not flush: %s"),*Name));
            return Result(false);
        }
        Warm=0;
        Pending=false;
        if (++Step==UE_ARRAY_COUNT(Photos)) {
            PC->SetViewTarget(&Pilot);
            PhotoActor->Destroy();
            PhotoActor=nullptr;
            Lens=nullptr;
            auto M=Result(true);
            Set(M,"normalEntry",true);
            Set(M,"livingAlbum",true);
            Set(M,"syntheticCargoLayout",false);
            return M;
        }
        return {};
    }
