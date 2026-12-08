        constexpr int SampleCount=16;
        constexpr double LandingSample=1.;
        const TCHAR* ViewNames[]={TEXT("side"),TEXT("toe"),TEXT("hinge")};
        const float Levels[]={2.f,7.f,22.f,70.f,180.f};
        const int EyeId=Step==0?0:(Step-1)/UE_ARRAY_COUNT(Levels);
        const float Cd=Step==0?0.f:Levels[(Step-1)%UE_ARRAY_COUNT(Levels)];
        static TWeakObjectPtr<USpotLightComponent> Lamp;
        if(!Lamp.IsValid()){
            auto* C=NewObject<USpotLightComponent>(&R,TEXT("ForelegInspectionLight"));
            R.AddInstanceComponent(C);
            C->SetMobility(EComponentMobility::Movable);
            C->SetUseInverseSquaredFalloff(true);
            C->SetIntensityUnits(ELightUnits::Candelas);
            C->SetCastShadows(true);C->SetAttenuationRadius(680.f);
            C->SetSourceRadius(10.f);C->SetInnerConeAngle(24.f);C->SetOuterConeAngle(40.f);
            C->SetLightColor(FLinearColor(1.f,.958f,.895f));C->SetIntensity(0.f);
            const FVector L(342,333,-99),Target(485,190,-114);
            C->SetWorldLocationAndRotation(L,(Target-L).Rotation());
            C->RegisterComponent();Lamp=C;
        }
        if(!Warm){
            if(!Need(R.Ship && R.Ship->IsReady(),TEXT("parked right foreleg")))return Result(false);
            if(!Step){R.Ship->SetActorTickEnabled(false);R.Ship->SetLanding(true,true);}
            Lamp->SetIntensity(Cd);
        }
        const FVector Eyes[]={FVector(730,655,-118),FVector(291,361,-122),FVector(555,426,-147)};
        const FVector Aims[]={FVector(482,202,-83),FVector(483,189,-114),FVector(487,189,-121)};
        const float Fields[]={38.f,47.f,43.f};
        const FVector Eye=Eyes[EyeId],Aim=Aims[EyeId];
        const FRotator Angle=(Aim-Eye).Rotation();
        const float HFov=Fields[EyeId];
