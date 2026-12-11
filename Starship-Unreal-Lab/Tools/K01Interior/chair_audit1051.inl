if(!R.FixtureDirectory.IsEmpty()&&D->HasField(TEXT("chairTick"))){
        auto& Chair=*R.Cabin;
        if(WarmFrames==0){
            Chair.MessFixture=true;
            const int32 Tick=I(D,"chairTick");
            if(Tick==0){
                const FVector Feet(228,102,92),Eye0=Feet+FVector(0,0,76);
                Pilot.SetActorLocation(Feet,false,nullptr,ETeleportType::TeleportPhysics);
                Pilot.Camera->SetUsingAbsoluteLocation(false);
                Pilot.Camera->SetRelativeLocation(FVector(0,0,76));
                const FRotator Aim=(FVector(228,173,54)-Eye0).Rotation();
                PC->SetControlRotation(Aim);
                Pilot.Camera->SetWorldRotation(Aim);
                G.SetPresentationView(false,false);
                if(!Check(TEXT("dining ray resolves the mounted cushion"),R.InteractionTarget()==TEXT("mess_sit")&&
                    !Chair.MessSeatAt(Eye0,FVector::ForwardVector,&Pilot)))return Finish(false);
                R.Interact();
                if(!Check(TEXT("enter mess without flight"),Chair.MessGuest.IsValid()&&!Pilot.Seated&&R.InteractionTarget()==TEXT("mess_rise")))return Finish(false);
                Chair.MessAuditFrame=0;
            }
            if(!Check(TEXT("chronological dining input"),Tick>=Chair.MessAuditFrame&&Tick<=220))return Finish(false);
            while(Chair.MessAuditFrame<Tick){
                if(Chair.MessAuditFrame==96){
                    if(!Check(TEXT("full load reached before exit"),Chair.MessWeight==1.f&&R.InteractionTarget()==TEXT("mess_rise")))return Finish(false);
                    const auto Look=PC->GetControlRotation()+FRotator(7.,34.,0.);
                    PC->SetControlRotation(Look);
                    R.Interact();
                    if(!Check(TEXT("stand without flight"),Chair.MessLeaving&&!Pilot.Seated))return Finish(false);
                }
                const FRotator PrevFacing=PC->GetControlRotation();
                Chair.AdvanceMessSeat(1.f/60.f);
                Chair.MessMaxStep=FMath::Max(Chair.MessMaxStep,FMath::RadiansToDegrees(PC->GetControlRotation().Quaternion().AngularDistance(PrevFacing.Quaternion())));
                ++Chair.MessAuditFrame;
            }
            if(!Check(TEXT("standing capsule retained"),!Pilot.Seated&&!Pilot.External&&Pilot.GetActorLocation().Equals(FVector(228,102,92),2.5)))return Finish(false);
            if(Tick==220&&!Check(TEXT("foam released and walk restored"),Chair.MessMaxStep<4.&&Chair.MessWeight==0.f&&!Chair.MessGuest.IsValid()&&
                Pilot.GetCharacterMovement()->IsMovingOnGround()&&!Pilot.Camera->IsUsingAbsoluteLocation()))return Finish(false);
        }
        if(B(D,"guestView")){
            E=Chair.MessEye;
            T=E+PC->GetControlRotation().Vector()*150.;
        }
    }
