        // Two fixed hangar-floor positions. Track the rising ship with the camera tilt.
        // Use the ordinary inverse flight frame so the entire K01 stays assembled.
        static const bool Scout=FPlatformMisc::GetEnvironmentVariable(TEXT("WF_GEAR919_PASS"))==TEXT("scout");
        constexpr int LiftFrames=42, Half=50, LastFrame=LiftFrames+Half;
        const int ScoutFrames[]={0,LiftFrames,LiftFrames+18,LiftFrames+39,LastFrame};
        const int PerView=Scout?UE_ARRAY_COUNT(ScoutFrames):LastFrame+1;
        const int SampleCount=2*PerView,ViewId=Step/PerView;
        const int Frame=Scout?ScoutFrames[Step%PerView]:Step%PerView;
        const int GearFrame=FMath::Max(0,Frame-LiftFrames);
        const double LandingSample=1.-GearFrame/double(Half);
        const double LiftPhase=FMath::Clamp(double(Frame)/LiftFrames,0.,1.);
        const double Raise=1320.*LiftPhase*LiftPhase*(3.-2.*LiftPhase);
        static TArray<TWeakObjectPtr<USpotLightComponent>> GearLights;
        if(GearLights.IsEmpty()){
            for(const int Side:{-1,1})for(const bool Aft:{false,true}){
                auto Point=[&](FVector P){return FVector(P.X-(Aft?1363.:0.),Side*(P.Y+(Aft?160.:0.)),FMath::Max(-158.,P.Z-(Aft?57.:0.)));};
                auto Place=[&](FVector From,FVector To,float Cd,float Radius,float Inner,float Outer,float Range,FLinearColor Color){
                    auto* Light=NewObject<USpotLightComponent>(&R);
                    R.AddInstanceComponent(Light);Light->SetMobility(EComponentMobility::Movable);
                    Light->SetUseInverseSquaredFalloff(true);Light->SetIntensityUnits(ELightUnits::Candelas);
                    Light->SetIntensity(Cd);Light->SetSourceRadius(Radius);Light->SetAttenuationRadius(Range);
                    Light->SetInnerConeAngle(Inner);Light->SetOuterConeAngle(Outer);Light->SetCastShadows(true);
                    Light->SetLightColor(Color);
                    const FVector P=Point(From);Light->SetWorldLocationAndRotation(P,(Point(To)-P).Rotation());
                    Light->RegisterComponent();GearLights.Add(Light);
                };
                Place(FVector(342,333,-99),FVector(485,190,-114),22,10,24,40,680,FLinearColor(1.f,.958f,.895f));
                Place(FVector(759,104,-145),FVector(510,185,-100),44,14,31,54,500,FLinearColor(.92f,.97f,1.f));
                Place(FVector(574,169,-145),FVector(543,191,-49),2.5f,4,38,61,210,FLinearColor(1.f,.97f,.91f));
            }
        }
        R.Stations->SetFlightPose(G.NavigationPosition()+FVector(0.,0.,Raise),G.NavigationRotation());
        if(!Warm){
            if(!Need(R.Ship&&R.Ship->IsReady(),TEXT("production K01 landing rig ready")))return Result(false);
            if(Scout||Frame==0){
                R.Ship->SetActorTickEnabled(false);
                R.Ship->SetDocked(false,true); // Stow the boarding equipment before lift-off.
                R.Ship->SetLanding(true,true);
            }
            R.Ship->SetLanding(GearFrame==0);
            if(GearFrame>0){
                const int Start=Scout?1:GearFrame;
                for(int F=Start;F<=GearFrame;++F)
                    R.Ship->Advance(1.f/(Half*.7f)+(F==Half?.00001f:0.f));
            }
        }
        FVector GroundEye, Aim;
        const TCHAR* EyeVar=ViewId==0?TEXT("WF_GEAR919_FRONT"):TEXT("WF_GEAR919_AFT");
        const TCHAR* AimVar=ViewId==0?TEXT("WF_GEAR919_FRONT_AIM"):TEXT("WF_GEAR919_AFT_AIM");
        if(!Need(GroundEye.InitFromString(FPlatformMisc::GetEnvironmentVariable(EyeVar)) &&
                 Aim.InitFromString(FPlatformMisc::GetEnvironmentVariable(AimVar)),TEXT("two explicit camera poses")))return Result(false);
        const FVector Eye=GroundEye-FVector(0.,0.,Raise);
        const FRotator Angle=(Aim-Eye).Rotation();
        const float HFov=FCString::Atof(*FPlatformMisc::GetEnvironmentVariable(ViewId==0?TEXT("WF_GEAR919_FRONT_FOV"):TEXT("WF_GEAR919_AFT_FOV")));
