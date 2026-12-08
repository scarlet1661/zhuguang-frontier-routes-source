    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){
        static UStaticMeshComponent* Pieces[6]={};
        static USpotLightComponent* ShelfLight=nullptr;
        static FTransform Rest[6];
        const TCHAR* Ids[]={TEXT("part_01335"),TEXT("part_00171"),TEXT("part_00199"),
            TEXT("part_00162"),TEXT("part_00178"),TEXT("part_01345")};
        FTransform Ship=R.Ship->GetActorTransform();
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("resume isolated berth")))return Result(false);
            if(Pilot.Seated)Pilot.ToggleSeat();
            Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);
            G.SetPresentationView(false,false);R.RefreshInput();Loaded=Clone(G.Session.Data());
            Ship=R.Ship->GetActorTransform();
            for(TActorIterator<AActor> It(R.GetWorld());It;++It)for(int I=0;I<6;++I)if(It->ActorHasTag(Ids[I])){
                Pieces[I]=Cast<UStaticMeshComponent>(It->GetRootComponent());
                if(Pieces[I])Rest[I]=Pieces[I]->GetComponentTransform().GetRelativeTransform(Ship);
            }
            for(auto* Piece:Pieces)if(!Need(Piece!=nullptr,TEXT("door and fixed kitchen parts loaded")))return Result(false);
            TArray<USpotLightComponent*> Lights;R.Cabin->GetComponents(Lights);
            for(auto* L:Lights)if(L->GetFName()==FName(TEXT("GalleyFridgeShelfLight")))ShelfLight=L;
            if(!Need(ShelfLight!=nullptr,TEXT("refrigerator liner lamp mounted")))return Result(false);
            if(!Need(ShelfLight->IntensityUnits==ELightUnits::Candelas && FMath::IsNearlyEqual(ShelfLight->Intensity,2.5f),
                TEXT("refrigerator liner lamp calibrated to 2.5 cd")))return Result(false);
            ActionsDone=true;return {};
        }
        const bool Fridge=Step>=2&&Step<=6;
        const bool Oven=Step>=3&&Step<=7;
        const bool Command=Step==1||Step==2||Step==6||Step==7;
        const bool FridgeCommand=Step==1||Step==6;
        const bool Open=Step==1||Step==2;
        const FVector FridgePivot(-153.7,-196.45,46.4),OvenPivot(-101.7,-195.7,21.);
        const FQuat Turns[]={FQuat(FVector::UpVector,FMath::DegreesToRadians(Fridge?-88.:0.)),
                             FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Oven?-87.:0.))};
        FVector Eye(-61,32,141),Aim(-64,-211,115);
        float Fov=76.f;
        if(Command){
            const int I=FridgeCommand?0:1;
            const auto Pivot=I?OvenPivot:FridgePivot;
            const FVector Handle=I?FVector(-101.7,-192.56,69.98):FVector(-184.23,-192.65,100.);
            Eye=I?FVector(-91,-78,154):FVector(-143,-80,152);
            Aim=Pivot+Turns[I].RotateVector(Handle-Pivot);
        }
        if(Step==4){Eye=FVector(-186,-35,120);Aim=FVector(-169,-205,94);Fov=74;}
        if(Step==5){Eye=FVector(-61,-84,123);Aim=FVector(-105,-211,44);Fov=64;}
        const FRotator Facing=Ship.TransformRotation((Aim-Eye).Rotation().Quaternion()).Rotator();
        // The movable walking capsule remains in the aisle outside both door swings.
        const FVector Body=Command?Eye-FVector(0,0,70):FVector(-96,-72,89);
        Pilot.SetActorLocation(Ship.TransformPosition(Body),false,nullptr,ETeleportType::TeleportPhysics);
        PC->SetControlRotation(Facing);
        Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(Eye),Facing);
        Pilot.Camera->SetFieldOfView(Fov);
        R.Cabin->Apply(G,1.f/60,R.VesselBoardingExtension());R.RefreshInput();
        if(++Warm<80)return {};
        if(!Need(ShelfLight->IsVisible()==Fridge,TEXT("interior lamp follows only refrigerator door")))return Result(false);
        for(int I=0;I<6;++I){
            FTransform Expected=Rest[I];
            if(I<2){
                const auto Pivot=I?OvenPivot:FridgePivot;
                Expected.SetLocation(Pivot+Turns[I].RotateVector(Rest[I].GetLocation()-Pivot));
                Expected.SetRotation(Turns[I]*Rest[I].GetRotation());
            }
            FTransform Actual=Pieces[I]->GetComponentTransform().GetRelativeTransform(Ship);
            if(!Need(Actual.GetLocation().Equals(Expected.GetLocation(),.14)&&
                     Actual.GetRotation().AngularDistance(Expected.GetRotation())<.003&&
                     Actual.GetScale3D().Equals(Expected.GetScale3D(),.0001),
                     *FString::Printf(TEXT("step %d independent transform %s actual %s want %s"),
                        Step,Ids[I],*Actual.ToHumanReadableString(),*Expected.ToHumanReadableString())))return Result(false);
        }
        if(Command){
            const FString Wanted=FridgeCommand?TEXT("galley_fridge"):TEXT("galley_oven");
            const FString Found=R.InteractionTarget();
            if(Found!=Wanted){
                FHitResult H;FCollisionQueryParams Q;Q.AddIgnoredActor(&Pilot);
                const FVector Camera=Pilot.Camera->GetComponentLocation();
                R.GetWorld()->LineTraceSingleByChannel(H,Camera,Camera+Pilot.GetViewRotation().Vector()*220,ECC_Visibility,Q);
                Need(false,*FString::Printf(TEXT("step %d wanted %s found %s; hit %s/%s at %s; start %s; target %s; viewed %s"),
                    Step,*Wanted,*Found,*GetNameSafe(H.GetActor()),*GetNameSafe(H.GetComponent()),
                    *Ship.InverseTransformPosition(H.ImpactPoint).ToString(),*Eye.ToString(),*Aim.ToString(),*Pilot.GetViewRotation().ToString()));
                return Result(false);
            }
            if(!Need(Press(Pilot,EKeys::E)&&R.Cabin->GalleyDoorIsOpen(Wanted)==Open,TEXT("normal bound E toggled selected appliance")))return Result(false);
        }else if(Step!=8){
            if(!Pending){
                Name=Step==0?TEXT("galley-closed.png"):Step==3?TEXT("galley-open.png"):Step==4?TEXT("fridge-open.png"):TEXT("oven-open.png");
                Images.Add(V(Make({{"file",Name},{"cameraLocal",Eye.ToString()},{"targetLocal",Aim.ToString()},
                    {"rotation",(Aim-Eye).Rotation().ToString()},{"fov",Fov},{"fridgeDeg",Fridge?88:0},{"ovenDeg",Oven?87:0},
                    {"fridgeLightVisible",ShelfLight->IsVisible()},{"fridgeLightCd",ShelfLight->Intensity}})).Data);
                ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
            }
            if(IFileManager::Get().FileSize(*ShotPath)<=1024)return {};
            Pending=false;
        }
        if(++Step==9){
            auto M=Result(true);Set(M,"normalEntry",true);Set(M,"actualBoundE",true);Set(M,"independentDoors",true);
            Set(M,"bothDoorsReturned",true);Set(M,"syntheticCargoLayout",false);
            return M;
        }
        Warm=0;return {};
    }
