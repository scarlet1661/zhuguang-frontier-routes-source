// The fork's sliding support nests at the inboard lip of an occupied
        // rack during a merge. Case nodes never inherit this transform.
        // Extraction follows the same mechanical path in reverse.
        if(Standard && Model.CarrierVisible){
            const int32 Slot310=Model.Carrier.Index;
            const bool Mixing310=Model.BayVisible.IsValidIndex(Slot310) &&
                Model.BayVisible[Slot310] && Model.Visible[Slot310].Units>0;
            const FVector Rack310=Unity(Model.Homes[Slot310]);
            const double Reach310=Mixing310 && FMath::Abs(CargoAt.X-Rack310.X)<.1
                ? FMath::Abs(CargoAt.Y-Rack310.Y) : 1000.;
            constexpr double Width310=2.*K01Cradle::DeckHalfY;
            const double Open310=FMath::Clamp(Reach310/Width310,0.,1.);
            for(USceneComponent* Slide310:Carrier->GetAttachChildren()){
                if(!Slide310 || !Slide310->ComponentHasTag(TEXT("PalletSlide310")))continue;
                Slide310->SetRelativeLocation(FVector(0.,-FMath::Sign(Rack310.Y)*K01Cradle::DeckHalfY*(1.-Open310),0.));
                Slide310->SetRelativeScale3D(FVector(1.,FMath::Max(.001,Open310),1.));
                if(Open310<.001)Active(Slide310,false);
                break;
            }
        }
