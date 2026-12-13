"""Reversible pilot-eye movement in the K01 cabin only."""
def install(read,write,patch,unit):
    f='WayfarerCharacter.h'
    s=patch(read(f),'    void ConfigureVesselSeat(USceneComponent* Root);',
        '    void BoardPilot();\n    void ConfigureVesselSeat(USceneComponent* Root);')
    s=patch(s,'    FVector ReturnPosition;', '''    FVector ReturnPosition;
    FVector StepOrigin=FVector::ZeroVector;
    FQuat StepFacing=FQuat::Identity;
    double StepProgress=0.;
    bool StepThrough=false;
    void StepCamera(FMinimalViewInfo& View);''')
    write(f,s)
    f='WayfarerCharacter.cpp'
    s=patch(read(f),'    Super::CalcCamera(DeltaTime,OutResult);',
                '    Super::CalcCamera(DeltaTime,OutResult);\n    StepCamera(OutResult);')
    s=patch(s,'void AWayfarerCharacter::ToggleSeat()',unit('crew_step.inl')+'\nvoid AWayfarerCharacter::ToggleSeat()')
    # Stepping is reversible, so tapping again during the transition cannot
    # teleport through the shoulder. Time is taken once per world tick.
    s=patch(s,'    Super::Tick(Dt);auto PC=', '''    Super::Tick(Dt);
    if(StepThrough && Runtime && Runtime->Game && !Runtime->Game->Paused){
        const double StepSec=FMath::Clamp(.32+FVector::Dist2D(StepOrigin,FVector(725.,0.,187.))*.00375,.72,1.08);
        const double Delta=FMath::Min(double(Dt),.05)/StepSec;
        StepProgress=FMath::Clamp(StepProgress+(Seated?Delta:-Delta),0.,1.);
        if(StepProgress==(Seated?1.:0.))StepThrough=false;
    }
    auto PC=''')
    write(f,s)
    f='WayfarerGameRuntime.cpp'
    write(f,patch(read(f),'Player->ToggleSeat();Game->Flight.SuspendManual();',
        'Player->BoardPilot();Game->Flight.SuspendManual();'))
