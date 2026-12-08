if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))) {
        static bool Departed=false;
        static int SimSteps=0;
        if (!ActionsDone) {
            if (!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("resume private K01 berth"))) return Result(false);
            Loaded=Clone(G.Session.Data());
            G.ClosePanel();
            Pilot.SetExternal(true);
            G.SetPresentationView(true,Pilot.Seated);
            Pilot.SetActorTickEnabled(false);
            if (!Need(G.Session.Dock()==TEXT("haven")&&!R.VesselPlayerRoot.IsValid(),TEXT("K01 at haven"))) return Result(false);
            ActionsDone=true;
        }
        if (!Departed) {
            if (!Need(Press(Pilot,EKeys::C),TEXT("normal launch command"))) return Result(false);
            Departed=true;
        }
        const FVector Eye(-3000,2100,1000),Aim(-87.6000028336739,42.01416347560257,123.39310599491);
        const FRotator Angle=(Aim-Eye).Rotation();
        Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Eye,Angle);
        Pilot.Camera->SetFieldOfView(64.f);
        PC->PlayerCameraManager->UpdateCamera(0);
        if (!Applied) {
            for(int J=0;J<36;++J){
                R.Simulate(.02f);
                ++SimSteps;
                if(G.Flight.MainDriveOrder>.12 && G.Flight.State.Dock.IsEmpty() && !G.Flight.SaveFailed){
                    R.UpdateFlightVisuals(0);
                    if (R.FlightVisuals) {
                        const auto Motors=A(R.FlightVisuals->Inspect(),"motors");
                        if(Motors.Num()==2 && B(Motors[0]->AsObject(),"visible") && B(Motors[1]->AsObject(),"visible")){
                            Applied=true;break;
                        }
                    }
                }
            }
            if(!Need(SimSteps<24000,TEXT("departure reaches positive real main drive order")))return Result(false);
            if(!Applied)return {};
        }
        R.UpdateFlightVisuals(0);
        if(++Warm<75)return {};
        if(!Pending){
            const auto Motors=A(R.FlightVisuals->Inspect(),"motors");
            if(!Need(Motors.Num()==2 && B(Motors[0]->AsObject(),"coreDriven") && B(Motors[1]->AsObject(),"coreDriven"),
                     TEXT("both live legacy drive cores bound")))return Result(false);
            auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
            if(!Need(VC&&VC->Viewport,TEXT("Shipping viewport")))return Result(false);
            FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
            FVector EyeActual; FRotator RotActual;
            auto* View=LP->CalcSceneView(&Family,EyeActual,RotActual,VC->Viewport);
            if(!Need(View && EyeActual.Equals(Eye,.1) && RotActual.Equals(Angle,.02),TEXT("original stern view")))return Result(false);
            const auto& PP=View->FinalPostProcessSettings;
            Name=TEXT("stern-powered.png");
            Images.Add(V(Make({{"file",Name},{"camera",EyeActual.ToString()},{"rotation",RotActual.ToString()},
                {"fov",Pilot.Camera->FieldOfView},{"vpWidth",VC->Viewport->GetSizeXY().X},{"vpHeight",VC->Viewport->GetSizeXY().Y},
                {"exposure",Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},
                {"order",G.Flight.MainDriveOrder},{"motors",Motors},{"simulationSteps",SimSteps}})).Data);
            ShotPath=Directory/Name; FScreenshotRequest::RequestScreenshot(ShotPath,true,false); Pending=true; return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("screenshot flush"));return Result(false);}
        auto M=Result(true);Set(M,"normalEntry",true);Set(M,"actualThrust",true);Set(M,"syntheticCargoLayout",false);
        return M;
    }
