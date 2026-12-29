// Only the pair of R34 reading lights over the two wing consoles.
        // The old grazing emitters also lit the underside of their own trim.
        // Keep the sockets, apertures and colour. Limit the down-light cone
        // to the real side decks, including the levers below the two screens.
        const FVector Socket386=Coordinates(P);
        if(FMath::Abs(Socket386.X-701.)<.2&&FMath::Abs(FMath::Abs(Socket386.Y)-134.)<.2&&
           FMath::Abs(Socket386.Z-241.1)<.2&&FMath::Abs(N(D,"width")-36.)<.2){
            auto* Reader386=NewObject<USpotLightComponent>(this);
            AddInstanceComponent(Reader386);
            Reader386->SetMobility(EComponentMobility::Movable);
            Reader386->SetupAttachment(Rack);
            Reader386->SetRelativeLocation(Socket386);
            const FVector Aim386(812.,Socket386.Y<0.?-145.:145.,110.);
            Reader386->SetRelativeRotation((Aim386-Socket386).Rotation());
            const FVector Colour386=Coordinates(Col);
            Reader386->SetLightColor(FLinearColor(Colour386.X,Colour386.Y,Colour386.Z));
            Reader386->SetUseInverseSquaredFalloff(true);
            Reader386->SetIntensityUnits(ELightUnits::Candelas);
            Reader386->SetIntensity(FMath::Min(17.f,float(N(D,"cd"))*.55f));
            Reader386->SetAttenuationRadius(N(D,"radius"));
            Reader386->SetInnerConeAngle(20.f);
            Reader386->SetOuterConeAngle(38.f);
            Reader386->SetSourceRadius(4.f);
            Reader386->SetSoftSourceRadius(10.f);
            Reader386->SetSpecularScale(0.f);
            Reader386->SetCastShadows(false);
            Reader386->RegisterComponent();
            continue;
        }
