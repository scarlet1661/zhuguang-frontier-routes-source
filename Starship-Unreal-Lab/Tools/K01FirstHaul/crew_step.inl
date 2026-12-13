// Accessible only from a successful interaction with K01's own pilot seat.
// Loading a pilot record or switching to an external view is an immediate cut.
void AWayfarerCharacter::BoardPilot()
{
    const bool WasSeated=Seated;
    const bool Local=!External && !HasVesselSeat() && Runtime && Runtime->Game &&
        Runtime->Game->Started && !Runtime->Game->Paused;
    ToggleSeat();
    if(WasSeated==Seated)return;
    bool Calm=false;
    if(GConfig)GConfig->GetBool(TEXT("WayfarerInterface"),TEXT("ReducedMotion"),Calm,GGameUserSettingsIni);
    if(!Local||Calm){
        StepThrough=false;
        return;
    }
    if(!StepThrough){
        StepOrigin=ReturnPosition+FVector(0,0,76.);
        StepFacing=ReturnRotation.Quaternion();
        StepProgress=Seated?0.:1.;
    }
    StepThrough=true;
}

void AWayfarerCharacter::StepCamera(FMinimalViewInfo& View)
{
    if(!StepThrough)return;
    if(External||HasVesselSeat()||!Runtime||!Runtime->Game||!Runtime->Game->Started){
        StepThrough=false;
        return;
    }
    // The camera walks around the near arm, clears the shoulder and settles
    // onto the actual eye. A straight lerp would run through the head restraint.
    const FVector SeatedEye(725.,0.,187.);
    const double T=StepProgress*StepProgress*(3.-2.*StepProgress), U=1.-T;
    const double Side=StepOrigin.Y>0.?1.:-1.;
    const FVector A(FMath::Lerp(StepOrigin.X,665.,.80),Side*FMath::Max(FMath::Abs(StepOrigin.Y)*.58,75.),177.);
    const FVector B(FMath::Max(A.X,741.),Side*56.,207.);
    const FVector Curve=StepOrigin*(U*U*U)+A*(3.*U*U*T)+B*(3.*U*T*T)+SeatedEye*(T*T*T);
    // Keep the player's actual live look, including turning to leave. No input
    // is generated here. Body contacts, locomotion and the save pose stay native.
    const FVector Move=View.Location-(Seated?SeatedEye:StepOrigin);
    View.Location=Curve+Move*(Seated?T:U);
    const FQuat From=Seated?StepFacing:View.Rotation.Quaternion();
    const FQuat To=Seated?View.Rotation.Quaternion():FQuat::Identity;
    View.Rotation=FQuat::Slerp(From,To,T).Rotator();
}
