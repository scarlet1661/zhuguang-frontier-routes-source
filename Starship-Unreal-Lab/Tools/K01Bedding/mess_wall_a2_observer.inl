    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){
        static UStaticMeshComponent* Wall=nullptr;
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("resume mess")))return Result(false);
            if(Pilot.Seated)Pilot.ToggleSeat();
            Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);
            G.SetPresentationView(false,false);R.RefreshInput();Loaded=Clone(G.Session.Data());
            for(TActorIterator<AActor> It(R.GetWorld());It;++It){
                if(It->ActorHasTag(TEXT("part_00197"))){Wall=Cast<UStaticMeshComponent>(It->GetRootComponent());break;}
            }
            if(!Need(Wall&&Wall->GetStaticMesh(),TEXT("mess wall mesh loaded")))return Result(false);
            ActionsDone=true;return {};
        }
        const FVector Eyes[]={FVector(145,24,145),FVector(129,202,133)};
        const FVector Aims[]={FVector(233,249,80),FVector(153,292,117)};
        const TCHAR* Names[]={TEXT("meal-closed.png"),TEXT("photo-pocket.png")};
        const float Fovs[]={68.f,48.f};
        const FVector Eye=Eyes[Step],Aim=Aims[Step];
        const FRotator Rotation=(Aim-Eye).Rotation();
        const FTransform Ship=R.Ship->GetActorTransform();
        const FRotator Facing=Ship.TransformRotation(Rotation.Quaternion()).Rotator();
        Pilot.SetActorLocation(Ship.TransformPosition(FVector(311,74,85)),false,nullptr,ETeleportType::TeleportPhysics);
        PC->SetControlRotation(Facing);Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(Eye),Facing);
        Pilot.Camera->SetFieldOfView(Fovs[Step]);R.Cabin->Apply(G,1.f/60,R.VesselBoardingExtension());R.RefreshInput();
        if(++Warm<80)return {};
        if(!Pending){
            Name=Names[Step];
            const auto SlotName=[&](const FName Slot)->FString{
                const int Index=Wall->GetMaterialIndex(Slot);
                return Index==INDEX_NONE?FString():GetPathNameSafe(Wall->GetMaterial(Index));
            };
            Images.Add(V(Make({{"file",Name},{"cameraLocal",Eye.ToString()},{"targetLocal",Aim.ToString()},
                {"rotation",Rotation.ToString()},{"fov",Fovs[Step]},{"print02",SlotName(TEXT("K01_Print02"))},
                {"print03",SlotName(TEXT("K01_Print03"))},{"wallMesh",Wall->GetStaticMesh()->GetPathName()}})).Data);
            ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024)return {};
        Pending=false;Warm=0;
        if(++Step==UE_ARRAY_COUNT(Eyes)){auto M=Result(true);Set(M,"normalEntry",true);return M;}
        return {};
    }
