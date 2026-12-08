    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))) {
        static bool SelectedFrames=false;
        if (!ActionsDone) {
            if (!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("ordinary saved berth entry"))) return Result(false);
            Loaded=Clone(G.Session.Data()); G.ClosePanel();
            Pilot.SetExternal(true); G.SetPresentationView(true,Pilot.Seated);
            Pilot.SetActorTickEnabled(false); ActionsDone=true;
        }
        UStaticMeshComponent* ForwardTrim=nullptr;
        for(TActorIterator<AActor> It(R.GetWorld()); It; ++It) if(It->ActorHasTag(TEXT("part_02484"))) {
            TArray<UStaticMeshComponent*> Children; It->GetComponents(Children);
            for(auto* C:Children) if(C->GetFName()==FName(TEXT("K01ForwardShell829"))) ForwardTrim=C;
        }
        if(!ForwardTrim || !ForwardTrim->GetStaticMesh()) {
            if(++Warm<300) return {};
            Need(false,TEXT("normal K01 forward assembly mounted")); return Result(false);
        }
        if(!SelectedFrames) {
            if(!ForwardTrim->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/K01Windshield831/"))) Step=1;
            Warm=0; SelectedFrames=true; // Reuse the actual two-resolution exterior baseline.
        }
        const auto Ship=R.Ship->GetActorTransform();
        const bool Inside=Step==2;
        FVector Eye;
        FRotator Angle;
        const float HFov=Step==1 ? 50.f : 76.f;
        if(Inside) {
            if(!Warm) {
                Pilot.SetExternal(false);
                if(!Pilot.Seated) {
                    Pilot.SetActorLocation(Ship.TransformPosition(FVector(590,0,92)),false,nullptr,ETeleportType::TeleportPhysics);
                    Pilot.ToggleSeat();
                }
                G.SetPresentationView(false,Pilot.Seated);
                R.RefreshInput(); R.Cabin->Apply(G,0,R.Ship->GetExtension());
            }
            Eye=Ship.TransformPosition(FVector(725,0,187));
            Angle=Ship.Rotator();
            if(!Need(Pilot.Seated && !Pilot.External && Pilot.Camera->GetComponentLocation().Equals(Eye,.2),TEXT("authored K01 eye in occupied pilot seat"))) return Result(false);
        } else {
            Eye=Step==0 ? FVector(1266.192681,2310.751,515.187958) : Ship.TransformPosition(FVector(1480,580,620));
            Angle=Step==0 ? FRotator(-8.435337,-120.825222,0) : (Ship.TransformPosition(FVector(700,30,167))-Eye).Rotation();
            Pilot.Camera->bUsePawnControlRotation=false;
            Pilot.Camera->SetWorldLocationAndRotation(Eye,Angle); Pilot.Camera->SetFieldOfView(HFov);
        }
        PC->PlayerCameraManager->UpdateCamera(0);
        if(++Warm<90) return {};
        if(!Pending) {
            auto* LP=PC->GetLocalPlayer(); auto* VC=LP?LP->ViewportClient.Get():nullptr;
            if(!Need(VC&&VC->Viewport,TEXT("normal Shipping viewport"))) return Result(false);
            FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
            FVector ActualEye; FRotator ActualAngle;
            auto* View=LP->CalcSceneView(&Family,ActualEye,ActualAngle,VC->Viewport);
            if(!Need(View&&ActualEye.Equals(Eye,.2)&&ActualAngle.Equals(Angle,.05)&&FMath::IsNearlyEqual(Pilot.Camera->FieldOfView,HFov),TEXT("expected ordinary game camera"))) return Result(false);
            const auto& PP=View->FinalPostProcessSettings;
            const auto Exposure=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
            const TCHAR* Names[]={TEXT("haven-glass.png"),TEXT("windshield-close.png"),TEXT("pilot-eye.png")};
            Name=Names[Step];
            Map Meshes=Make({});
            auto Record=[&](FString Id,UStaticMeshComponent* C) {
                if(C&&C->GetStaticMesh()&&C->GetStaticMesh()->GetRenderData())
                    Meshes->SetObjectField(Id,Make({{"mesh",C->GetStaticMesh()->GetPathName()},
                        {"material",C->GetMaterial(0)->GetPathName()},{"triangles",int(C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles())},
                        {"collision",int(C->GetCollisionEnabled())}}));
            };
            Record(TEXT("forward"),ForwardTrim);
            for(TActorIterator<AActor> It(R.GetWorld()); It; ++It)
                for(const TCHAR* Id:{TEXT("part_01821"),TEXT("part_01822"),TEXT("part_01823"),TEXT("part_01838"),TEXT("part_01839"),
                                    TEXT("part_02484"),TEXT("part_02487"),TEXT("part_02488")})
                    if(It->ActorHasTag(FName(Id))) Record(Id,Cast<UStaticMeshComponent>(It->GetRootComponent()));
            Images.Add(V(Make({{"file",Name},{"camera",ActualEye.ToString()},{"rotation",ActualAngle.ToString()},
                {"fov",Pilot.Camera->FieldOfView},{"exposure",Exposure},{"external",Pilot.External},{"seated",Pilot.Seated},
                {"meshParts",Meshes},{"vpWidth",VC->Viewport->GetSizeXY().X},{"vpHeight",VC->Viewport->GetSizeXY().Y}})).Data);
            ShotPath=Directory/Name; FScreenshotRequest::RequestScreenshot(ShotPath,true,false); Pending=true;
            return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024) {
            if(Warm<300) return {};
            Need(false,TEXT("windshield image did not flush")); return Result(false);
        }
        Warm=0; Pending=false;
        if(++Step==3) {auto M=Result(true); Set(M,"normalEntry",true); Set(M,"syntheticCargoLayout",false); return M;}
        return {};
    }
