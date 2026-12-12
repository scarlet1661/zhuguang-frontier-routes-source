if(!R.FixtureDirectory.IsEmpty() && D->HasField(TEXT("probeKey"))){
        auto& Deck=*R.Cabin;
        Deck.KeyFixture=true;
        if(B(D,"seatedPress"))E=Deck.MessEye;
        const FRotator LookAtKey=(T-E).Rotation();
        PC->SetControlRotation(LookAtKey);
        Pilot.Camera->SetWorldLocationAndRotation(E,LookAtKey);
        if(!WarmFrames){
            if(B(D,"pressKey")){
                R.Interact();
            }
            for(int K=0;K<I(D,"framesPress");++K)Deck.AdvanceCabinKeys(1.f/60.f);
        }
    }
