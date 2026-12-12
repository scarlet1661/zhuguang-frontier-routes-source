// Route fixtures are private, synthetic and in-world. No global input, free camera bypass
    // or world edits. Move the same pawn component and run the ordinary automatic doors.
    static FString TrackHit,TrackUse;
    static FVector LastBody;
    static float JourneyTravel=0.f;
    static int32 JourneyTick=0;
    const bool Track=!R.FixtureDirectory.IsEmpty() && B(D,"trackCabin");
    if(Track){
        ++JourneyTick;
        if(!WarmFrames){
            TrackHit.Reset(); TrackUse.Reset();
            if(B(D,"trackStart")){
                JourneyTravel=0.f; JourneyTick=1;
                const auto Start=A(D,"body");
                if(!Check(TEXT("route entrance on the deck"),Start.Num()==3))return Finish(false);
                LastBody=FVector(Start[0]->AsNumber(),Start[1]->AsNumber(),92.);
                Pilot.SetActorLocation(LastBody,false,nullptr,ETeleportType::TeleportPhysics);
                Pilot.GetCharacterMovement()->StopMovementImmediately();
                Pilot.Camera->SetUsingAbsoluteLocation(false);
                Pilot.Camera->SetRelativeLocation(FVector(0,0,76));
                G.Resume();G.ClosePanel();G.SetPresentationView(false,false);
            }
            if(D->HasField(TEXT("body"))){
                const auto Point=A(D,"body");
                if(Point.Num()!=3 || Pilot.Seated || R.Cabin->MessGuest.IsValid())return Finish(false);
                const FVector Body(Point[0]->AsNumber(),Point[1]->AsNumber(),92.);
                FHitResult Hit;
                Pilot.SetActorLocation(Body,true,&Hit,ETeleportType::None);
                if(Hit.bBlockingHit){
                    TrackHit=GetNameSafe(Hit.GetComponent())+TEXT(" ")+Hit.ImpactPoint.ToString();
                }
                JourneyTravel+=float(FVector::Dist2D(LastBody,Pilot.GetActorLocation()));
                LastBody=Pilot.GetActorLocation();
            }
            if(!Pilot.Seated&&!R.Cabin->MessGuest.IsValid()){
                const auto Floor=Pilot.GetActorLocation()-FVector(0,0,92);
                G.Feet=FVector3f(Floor.Y,Floor.Z,Floor.X)*.01f;
            }
        }
    }
