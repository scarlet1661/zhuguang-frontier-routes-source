        // Receive the existing low sky at the same world angle as Qinghe.
        // Keep ground light off the ship/cockpit. The authored sun, fog, sky
        // and player exposure don't change when switching pads or walking.
        int32 RidgePieces=0;
        for(USceneComponent* C:Mine->GetAttachChildren()){
            if(!C||!(C->ComponentHasTag(TEXT("GroundProduction"))||C->ComponentHasTag(TEXT("SurfaceRail"))||
                     C->ComponentHasTag(TEXT("LocalCatchment"))))continue;
            if(auto* M=Cast<UPrimitiveComponent>(C)){M->SetLightingChannels(true,false,true);++RidgePieces;}
        }
        if(RidgePieces!=3)return false;
        for(int N:{0,1,2,3,5})SurfaceVisuals[9+N]->SetLightingChannels(true,false,true);
        // Full width matches the two emitters on each mast. Throw is limited
        // to the outer strip. No invisible point light near a landing ship.
        auto apronLamp=[&](FVector pos,FVector ray,bool desk)->bool{
            auto* Lamp409=NewObject<URectLightComponent>(this);
            if(!Lamp409)return false;
            AddInstanceComponent(Lamp409);
            Lamp409->SetupAttachment(Mine);
            Lamp409->SetMobility(EComponentMobility::Movable);
            Lamp409->SetLightingChannels(true,false,false);
            Lamp409->SetRelativeLocation(pos);
            Lamp409->SetRelativeRotation(ray.Rotation());
            Lamp409->SetSourceWidth(desk?153.f:460.f);
            Lamp409->SetSourceHeight(desk?9.f:48.f);
            Lamp409->SetAttenuationRadius(desk?530.f:3600.f);
            Lamp409->SetIntensityUnits(ELightUnits::Candelas);
            Lamp409->SetIntensity(desk?2.3f:370.f);
            Lamp409->SetLightColor(FLinearColor(1.f,.854f,.674f));
            Lamp409->SetVolumetricScatteringIntensity(0.f);
            Lamp409->SetIndirectLightingIntensity(0.f);
            Lamp409->SetSpecularScale(.07f);
            Lamp409->SetCastShadows(false);
            Lamp409->RegisterComponent();
            return Lamp409->IsRegistered();
        };
        for(double s:{-1.,1.})for(double t:{-1.,1.})
            if(!apronLamp(FVector(s*6992.,t*3070.,344.),FVector(-s*.918,0.,-.397),false))return false;
        if(!apronLamp(FVector(420.2,1200.,95.),FVector(-.22,0.,-1.),true))return false;
