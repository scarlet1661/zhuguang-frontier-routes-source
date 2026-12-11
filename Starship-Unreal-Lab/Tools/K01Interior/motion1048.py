"""Private habitat wind-down. Fixture inputs are speed/heading samples, never vertex offsets."""
def stage(source,apply,pleats=False):
    def replace(path,a,b):
        text=path.read_text(encoding='utf8')
        assert text.count(a)==1,a
        path.write_text(text.replace(a,b),encoding='utf8')
    h=source/'WayfarerCabinPresentation.h'
    k=source/'WayfarerKestrelHelm.cpp'
    a=source/'HelmInstallAudit.inl'
    replace(h,'    bool GalleyHold=false;', '''    bool GalleyHold=false;
    TWeakObjectPtr<UMaterialInstanceDynamic> BerthFabric;
    FVector2f FabricTilt=FVector2f::ZeroVector, FabricRate=FVector2f::ZeroVector;
    float FabricSpeed=0.f,FabricHeading=0.f;
    bool FabricPrimed=false, FabricFixture=false;
    void AdvanceFabric(float Dt,float Speed,float Heading,bool Docked);
    bool InspectFabric(int32 Frame);''')
    replace(k,'                    if(Side>=0){','''                    if(MatName==TEXT("MI_Sway1048") && S(D,"name")==TEXT("Sleep curtain")){
                        BerthFabric=C->CreateDynamicMaterialInstance(Slot);
                        C->SetBoundsScale(1.13f);
                    }
                    if(Side>=0){''')
    mark='void AWayfarerCabinPresentation::Apply(const FWayfarerGameplay& Game,float Delta,float BoardingExtension)'
    replace(apply,mark,'''void AWayfarerCabinPresentation::AdvanceFabric(float Dt,float Speed,float Heading,bool Docked)
{
    UMaterialInstanceDynamic* MID=BerthFabric.Get();
    if(!MID || Dt<=0.f)return;
    // Ignore the velocity discontinuity on a load or a long stall.
    FVector2f Target=FVector2f::ZeroVector;
    if(FabricPrimed && Dt<.25f && !Docked){
        const float Lateral=.5f*(Speed+FabricSpeed)*FMath::FindDeltaAngleRadians(FabricHeading,Heading)/Dt;
        Target=FVector2f(-Lateral,(Speed-FabricSpeed)/Dt)*.0042f;
        Target=Target.GetClampedToMaxSize(.075f);
    }
    FabricPrimed=!Docked;
    FabricSpeed=Speed;
    FabricHeading=Heading;
    if(Target.IsNearlyZero(1.e-6f) && FabricTilt.IsZero() && FabricRate.IsZero())return;
    const float T=FMath::Min(.1f,Dt);
    const int32 Steps=FMath::Max(1,FMath::CeilToInt(T*120.f));
    const float H=T/Steps;
    for(int32 J=0;J<Steps;++J){
        FabricRate+=((Target-FabricTilt)*33.f-FabricRate*5.6f)*H;
        FabricTilt=(FabricTilt+FabricRate*H).GetClampedToMaxSize(.10471975f);
    }
    if(Target.IsNearlyZero(1.e-6f) && FabricTilt.IsNearlyZero(2.e-5f) && FabricRate.IsNearlyZero(1.e-4f)){
        FabricRate=FabricTilt=FVector2f::ZeroVector;
    }
    MID->SetVectorParameterValue(TEXT("CurtainSwing"),FLinearColor(FabricTilt.X,FabricTilt.Y,0.f,0.f));
}
bool AWayfarerCabinPresentation::InspectFabric(int32 Frame)
{
    if(!BerthFabric.IsValid()||Frame<0||Frame>420)return false;
    FabricFixture=true;
    FabricRate=FabricTilt=FVector2f::ZeroVector;
    FabricPrimed=false;
    BerthFabric->SetVectorParameterValue(TEXT("CurtainSwing"),FLinearColor::Black);
    for(int32 F=0;F<=Frame;++F){
        const float Speed=.3f*FMath::Clamp(F,0,44)-.3f*FMath::Clamp(F-96,0,44);
        const float Heading=.018f*FMath::Clamp(F-44,0,40);
        AdvanceFabric(1.f/60.f,Speed,Heading,false);
    }
    return true;
}
'''+mark)
    replace(apply,'    if(!GalleyHold)AdvanceGalleyDoors', '''    if(!FabricFixture && !Game.Paused)AdvanceFabric(Delta,Game.Flight.Speed,-Game.Flight.State.Yaw,!Game.Flight.State.Dock.IsEmpty());
    if(!GalleyHold)AdvanceGalleyDoors''')
    mark='    if(WarmFrames==0 && !R.FixtureDirectory.IsEmpty() && D->HasField(TEXT("leafTicks"))){'
    replace(a,mark,'''    if(WarmFrames==0 && !R.FixtureDirectory.IsEmpty() && D->HasField(TEXT("fabricFrame"))){
        if(!Check(TEXT("fabric response"),R.Cabin->InspectFabric(I(D,"fabricFrame"))))return Finish(false);
    }
'''+mark)
    replace(a,'        Samples.Add(V(SampleObj).Data);','''        if(R.Cabin->FabricFixture){
            SampleObj->SetNumberField(TEXT("swingX"),R.Cabin->FabricTilt.X);
            SampleObj->SetNumberField(TEXT("swingY"),R.Cabin->FabricTilt.Y);
        }
        Samples.Add(V(SampleObj).Data);''')
    if pleats:
        # Travel time from tie to hem varies with fold depth. Give the shader
        # actual angular velocity rather than a wall clock or looping sine.
        replace(apply,'    MID->SetVectorParameterValue(TEXT("CurtainSwing")','''    MID->SetVectorParameterValue(TEXT("CurtainRate"),FLinearColor(FabricRate.X,FabricRate.Y,0,0));
    MID->SetVectorParameterValue(TEXT("CurtainSwing")''')
        replace(apply,'    BerthFabric->SetVectorParameterValue(TEXT("CurtainSwing")','''    BerthFabric->SetVectorParameterValue(TEXT("CurtainRate"),FLinearColor::Black);
    BerthFabric->SetVectorParameterValue(TEXT("CurtainSwing")''')
        replace(a,'            SampleObj->SetNumberField(TEXT("swingY"),R.Cabin->FabricTilt.Y);','''            SampleObj->SetNumberField(TEXT("swingY"),R.Cabin->FabricTilt.Y);
            SampleObj->SetNumberField(TEXT("rateX"),R.Cabin->FabricRate.X);
            SampleObj->SetNumberField(TEXT("rateY"),R.Cabin->FabricRate.Y);''')
