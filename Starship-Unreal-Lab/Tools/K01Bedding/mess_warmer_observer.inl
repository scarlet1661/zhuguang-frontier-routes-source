    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){
        static UStaticMeshComponent* Wall=nullptr;
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("resume mess warmer")))return Result(false);
            if(Pilot.Seated)Pilot.ToggleSeat();
            Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);
            G.SetPresentationView(false,false);R.RefreshInput();Loaded=Clone(G.Session.Data());
            for(TActorIterator<AActor> It(R.GetWorld());It;++It)if(It->ActorHasTag(TEXT("part_00197"))){
                Wall=Cast<UStaticMeshComponent>(It->GetRootComponent());break;
            }
            if(!Need(Wall&&Wall->GetMaterialIndex(TEXT("K01_WarmerIndicator"))!=INDEX_NONE&&!R.Cabin->IsWarmerOn(),TEXT("warmer mesh and default off")))return Result(false);
            ActionsDone=true;return {};
        }
        const bool Command=Step==2||Step==4;
        FVector Eye(273,153,147),Aim(308,219,77);float Fov=67.f;
        if(Command){Eye=FVector(289,151,143);Aim=FVector(289,213,88.7);}
        if(Step==0){Eye=FVector(145,24,145);Aim=FVector(233,249,80);Fov=68.f;}
        const auto Ship=R.Ship->GetActorTransform();
        const FRotator Facing=Ship.TransformRotation((Aim-Eye).Rotation().Quaternion()).Rotator();
        const FVector Body=Command?Eye-FVector(0,0,70):FVector(311,74,85);
        Pilot.SetActorLocation(Ship.TransformPosition(Body),false,nullptr,ETeleportType::TeleportPhysics);
        PC->SetControlRotation(Facing);Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(Eye),Facing);
        Pilot.Camera->SetFieldOfView(Fov);R.Cabin->Apply(G,1.f/60,R.VesselBoardingExtension());R.RefreshInput();
        if(++Warm<80)return {};
        auto* Diffuser=FindObjectFast<UStaticMeshComponent>(R.Cabin.Get(),FName(TEXT("MessWarmerDiffuser")));
        if(!Need(Diffuser!=nullptr,TEXT("installed warmer diffuser")))return Result(false);
        const FVector LensCenter=Ship.InverseTransformPosition(Diffuser->GetComponentLocation());
        if(!Need(LensCenter.Equals(FVector(296,213,87.47),.1),TEXT("diffuser centered on the metal bezel")))return Result(false);
        auto* Material=Diffuser->GetMaterial(0);
        auto VerifyLens=[&](bool On){
            float Gain=-1.f;
            return Material&&Diffuser->IsVisible()==On&&Material->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Intensity")),Gain)&&
                R.Cabin->IsWarmerOn()==On&&FMath::IsNearlyEqual(Gain,On?24.f:0.f);
        };
        if(Command){
            const auto Found=R.InteractionTarget();
            if(!Need(Found==TEXT("mess_warmer"),*FString::Printf(TEXT("knob E target: %s"),*Found))||
               !Need(Press(Pilot,EKeys::E)&&VerifyLens(Step==2),TEXT("bound E toggled indicator")))return Result(false);
        }else{
            if(!Need(VerifyLens(Step==3),TEXT("lens intensity at photograph")))return Result(false);
            if(!Pending){
                Name=Step==0?TEXT("meal-closed.png"):Step==1?TEXT("warmer-off.png"):TEXT("warmer-on.png");
                FVector2D Pixel;
                if(!Need(PC->ProjectWorldLocationToScreen(Diffuser->GetComponentLocation(),Pixel),TEXT("indicator projection")))return Result(false);
                Images.Add(V(Make({{"file",Name},{"cameraLocal",Eye.ToString()},{"targetLocal",Aim.ToString()},
                    {"fov",Fov},{"rotation",(Aim-Eye).Rotation().ToString()},{"warmerOn",Step==3},
                    {"indicatorX",Pixel.X},{"indicatorY",Pixel.Y},{"lensIntensity",Step==3?24:0},
                    {"diffuserCenter",LensCenter.ToString()},{"diffuserVisible",Diffuser->IsVisible()}})).Data);
                ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
            }
            if(IFileManager::Get().FileSize(*ShotPath)<=1024)return {};
            Pending=false;
        }
        Warm=0;
        if(++Step==5){
            auto M=Result(true);Set(M,"normalEntry",true);Set(M,"actualBoundE",true);
            Set(M,"returnedOff",!R.Cabin->IsWarmerOn());return M;
        }
        return {};
    }
