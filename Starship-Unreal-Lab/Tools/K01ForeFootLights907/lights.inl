        static TWeakObjectPtr<USpotLightComponent> Front, Bay;
        if(!Front.IsValid()){
            auto Place=[&](FName Name,FVector Source,FVector Target,FLinearColor Color,float Radius,float Inner,float Outer,float Range){
                auto* Light=NewObject<USpotLightComponent>(&R,Name);
                R.AddInstanceComponent(Light);
                Light->SetMobility(EComponentMobility::Movable);
                Light->SetUseInverseSquaredFalloff(true);
                Light->SetIntensityUnits(ELightUnits::Candelas);
                Light->SetCastShadows(true);
                Light->SetAttenuationRadius(Range);
                Light->SetSourceRadius(Radius);
                Light->SetInnerConeAngle(Inner);
                Light->SetOuterConeAngle(Outer);
                Light->SetLightColor(Color);
                Light->SetWorldLocationAndRotation(Source,(Target-Source).Rotation());
                Light->RegisterComponent();
                return Light;
            };
            Front=Place(TEXT("ForelegFrontFill"),FVector(759,104,-145),FVector(510,185,-100),FLinearColor(.92f,.97f,1.f),14.f,31.f,54.f,500.f);
            Bay=Place(TEXT("ForelegPocketFill"),FVector(574,169,-145),FVector(543,191,-49),FLinearColor(1.f,.97f,.91f),4.f,38.f,61.f,210.f);
        }
        const float FrontCd[]={16,44,100,160}, BayCd[]={2.5f,6,15,32};
        static const int FrontLevel=FMath::Clamp(FCString::Atoi(*FPlatformMisc::GetEnvironmentVariable(TEXT("WF_GEAR907_FRONT"))),0,3);
        static const int BayLevel=FMath::Clamp(FCString::Atoi(*FPlatformMisc::GetEnvironmentVariable(TEXT("WF_GEAR907_BAY"))),0,3);
        if(!Warm){
            if(!Need(R.Ship && R.Ship->IsReady(),TEXT("parked right foreleg")))return Result(false);
            Lamp->SetIntensity(22.f);
            Front->SetIntensity(FrontCd[Calibrate ? Level : FrontLevel]);
            Bay->SetIntensity(BayCd[Calibrate ? Level : BayLevel]);
            if(Calibrate || Frame==0){
                R.Ship->SetActorTickEnabled(false);
                R.Ship->SetLanding(true,true);
                R.Ship->SetLanding(false);
            }
            // Match the saved per-frame motion, including the endpoint clamp.
            const int First=Calibrate ? 1 : Frame;
            for(int F=First; F<=Frame && F>0; ++F){
                if(F==Half+1) R.Ship->SetLanding(true);
                const float EndSlack=(F==Half || F==2*Half) ? .00001f : 0.f;
                R.Ship->Advance(1.f/(Half*.7f)+EndSlack);
            }
        }
