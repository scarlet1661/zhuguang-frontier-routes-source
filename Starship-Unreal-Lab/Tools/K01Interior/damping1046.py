"""Private Shipping. Drive actual hinges by elapsed time; commit progress only after clearance."""
def stage(source):
    h=source/'WayfarerCabinPresentation.h'
    c=source/'WayfarerBunkPresentation.cpp'
    a=source/'HelmInstallAudit.inl'
    def replace(p,old,new):
        s=p.read_text(encoding='utf8')
        assert s.count(old)==1,old
        p.write_text(s.replace(old,new),encoding='utf8')
    replace(h,'    struct FGalleyDoor {','''    struct FGalleyDoor {
        float Travel=0.f;''')
    replace(h,'    bool InspectGalley(int32 Index,float Fraction);','''    bool InspectGalley(int32 Index,float Fraction);
    bool InspectStroke(int32 Index,int32 Pulse,int32 Ticks);''')
    replace(c,'void AWayfarerCabinPresentation::AdvanceGalleyDoors(float Delta)','''namespace {
float K01LeafSeconds(int32 J,bool Opening)
{
    // Heavy insulated leaf, drop-front oven, utility, sink and two overheads.
    constexpr float Durations[6]={1.14f,1.23f,.99f,.92f,.82f,.82f};
    return Durations[J]*(Opening?1.f:1.09f);
}
float K01LeafPosition(float X)
{
    // Continuous velocity at the three cam transitions. A longer pad at
    // the closed end simulates a yielding damper before gasket contact.
    constexpr float A=.32f, B=.21f;
    constexpr float Speed=1.f/(1.f-(A+B)*.5f);
    if(X<A)return Speed*.5f*X*X/A;
    if(X>1.f-B)return 1.f-Speed*.5f*(1.f-X)*(1.f-X)/B;
    return Speed*(X-.5f*A);
}
float K01LeafPhase(float Fraction)
{
    if(Fraction<=0.f||Fraction>=1.f)return Fraction;
    float L=0.f,U=1.f;
    for(int32 I=0;I<24;++I){
        const float T=(L+U)*.5f;
        if(K01LeafPosition(T)<Fraction)L=T;
        else U=T;
    }
    return .5f*(U+L);
}
}
void AWayfarerCabinPresentation::AdvanceGalleyDoors(float Delta)''')
    replace(c,'        const float Next=FMath::FInterpConstantTo(D.Angle,Target,Delta,105.f);','''        const float Phase=FMath::Clamp(D.Travel+(D.Open?Delta:-Delta)/K01LeafSeconds(I,D.Open),0.f,1.f);
        const float Next=S.MaxDegrees*K01LeafPosition(Phase);
        if(Next==D.Angle){D.Travel=Phase;continue;}''')
    replace(c,'                D.Angle=Next;','''                D.Travel=Phase;
                D.Angle=Next;''')
    replace(c,'bool AWayfarerCabinPresentation::InspectGalley(int32 Index,float Fraction)','''bool AWayfarerCabinPresentation::InspectStroke(int32 Index,int32 Pulse,int32 Ticks)
{
    if(Index<0||Index>=UE_ARRAY_COUNT(GalleySpec)||Ticks<0||Ticks>180)return false;
    GalleyHold=true;
    auto& Door=GalleyDoors[Index];
    if(!Door.Hinge.IsValid())return false;
    if(Pulse!=0){
        ToggleGalleyDoor(GalleySpec[Index].Action);
        if(Door.Open!=(Pulse>0))return false;
    }
    for(int32 J=0;J<Ticks;++J)AdvanceGalleyDoors(1.f/60.f);
    return true;
}
bool AWayfarerCabinPresentation::InspectGalley(int32 Index,float Fraction)''')
    replace(c,'    for(int N=0;N<100 && FMath::Abs(Target-Door.Angle)>.001f;++N){','''    const float At=K01LeafPhase(Fraction);
    for(int N=0;N<128 && (FMath::Abs(Target-Door.Angle)>.001f || ((Fraction==0.f || Fraction==1.f) && Door.Angle!=Target));++N){''')
    replace(c,'AdvanceGalleyDoors(FMath::Min(1.f/60.f,FMath::Abs(Target-Before)/105.f));','''float Remaining=FMath::Abs(At-Door.Travel)*K01LeafSeconds(Index,Opening);
        if(Fraction==0.f||Fraction==1.f)Remaining+=.00002f;
        AdvanceGalleyDoors(FMath::Min(1.f/60.f,Remaining));''')
    replace(a,'    if(WarmFrames==0 && !R.FixtureDirectory.IsEmpty() && D->HasField(TEXT("kitchen"))){','''    if(WarmFrames==0 && !R.FixtureDirectory.IsEmpty() && D->HasField(TEXT("leafTicks"))){
        if(!Check(TEXT("timed leaf stroke"),R.Cabin->InspectStroke(I(D,"leaf"),I(D,"leafPulse"),I(D,"leafTicks"))))return Finish(false);
    }
    if(WarmFrames==0 && !R.FixtureDirectory.IsEmpty() && D->HasField(TEXT("kitchen"))){''')
