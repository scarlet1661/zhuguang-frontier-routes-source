        const bool Detail=Step>=217 && Step<302,ShowHands=Step>=302,Side=Step>=318;
        const int Frame=Step-(Side?318:ShowHands?302:Detail?217:0);
        const double Time=ShowHands?6.8+1.1*Frame/15.:Detail?5.6+Frame/12.:Frame/12.;
        R.Stations->SetFlightPose(G.NavigationPosition(),G.NavigationRotation());
        static double PalmError=-1;
        if(!Warm){
            if(!Need(R.Ship&&R.Ship->IsReady(),TEXT("K01 ready")))return Result(false);
            if(!Step){R.Ship->SetActorTickEnabled(false);R.Ship->SetDocked(false,true);R.Ship->SetLanding(true,true);}
            R.Ship->InspectService(Time);
            PalmError=R.Ship->InspectServiceOperator(ShowHands);
        }
        const FVector Eye=Side?FVector(288,-498,189):FVector(1821,-1639,-152);
        const FVector Aim=Side?FVector(144,-405,207):Detail?FVector(208,-382,203):FVector(-15,0,72);
        const FRotator Angle=(Aim-Eye).Rotation();
        Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Angle);
        Pilot.Camera->SetFieldOfView(Detail?14.f:Side?45.f:56.f);PC->PlayerCameraManager->UpdateCamera(0);
        if(++Warm<(Step==0?90:4))return {};
        if(!Pending){
            auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
            if(!Need(VC&&VC->Viewport,TEXT("ordinary rendered viewport")))return Result(false);
            FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
            FVector ActualEye;FRotator ActualAngle;auto* View=LP->CalcSceneView(&Family,ActualEye,ActualAngle,VC->Viewport);
            if(!Need(View&&ActualEye.Equals(Eye,.2)&&ActualAngle.Equals(Angle,.05),TEXT("original port-side camera")))return Result(false);
            const auto& PP=View->FinalPostProcessSettings;
            auto Exposure=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
            int Found=0;int32 Width=0,Height=0;PC->GetViewportSize(Width,Height);
            TArray<UStaticMeshComponent*> Parts;R.Ship->GetComponents(Parts);auto Positions=Make({});
            for(auto* C:Parts)if(C->GetName().StartsWith(TEXT("PortService"))&&C->GetStaticMesh()){
                Positions->SetStringField(C->GetName(),C->GetRelativeLocation().ToString());++Found;}
            float Radius,HalfHeight;Pilot.GetSimpleCollisionCylinder(Radius,HalfHeight);
            Name=FString::Printf(TEXT("%s-%03d.png"),Side?TEXT("hands"):ShowHands?TEXT("grip"):Detail?TEXT("detail"):TEXT("service"),Frame);
            Images.Add(V(Make({{"file",Name},{"camera",ActualEye.ToString()},{"rotation",ActualAngle.ToString()},
                {"fov",Pilot.Camera->FieldOfView},{"exposure",Exposure},{"seconds",Time},{"parts",Positions},{"found",Found},
                {"platformSupport",R.Ship->InspectServiceStand(Radius,HalfHeight)},{"radiusCm",Radius},{"halfHeightCm",HalfHeight},
                {"palmErrorCm",PalmError},{"vpWidth",Width},{"vpHeight",Height}})).Data);
            ShotPath=Directory/Name; FScreenshotRequest::RequestScreenshot(ShotPath,false,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("image flush"));return Result(false);}
        Warm=0;Pending=false;
        if(++Step==334){auto M=Result(true);Set(M,"normalEntry",true);Set(M,"syntheticCargoLayout",false);return M;}
        return {};
    }

