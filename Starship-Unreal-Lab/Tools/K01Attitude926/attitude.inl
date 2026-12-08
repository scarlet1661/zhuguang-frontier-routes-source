// One fixed flight step in ship coordinates. Only accepted proposals publish jet orders.
FVector3f FWayfarerFlight::AdvanceAttitude(float Delta,float PitchKey,float RollKey,bool BarrelPressed)
{
    constexpr float RollSpeed=2.0943951f, RollAccel=7.f, PitchAccel=1.8f;
    constexpr float BarrelDuration=3.f, BarrelRadius=6.f;
    auto Nav=[](FVector V){return FVector3f(V.Y,V.Z,-V.X);};
    if (BarrelPressed && !BarrelSide && Speed>1.f) {
        BarrelSide=FMath::Sign(RollKey);
        BarrelTime=0.f;
        BarrelFrame=State.Rotation();
        RollRate=PitchRate=0.f;
    }
    if (BarrelSide) {
        // The angular profile starts and ends at rest. The centre follows a circle
        // transverse to the starting heading, plus the normal forward displacement.
        const float U=BarrelTime/BarrelDuration;
        BarrelTime=FMath::Min(BarrelTime+Delta,BarrelDuration);
        const float V=BarrelTime/BarrelDuration;
        auto Angle=[](float T){return 2.f*PI*T*T*(3.f-2.f*T);};
        const float A=Angle(U), B=Angle(V);
        State.Roll=FMath::UnwindRadians(State.Roll+BarrelSide*(B-A));
        const float Mid=(U+V)*.5f;
        const float Omega=2.f*PI*6.f*Mid*(1.f-Mid)/BarrelDuration;
        const float Alpha=2.f*PI*6.f*(1.f-2.f*Mid)/(BarrelDuration*BarrelDuration);
        AttitudeJets=FVector2f(0.f,BarrelSide*Alpha/RollAccel);
        ArcJets=FVector2f(BarrelSide*FMath::Min(1.f,BarrelRadius*Omega*Omega/20.f),FMath::Clamp(BarrelRadius*Alpha/20.f,-1.f,1.f));
        const FVector Offset(0.,BarrelSide*BarrelRadius*(FMath::Cos(A)-FMath::Cos(B)),BarrelRadius*(FMath::Sin(B)-FMath::Sin(A)));
        if (V>=1.f) BarrelSide=0;
        return Nav(BarrelFrame.RotateVector(Offset));
    }
    const float PrevRoll=RollRate,PrevPitch=PitchRate;
    RollRate=Move(RollRate,FMath::Abs(RollKey)==1.f?RollKey*RollSpeed:0.f,RollAccel*Delta);
    PitchRate=Move(PitchRate,FMath::Clamp(PitchKey,-1.f,1.f)*.45f,PitchAccel*Delta);
    const float PitchStep=.5f*(PrevPitch+PitchRate)*Delta;
    if (!FMath::IsNearlyZero(PitchStep)) {
        const FRotator New=(State.Rotation()*FRotator(FMath::RadiansToDegrees(PitchStep),0.,0.).Quaternion()).Rotator();
        const float Pitch=FMath::DegreesToRadians(float(New.Pitch));
        State.Pitch=FMath::Clamp(Pitch,-.8f,.8f);
        State.Yaw=-FMath::DegreesToRadians(float(New.Yaw));
        State.Roll=FMath::DegreesToRadians(float(New.Roll));
        if (FMath::Abs(Pitch-State.Pitch)>.00001f) PitchRate=0.f;
    }
    State.Roll=FMath::UnwindRadians(State.Roll+.5f*(PrevRoll+RollRate)*Delta);
    AttitudeJets=FVector2f(FMath::Clamp((PitchRate-PrevPitch)/(PitchAccel*Delta),-1.f,1.f),
                           FMath::Clamp((RollRate-PrevRoll)/(RollAccel*Delta),-1.f,1.f));
    return FVector3f::ZeroVector;
}

