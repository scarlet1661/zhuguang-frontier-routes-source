"""Hand gaze back on exit; introduce flight UI when the physical view has cleared the seat."""
def install(read,write,patch,fade_edges):
    f='WayfarerCharacter.h'
    s=patch(read(f),'    void BoardPilot();','''    void BoardPilot();
    float BoardChrome() const {
        if(!StepThrough||External)return 1.f;
        return float(FMath::SmoothStep(.59,.98,Seated?StepProgress:1.-StepProgress));
    }''')
    write(f,patch(s,'    FQuat StepFacing=FQuat::Identity;', '''    FQuat StepFacing=FQuat::Identity,StepSeatedFacing=FQuat::Identity;'''))
    f='WayfarerCharacter.cpp'
    s=patch(read(f),'    const bool WasSeated=Seated;', '''    const bool WasSeated=Seated;
    const FQuat BeforeLook=GetControlRotation().Quaternion();''')
    s=patch(s,'    if(!StepThrough){\n        StepOrigin', '''    if(WasSeated)StepSeatedFacing=BeforeLook;
    if(!StepThrough){
        StepOrigin''')
    s=patch(s,'Seated?View.Rotation.Quaternion():FQuat::Identity;', 'Seated?View.Rotation.Quaternion():StepSeatedFacing;')
    write(f,s)
    if fade_edges:
        # Slate normally draws rounded outlines even when a parent has zero
        # opacity. Follow the fill all the way down, including a disabled CTA.
        f='WayfarerWorkbenchColors.h'
        s=patch(read(f),'auto Box=[&](FLinearColor C){return FSlateRoundedBoxBrush(C,0.f,Stroke,Border);};','''auto FadeLine=[](FSlateRoundedBoxBrush Brush){
                Brush.OutlineSettings.bUseBrushTransparency=true;
                return Brush;
            };
            auto Box=[&](FLinearColor C){return FadeLine(FSlateRoundedBoxBrush(C,0.f,Stroke,Border));};''')
        s=patch(s,'.SetDisabled(FSlateRoundedBoxBrush(SRGB(TEXT("131c1f")),0.f,SRGB(TEXT("2c3a3f")),1.f));',
                '.SetDisabled(FadeLine(FSlateRoundedBoxBrush(SRGB(TEXT("131c1f")),0.f,SRGB(TEXT("2c3a3f")),1.f)));')
        write(f,s)
    f='WayfarerClientHUD.cpp'
    s=patch(read(f),'        const bool Arriving=WFEntry::IsCovering();','''        // Keep pause, menus and deliberate workbench commands live mid-step.
        if(Root.IsValid()&&Runtime.IsValid()&&Runtime->Player&&Runtime->Game){
            const auto& SessionView=*Runtime->Game;
            const bool QuietStep=!SessionView.Paused&&SessionView.Panel.IsEmpty()&&!SessionView.ReportOpen&&
                (!SessionView.Seated||Bench==EBench::Helm)&&!ExtraServices&&!DetailsVisible;
            const float StepAlpha=QuietStep?Runtime->Player->BoardChrome():1.f;
            if(StepAlpha<1.f||Root->GetRenderOpacity()<1.f){
                Root->SetRenderOpacity(StepAlpha);
                Root->SetVisibility(StepAlpha<.5f?EVisibility::HitTestInvisible:EVisibility::SelfHitTestInvisible);
            }
        }
        const bool Arriving=WFEntry::IsCovering();''')
    write(f,s)
