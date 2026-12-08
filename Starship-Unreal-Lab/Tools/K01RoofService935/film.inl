if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){
        static bool Stood=false,Opened=false,Returned=false;
        static double MinGap=1.e9,LastStride=0.;
        static const FVector Walk[]={@WALK@};
        static const FVector Foot(365,-474,-161.5),Top=Walk[0];
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("resume ordinary Shipping berth")))return Result(false);
            Loaded=Clone(G.Session.Data());G.ClosePanel();Pilot.SetExternal(false);G.SetPresentationView(false,Pilot.Seated);
            if(!Need(G.Started&&G.Session.Dock()==TEXT("haven")&&R.Ship&&R.Ship->IsReady(),TEXT("K01 at Haven")))return Result(false);
            R.Ship->SetDocked(true,true);R.Ship->SetLanding(true,true);
            Pilot.Seated=false;Pilot.SetActorTickEnabled(false);Pilot.GetCharacterMovement()->SetComponentTickEnabled(false);
            R.Ship->SetActorTickEnabled(false);R.Ship->RoofExtended=true;R.Ship->RoofBlend=1;R.Ship->RoofPose(1,0,0);
            const FVector Start=R.Ship->GetActorTransform().TransformPosition(Foot+FVector(0,0,89));
            Pilot.SetActorLocation(Start,false);Pilot.Camera->SetRelativeLocation({0,0,76});Pilot.Camera->bUsePawnControlRotation=false;
            ActionsDone=true;
        }
        const FTransform Ship=R.Ship->GetActorTransform();
        float Radius,HH;Pilot.GetSimpleCollisionCylinder(Radius,HH);
        auto Feet=[&](){return Ship.InverseTransformPosition(Pilot.GetActorLocation())-FVector(0,0,HH);};
        auto TraceFailure=[&](const TCHAR* What){
            FFileHelper::SaveStringToFile(FString::Printf(TEXT("%s step=%d foot=%s obstruction=%s travel=%.3f"),What,Step,*Feet().ToString(),*R.Ship->RoofObstruction,R.Ship->RoofTravel),*(Directory/TEXT("route-error.txt")));
            Need(false,What);return Result(false);
        };
        auto WalkPoint=[&](double Alpha){
            double Len=0.;for(int i=1;i<UE_ARRAY_COUNT(Walk);++i)Len+=FVector::Dist(Walk[i-1],Walk[i]);
            double S=FMath::Clamp(Alpha,0.,1.)*Len;
            for(int i=1;i<UE_ARRAY_COUNT(Walk);++i){double D=FVector::Dist(Walk[i-1],Walk[i]);if(S<=D)return FMath::Lerp(Walk[i-1],Walk[i],S/D);S-=D;}
            return Walk[UE_ARRAY_COUNT(Walk)-1];
        };
        if(!Warm){
            if(Step==5||Step==212){if(!R.Ship->BeginRoofClimb(&Pilot))return TraceFailure(TEXT("F10 climb entry rejected"));}
            FVector From=Feet();
            for(int k=1;k<=5;++k){
                double T=(Step-1+k/5.);
                R.Ship->MoveRoofClimber(1./60.);
                if((Step>=88&&Step<=126)||(Step>=171&&Step<=209)){
                    double Alpha=Step<150?(T-87)/39.:1.-(T-170)/39.;
                    const FVector Dest=WalkPoint(Alpha);
                    auto* Move=Pilot.GetCharacterMovement();
                    Move->FindFloor(Pilot.GetActorLocation(),Move->CurrentFloor,false);
                    if(!Move->CurrentFloor.IsWalkableFloor())return TraceFailure(TEXT("missing walkable surface"));
                    FVector Delta=Dest-Feet();Delta.Z=0;
                    Move->MoveSmooth(Ship.TransformVectorNoScale(Delta)*60.,1.f/60.f);
                    Move->FindFloor(Pilot.GetActorLocation(),Move->CurrentFloor,false);
                    if(!Move->CurrentFloor.IsWalkableFloor())return TraceFailure(TEXT("lost walkable floor"));
                    Move->AdjustFloorHeight();
                    if(FVector::Dist2D(Dest,Feet())>3.)return TraceFailure(TEXT("roof walk horizontal obstruction"));
                }
                FVector F=Feet();
                if(F.Z>245.){
                    // Conservative enclosing circle of the outlet lip, plus the ordinary pawn radius.
                    MinGap=FMath::Min(MinGap,FVector::Dist2D(F,FVector(397,-282,319))-30.25-Radius);
                    if(MinGap<=0)return TraceFailure(TEXT("capsule crossed nozzle rim"));
                }
            }
            LastStride=FVector::Dist(From,Feet());
            if(Step==84){Stood=!R.Ship->RoofClimber.IsValid()&&Feet().Equals(Top,2)&&R.Ship->RoofSupports(&Pilot);if(!Stood)return TraceFailure(TEXT("fixed landing"));}
            if(Step==130||Step==153){if(!R.Ship->ToggleVentCover(&Pilot))return TraceFailure(TEXT("F8 latch reach"));}
            R.Ship->AdvanceVentCover(1./12.);
            if(Step==149){Opened=R.Ship->RoofVentTravel>.999;if(!Opened)return TraceFailure(TEXT("hatch opening"));}
            if(Step==171 && R.Ship->RoofVentTravel>.001)return TraceFailure(TEXT("hatch failed to close"));
            if(Step==290){Returned=Feet().Equals(Foot,2)&&!R.Ship->RoofClimber.IsValid();if(!Returned)return TraceFailure(TEXT("return to ladder foot"));}
        }
        auto Blend=[](double V,double A,double B){double S=FMath::Clamp((V-A)/(B-A),0.,1.);return S*S*(3-2*S);};
        const double T=Step;
        double Yaw=90.+60*Blend(T,49,68)+30*Blend(T,76,88)-90*Blend(T,115,129)-90*Blend(T,163,179)-62*Blend(T,199,218)+152*Blend(T,227,248);
        double Pitch=38.-108*Blend(T,37,55)+43*Blend(T,74,88)-46*Blend(T,113,130)+40*Blend(T,164,179)-31*Blend(T,202,217)+61*Blend(T,237,261);
        // Character's ordinary camera mount and in-game field of view, only look direction is scripted.
        FRotator Angle=Ship.TransformRotation(FRotator(Pitch,Yaw,0).Quaternion()).Rotator();
        const FVector Eye=Pilot.GetActorLocation()+FVector(0,0,76);
        Pilot.Camera->SetWorldRotation(Angle);Pilot.Camera->SetFieldOfView(76);PC->PlayerCameraManager->UpdateCamera(0);
        if(++Warm<(Step?2:45))return {};
        if(!Pending){
            auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
            if(!Need(VC&&VC->Viewport,TEXT("viewport")))return Result(false);
            FSceneViewFamilyContext Fam(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
            FVector Actual;FRotator Rot;auto* View=LP->CalcSceneView(&Fam,Actual,Rot,VC->Viewport);
            if(!View||!Actual.Equals(Eye,.25)||!Rot.Equals(Angle,.05))return TraceFailure(TEXT("pawn camera registration"));
            int32 W,H;PC->GetViewportSize(W,H);Name=FString::Printf(TEXT("walk-%03d.png"),Step);
            Images.Add(V(Make({{"file",Name},{"camera",Actual.ToString()},{"rotation",Rot.ToString()},{"feet",Feet().ToString()},
                {"vpWidth",W},{"vpHeight",H},{"stood",Stood},{"opened",Opened},{"returned",Returned},
                {"hatch",R.Ship->RoofVentTravel},{"strideCm",LastStride},{"minNozzleClearanceCm",MinGap}})).Data);
            ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,false,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};return TraceFailure(TEXT("image flush"));}
        Warm=0;Pending=false;
        if(++Step==292){auto M=Result(true);Set(M,"normalEntry",true);Set(M,"syntheticCargoLayout",false);return M;}
        return {};
    }
