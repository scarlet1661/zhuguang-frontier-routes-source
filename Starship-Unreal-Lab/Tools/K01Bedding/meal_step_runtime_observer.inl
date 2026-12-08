    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){
        static UStaticMeshComponent* Parts[5]={};
        static FTransform Rest[5];
        const TCHAR* Ids[]={TEXT("part_01362"),TEXT("part_00180"),TEXT("part_00181"),TEXT("part_01335"),TEXT("part_00171")};
        FTransform Ship=R.Ship->GetActorTransform();
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("resume mess berth")))return Result(false);
            if(Pilot.Seated)Pilot.ToggleSeat();
            Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);
            G.SetPresentationView(false,false);R.RefreshInput();Loaded=Clone(G.Session.Data());
            Ship=R.Ship->GetActorTransform();
            for(TActorIterator<AActor> It(R.GetWorld());It;++It)for(int I=0;I<UE_ARRAY_COUNT(Parts);++I){
                if(!It->ActorHasTag(Ids[I]))continue;
                Parts[I]=Cast<UStaticMeshComponent>(It->GetRootComponent());
                if(Parts[I])Rest[I]=Parts[I]->GetComponentTransform().GetRelativeTransform(Ship);
            }
            for(auto* Part:Parts)if(!Need(Part!=nullptr,TEXT("cabinet, table and kitchen parts loaded")))return Result(false);
            ActionsDone=true;
            return {};
        }
        const bool Open=Step>=3&&Step<=5;
        const bool Command=Step==2||Step==5;
        const FVector Pivot(388.4,208.2,6.0);
        const FQuat Turn(FVector::UpVector,FMath::DegreesToRadians(Open?84.:0.));
        FVector Eye(145,24,145),Aim(233,249,80);
        float Fov=68.f;
        if(Step==1){Eye=FVector(175,81,103);Aim=FVector(299,214,83);Fov=60;}
        if(Step==3){Eye=FVector(322,83,108);Aim=FVector(354,234,43);Fov=64;}
        if(Command){
            Eye=FVector(327,87,128);
            Aim=Pivot+Turn.RotateVector(FVector(328.35,209.04,66.15)-Pivot);
        }
        const FRotator Facing=Ship.TransformRotation((Aim-Eye).Rotation().Quaternion()).Rotator();
        const FVector Body=Command?Eye-FVector(0,0,70):FVector(311,74,85);
        Pilot.SetActorLocation(Ship.TransformPosition(Body),false,nullptr,ETeleportType::TeleportPhysics);
        PC->SetControlRotation(Facing);
        Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(Eye),Facing);
        Pilot.Camera->SetFieldOfView(Fov);
        R.Cabin->Apply(G,1.f/60,R.VesselBoardingExtension());R.RefreshInput();
        if(++Warm<80)return {};
        for(int I=0;I<UE_ARRAY_COUNT(Parts);++I){
            FTransform Expected=Rest[I];
            if(I==0){
                Expected.SetLocation(Pivot+Turn.RotateVector(Rest[I].GetLocation()-Pivot));
                Expected.SetRotation(Turn*Rest[I].GetRotation());
            }
            const FTransform Actual=Parts[I]->GetComponentTransform().GetRelativeTransform(Ship);
            if(!Need(Actual.GetLocation().Equals(Expected.GetLocation(),.14)&&
                     Actual.GetRotation().AngularDistance(Expected.GetRotation())<.003&&
                     Actual.GetScale3D().Equals(Expected.GetScale3D(),.0001),
                     *FString::Printf(TEXT("step %d independent pose %s actual %s want %s"),
                     Step,Ids[I],*Actual.ToHumanReadableString(),*Expected.ToHumanReadableString())))return Result(false);
        }
        if(!Need(!R.Cabin->GalleyDoorIsOpen(TEXT("galley_fridge"))&&!R.Cabin->GalleyDoorIsOpen(TEXT("galley_oven")),
                TEXT("cabinet independent from other galley doors")))return Result(false);
        if(Command){
            const FString Found=R.InteractionTarget();
            if(Found!=TEXT("galley_cabinet")){
                FHitResult Hit;FCollisionQueryParams Trace;Trace.AddIgnoredActor(&Pilot);
                const FVector Camera=Pilot.Camera->GetComponentLocation();
                R.GetWorld()->LineTraceSingleByChannel(Hit,Camera,Camera+Pilot.GetViewRotation().Vector()*220,ECC_Visibility,Trace);
                Need(false,*FString::Printf(TEXT("step %d found %s hit %s/%s at %s eye %s aim %s view %s"),
                     Step,*Found,*GetNameSafe(Hit.GetActor()),*GetNameSafe(Hit.GetComponent()),
                     *Ship.InverseTransformPosition(Hit.ImpactPoint).ToString(),*Eye.ToString(),*Aim.ToString(),*Pilot.GetViewRotation().ToString()));
                return Result(false);
            }
            if(!Need(Press(Pilot,EKeys::E)&&R.Cabin->GalleyDoorIsOpen(Found)==(Step==2),TEXT("bound E operated mess cabinet")))return Result(false);
        }else if(Step<6){
            if(!Pending){
                Name=Step==0?TEXT("meal-closed.png"):Step==1?TEXT("joint.png"):Step==3?TEXT("cabinet-open.png"):TEXT("meal-open.png");
                Images.Add(V(Make({{"file",Name},{"cameraLocal",Eye.ToString()},{"targetLocal",Aim.ToString()},
                    {"rotation",(Aim-Eye).Rotation().ToString()},{"fov",Fov},{"cabinetDeg",Open?84:0}})).Data);
                ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
            }
            if(IFileManager::Get().FileSize(*ShotPath)<=1024)return {};
            Pending=false;
        }
        if(++Step==7){
            auto M=Result(true);
            Set(M,"normalEntry",true);Set(M,"actualBoundE",true);Set(M,"cabinetReturned",true);Set(M,"independentDoors",true);
            Set(M,"syntheticCargoLayout",false);
            return M;
        }
        Warm=0;return {};
    }
