const bool Wide=Step<73,TopShot=Step==73,Pocket=Step==74,Hands=Step==112,OnLadder=Step>=75 && Step<112;
        const double Time=Wide?Step*.25:0.;
        auto Ramp=[](double T,double A,double B){double U=FMath::Clamp((T-A)/(B-A),0.,1.);return U*U*(3.-2.*U);};
        const double L=Wide?FMath::Clamp(Time/2.,0.,1.):1.;
        const double H=Wide?Ramp(Time,5.,6.3)-Ramp(Time,15.,16.3):(Pocket||Hands?1.:0.);
        const double X=Wide?FMath::Max(0.,Time-6.6):Pocket||Hands?1.17:0.;
        R.Stations->SetFlightPose(G.NavigationPosition(),G.NavigationRotation());
        static double PalmError=-1,Peak=0;static bool Up=false,Down=false,Support=false;
        static FVector UpEnd,DownEnd;static TArray<FVector> Eyes;static FString Obstruction;
        if(!Warm){
            if(!Need(R.Ship&&R.Ship->IsReady(),TEXT("K01 ready")))return Result(false);
            if(!Step){R.Ship->SetActorTickEnabled(false);R.Ship->SetDocked(false,true);R.Ship->SetLanding(true,true);}
            R.Ship->RoofBlend=L;R.Ship->RoofExtended=L>=.999;R.Ship->RoofPose(L,H,X);
            PalmError=R.Ship->InspectServiceOperator(Hands);
            if(!Step){
                R.Ship->SetDocked(true,true);R.Ship->RoofBlend=1.;R.Ship->RoofExtended=true;R.Ship->RoofPose(1,0,0);
                const FTransform Ship=R.Ship->GetActorTransform(),Was=Pilot.GetActorTransform();
                float Radius,HH;Pilot.GetSimpleCollisionCylinder(Radius,HH);
                const FVector Foot(365,-474,-161.5),Top(365,-251,328.),Offset(0,0,HH);
                if(!Need(Pilot.GetRootComponent() && CastChecked<UPrimitiveComponent>(Pilot.GetRootComponent())->IsQueryCollisionEnabled(),TEXT("ordinary pawn collision enabled")))return Result(false);
                auto Feet=[&](){return Ship.InverseTransformPosition(Pilot.GetActorLocation())-Offset;};
                Pilot.SetActorLocation(Ship.TransformPosition(Foot+Offset),false);
                auto Walk=[&](bool Save){
                    if(!R.Ship->BeginRoofClimb(&Pilot))return false;
                    for(int i=0;i<600 && R.Ship->RoofClimber.IsValid();++i){
                        const auto Start=Pilot.GetActorLocation();R.Ship->MoveRoofClimber(1./60.);
                        Peak=FMath::Max(Peak,FVector::Dist(Start,Pilot.GetActorLocation()));
                        if(Save)Eyes.Add(Pilot.GetActorLocation()+FVector(0,0,67));
                    }
                    return !R.Ship->RoofClimber.IsValid();
                };
                bool Finished=Walk(true);UpEnd=Feet();Up=Finished&&FVector::Distance(UpEnd,Top)<3.;Support=R.Ship->RoofSupports(&Pilot);
                Down=Up&&Walk(false);DownEnd=Feet();Down=Down&&FVector::Distance(DownEnd,Foot)<3.;
                Obstruction=R.Ship->RoofObstruction;
                FFileHelper::SaveStringToFile(FString::Printf(TEXT("up=%d down=%d support=%d upEnd=%s downEnd=%s peak=%.3f hit=%s"),Up,Down,Support,*UpEnd.ToString(),*DownEnd.ToString(),Peak,*Obstruction),*(Directory/TEXT("roof-walk.txt")));
                Pilot.SetActorTransform(Was,false,nullptr,ETeleportType::TeleportPhysics);Pilot.SetExternal(true);
                R.Ship->SetDocked(false,true);R.Ship->RoofBlend=L;R.Ship->RoofExtended=false;R.Ship->RoofPose(L,H,X);
            }
        }
        FVector Eye(1821,-1639,-152),Aim(-15,0,72);float Fov=56.f;
        if(TopShot){Eye={640,-725,535};Aim={365,-312,290};Fov=54.f;}
        if(Pocket||Hands){Eye=Hands?FVector(341,-461,-47.5):FVector(395,-590,-98);Aim=Hands?FVector(197,-368,-31):FVector(236,-342,-48);Fov=Hands?45.f:46.f;}
        if(Hands&&Warm>0)PalmError=R.Ship->InspectServiceOperator(true);
        if(OnLadder && !Eyes.IsEmpty()){
            double Fraction=(Step-75)/36.;Eye=Eyes[FMath::RoundToInt((Eyes.Num()-1)*Fraction)];
            Aim=Eye+FVector(-.3,1.,FMath::Lerp(.63,-.48,Ramp(Fraction,.47,1.)))*200.;Fov=80.f;
        }
        FRotator Angle=(Aim-Eye).Rotation();
        Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Angle);
        Pilot.Camera->SetFieldOfView(Fov);PC->PlayerCameraManager->UpdateCamera(0);
        if(++Warm<(Step==0?90:Hands?45:4))return {};
        if(!Pending){
            auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
            if(!Need(VC&&VC->Viewport,TEXT("rendered viewport")))return Result(false);
            FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
            FVector ActualEye;FRotator ActualAngle;auto* View=LP->CalcSceneView(&Family,ActualEye,ActualAngle,VC->Viewport);
            if(!Need(View&&ActualEye.Equals(Eye,.2)&&ActualAngle.Equals(Angle,.05),TEXT("verified view")))return Result(false);
            const auto& PP=View->FinalPostProcessSettings;
            auto Exposure=Make({{"method",int(PP.AutoExposureMethod)},{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}});
            int32 Width=0,Height=0;PC->GetViewportSize(Width,Height);
            auto Parts=Make({});int Found=0;TArray<UStaticMeshComponent*> Components;R.Ship->GetComponents(Components);
            for(auto* C:Components)if(C->GetName().StartsWith(TEXT("Roof931"))&&C->GetStaticMesh()){
                auto P=Make({{"asset",C->GetStaticMesh()->GetPathName()},{"location",C->GetRelativeLocation().ToString()},
                   {"rotation",C->GetRelativeRotation().ToString()},{"scale",C->GetRelativeScale3D().ToString()}});
                Parts->SetObjectField(C->GetName(),P);++Found;}
            if(!Need(Found==21,TEXT("21 service and roof components")))return Result(false);
            Name=Wide?FString::Printf(TEXT("roof-%03d.png"),Step):TopShot?TEXT("top.png"):Pocket?TEXT("pocket.png"):
                 Hands?TEXT("hands.png"):FString::Printf(TEXT("climb-%03d.png"),Step-75);
            Images.Add(V(Make({{"file",Name},{"camera",ActualEye.ToString()},{"rotation",ActualAngle.ToString()},{"fov",Pilot.Camera->FieldOfView},
                {"exposure",Exposure},{"vpHeight",Height},{"vpWidth",Width},{"meshParts",Parts},{"seconds",Time},{"ladder",L},{"hatch",H},
                {"climbed",Up},{"descended",Down},{"roofSupport",Support},{"maxMoveCm",Peak},{"upEnd",UpEnd.ToString()},{"downEnd",DownEnd.ToString()},
                {"hit",Obstruction},{"palmError",PalmError}})).Data);
            ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,false,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("image flush"));return Result(false);}
        Warm=0;Pending=false;
        if(++Step==113){auto M=Result(true);Set(M,"normalEntry",true);Set(M,"syntheticCargoLayout",false);return M;}
        return {};
    }

