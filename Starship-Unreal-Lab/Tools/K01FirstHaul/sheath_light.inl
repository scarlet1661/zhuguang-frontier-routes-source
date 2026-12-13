    // The field is an additive transparent shell: it has no deferred light.
    // Gather two broad upper arcs at v=.12 of its actual cross section. Both
    // stay outside the bow. Mullions, header and casing cast their own shadows.
    if(Powered&&Quality&&State.Sheath>0.f&&!R.VesselPlayerRoot.IsValid()&&FieldReturns.IsEmpty()){
        for(double Side:{-1.,1.}){
            auto* L=NewObject<URectLightComponent>(this);
            AddInstanceComponent(L);
            L->SetupAttachment(GetRootComponent());
            L->SetMobility(EComponentMobility::Movable);
            const double A=29.*UE_PI/180., Rad=808.95*(1.+.1*(1.-13.*.12/3.));
            const FVector From(2300.-3843.*.12,Side*Rad*FMath::Cos(A),220.+.8*Rad*FMath::Sin(A));
            L->SetRelativeLocation(From);
            L->SetRelativeRotation((FVector(840.,0.,157.)-From).Rotation());
            L->SetLightColor(FLinearColor(.55f,.85f,1.f));
            L->SetIntensityUnits(ELightUnits::Candelas);
            L->SetSourceWidth(301.f);
            L->SetSourceHeight(149.f);
            L->SetAttenuationRadius(1965.f);
            L->SetSpecularScale(.48f);
            L->SetIndirectLightingIntensity(0.f);
            L->SetCastShadows(true);
            L->SetVisibility(false);
            L->RegisterComponent();
            FieldReturns.Add(L);
        }
    }
    if(!FieldReturns.IsEmpty()){
        static constexpr float Profile[2][64]=@@FIELD@@;
        const double Sample=FMath::Frac(State.FlowClock*.35)*64.;
        const int32 J=FMath::FloorToInt(Sample);
        const float Incident=(Powered&&!R.VesselPlayerRoot.IsValid())?2.f*Gain*State.Sheath:0.f;
        for(int32 I=0;I<FieldReturns.Num();I++){
            auto* L=FieldReturns[I].Get();
            if(Incident>.0004f){
                const float Flux=FMath::Lerp(Profile[I][J&63],Profile[I][(J+1)&63],float(Sample-J));
                L->SetIntensity(224.f*Flux*Incident);
            }
            if(L->IsVisible()!=(Incident>.0004f))L->SetVisibility(Incident>.0004f);
        }
    }
