    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))) {
        if (!ActionsDone) {
            if (!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("ordinary saved berth entry"))) return Result(false);
            Loaded=Clone(G.Session.Data());
            G.ClosePanel();
            Pilot.SetExternal(true);
            G.SetPresentationView(true,Pilot.Seated);
            Pilot.SetActorTickEnabled(false);
            ActionsDone=true;
        }
        const bool Boarding=Step==1;
        const FVector Eye=Boarding ? FVector(1266.192681,2310.751,515.187958) : FVector(-3000,2100,1000);
        const FVector Aim(-87.6000028336739,42.01416347560257,123.39310599491);
        const FRotator Angle=Boarding ? FRotator(-8.435337,-120.825222,0) : (Aim-Eye).Rotation();
        const float HFov=Boarding ? 76.f : 64.f;
        Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Eye,Angle);
        Pilot.Camera->SetFieldOfView(HFov);
        PC->PlayerCameraManager->UpdateCamera(0);
        if (++Warm<90) return {};
        static bool Candidate=false;
        if (!Pending) {
            auto* LP=PC->GetLocalPlayer();
            auto* VC=LP ? LP->ViewportClient.Get() : nullptr;
            if (!Need(VC&&VC->Viewport,TEXT("ordinary Shipping viewport"))) return Result(false);
            FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
            FVector ActualEye;
            FRotator ActualAngle;
            auto* View=LP->CalcSceneView(&Family,ActualEye,ActualAngle,VC->Viewport);
            if (!Need(View&&ActualEye.Equals(Eye,.2)&&ActualAngle.Equals(Angle,.05),TEXT("expected exterior photograph"))) return Result(false);
            const auto& PP=View->FinalPostProcessSettings;
            auto Exposure=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
            auto Meshes=Make({});
            auto Record=[&](const FString& Id,UStaticMeshComponent* C) {
                if (!C||!C->GetStaticMesh()||!C->GetStaticMesh()->GetRenderData()) return;
                auto Materials=Make({});
                for (int Index=0;Index<C->GetNumMaterials();++Index) {
                    auto* Mat=C->GetMaterial(Index);
                    Materials->SetStringField(C->GetStaticMesh()->GetStaticMaterials()[Index].MaterialSlotName.ToString(),GetPathNameSafe(Mat));
                }
                Meshes->SetObjectField(Id,Make({{"mesh",C->GetStaticMesh()->GetPathName()},
                    {"triangles",int(C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles())},
                    {"materials",Materials},{"collision",int(C->GetCollisionEnabled())},{"visible",C->IsVisible()&&!C->GetOwner()->IsHidden()},
                    {"location",C->GetComponentLocation().ToString()},{"rotation",C->GetComponentRotation().ToString()},
                    {"scale",C->GetComponentScale().ToString()}}));
            };
            for (TActorIterator<AActor> It(R.GetWorld());It;++It) {
                for (const TCHAR* Id : {TEXT("part_02475"),TEXT("part_02476"),TEXT("part_02478"),TEXT("part_02479"),
                    TEXT("part_02484"),TEXT("part_02487"),TEXT("part_02488"),TEXT("part_02513"),TEXT("part_02514"),
                    TEXT("part_02515"),TEXT("part_02516"),TEXT("part_02517"),TEXT("part_02518"),TEXT("part_02519"),TEXT("part_02520")}) {
                    if (!It->ActorHasTag(FName(Id))) continue;
                    auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                    Record(Id,C);
                    if (FString(Id)==TEXT("part_02484") && C && C->GetStaticMesh()) {
                        Candidate=C->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/K01Nozzle832/"));
                        TArray<UStaticMeshComponent*> Children;
                        It->GetComponents(Children);
                        for (auto* Child:Children) if (Child->GetFName()==FName(TEXT("K01ForwardShell829"))) Record(TEXT("forward"),Child);
                    }
                }
            }
            Name=Boarding?TEXT("haven-glass.png"):TEXT("stern-whole.png");
            Images.Add(V(Make({{"file",Name},{"camera",ActualEye.ToString()},{"rotation",ActualAngle.ToString()},
                {"fov",Pilot.Camera->FieldOfView},{"exposure",Exposure},{"external",Pilot.External},{"meshParts",Meshes},
                {"vpWidth",VC->Viewport->GetSizeXY().X},{"vpHeight",VC->Viewport->GetSizeXY().Y}})).Data);
            ShotPath=Directory/Name;
            FScreenshotRequest::RequestScreenshot(ShotPath,true,false);
            Pending=true;
            return {};
        }
        if (IFileManager::Get().FileSize(*ShotPath)<=1024) {
            if (Warm<300) return {};
            Need(false,TEXT("exterior screenshot did not flush"));
            return Result(false);
        }
        Warm=0;
        Pending=false;
        if (++Step==2 || !Candidate) {
            auto M=Result(true);
            Set(M,"normalEntry",true);
            Set(M,"syntheticCargoLayout",false);
            return M;
        }
        return {};
    }
