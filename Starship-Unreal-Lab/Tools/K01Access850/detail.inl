    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))) {
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("normal saved berth entry"))) return Result(false);
            Loaded=Clone(G.Session.Data()); G.ClosePanel();
            Pilot.SetExternal(true); G.SetPresentationView(true,Pilot.Seated);
            Pilot.SetActorTickEnabled(false); R.Ship->SetActorTickEnabled(false);
            ActionsDone=true;
        }
        if(!Need(R.Ship->IsReady(),TEXT("bound K01 boarding machinery"))) return Result(false);
        const FVector EyeSeat(725,0,187);
        const auto Ship=R.Ship->GetActorTransform();
        const bool Seated=Step==4;
        if(!Warm && !Pending){
            if(Step==1 || Step==2 || Step==3){
                R.Ship->SetDocked(Step==3);
                // Advance the normal mechanism through its stroke, preserving
                // every intermediate update before holding a pose to photograph.
                const int StrokeFrames=Step==3?188:93;
                for(int F=0;F<StrokeFrames;F++) R.Ship->Advance(1.f/60.f);
            }
            if(Seated){
                Pilot.SetExternal(false);
                if(!Pilot.Seated){
                    Pilot.SetActorLocation(Ship.TransformPosition(FVector(590,0,92)),false,nullptr,ETeleportType::TeleportPhysics);
                    Pilot.ToggleSeat();
                }
                G.SetPresentationView(false,Pilot.Seated); R.RefreshInput();
                R.Cabin->Apply(G,0,R.Ship->GetExtension());
            }
        }
        const float Ext=R.Ship->GetExtension();
        const float Target=Step==1?.5f:Step==2?0.f:1.f;
        if(!Need(FMath::IsNearlyEqual(Ext,Target,.011f),TEXT("deployed, mid stroke, stowed, redeployed"))) return Result(false);
        const float Fov=Seated?76.f:Step==3?50.f:57.f;
        const FVector Eye=Ship.TransformPosition(Seated?EyeSeat:Step==3?FVector(1480,580,620):FVector(519,902,173));
        const FRotator Angle=Seated?Ship.Rotator():(Ship.TransformPosition(Step==3?FVector(700,30,167):FVector(146,474,-57))-Eye).Rotation();
        if(!Seated){
            Pilot.Camera->bUsePawnControlRotation=false;
            Pilot.Camera->SetWorldLocationAndRotation(Eye,Angle); Pilot.Camera->SetFieldOfView(Fov);
        }
        PC->PlayerCameraManager->UpdateCamera(0);
        if(++Warm<80) return {};
        if(!Pending){
            auto* LP=PC->GetLocalPlayer(); auto* VC=LP?LP->ViewportClient.Get():nullptr;
            if(!Need(VC&&VC->Viewport,TEXT("ordinary game viewport"))) return Result(false);
            FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
            FVector Actual; FRotator Rot;
            auto* View=LP->CalcSceneView(&Family,Actual,Rot,VC->Viewport);
            if(!Need(View&&Actual.Equals(Eye,.25)&&Rot.Equals(Angle,.05)&&FMath::IsNearlyEqual(Pilot.Camera->FieldOfView,Fov),TEXT("review camera"))) return Result(false);
            const TCHAR* Names[]={TEXT("stair-deployed.png"),TEXT("stair-half.png"),TEXT("stair-stowed.png"),TEXT("windshield-close.png"),TEXT("pilot-eye.png")};
            Name=Names[Step];
            Map Parts=Make({});
            for(TActorIterator<AActor> It(R.GetWorld()); It; ++It){
                auto* M=Cast<UStaticMeshComponent>(It->GetRootComponent());
                if(!M||!M->GetStaticMesh()||!M->GetStaticMesh()->GetRenderData()) continue;
                for(int Id:{281,294,301,308,315,322,375,382,389,396,403,335,342,355,362,416,423,436,443}){
                    const FString Key=FString::Printf(TEXT("part_%05d"),Id);
                    if(!It->ActorHasTag(FName(*Key))) continue;
                    Parts->SetObjectField(Key,Make({{"mesh",M->GetStaticMesh()->GetPathName()},
                        {"triangles",int(M->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles())},
                        {"location",M->GetComponentLocation().ToString()},{"rotation",M->GetComponentRotation().ToString()},
                        {"scale",M->GetComponentScale().ToString()},{"collision",int(M->GetCollisionEnabled())}}));
                }
            }
            const auto& PP=View->FinalPostProcessSettings;
            Images.Add(V(Make({{"file",Name},{"camera",Actual.ToString()},{"rotation",Rot.ToString()},
                {"fov",Fov},{"exposure",Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},
                {"extension",Ext},{"parts",Parts},{"external",Pilot.External},{"seated",Pilot.Seated},
                {"vpWidth",VC->Viewport->GetSizeXY().X},{"vpHeight",VC->Viewport->GetSizeXY().Y}})).Data);
            ShotPath=Directory/Name; FScreenshotRequest::RequestScreenshot(ShotPath,true,false); Pending=true; return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){
            if(Warm<300) return {};
            Need(false,TEXT("missing capture")); return Result(false);
        }
        Warm=0; Pending=false;
        if(++Step==5){auto M=Result(true); Set(M,"normalEntry",true); Set(M,"syntheticCargoLayout",false);return M;}
        return {};
    }
