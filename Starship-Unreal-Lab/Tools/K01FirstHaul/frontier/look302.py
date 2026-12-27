"""Three observer-independent view settings. Preserve 301 camera gains and gating."""
def install(change,read,unit):
    pivot='#include "WayfarerCharacter.h"'
    change('Character.cpp',
        (pivot,pivot+'\n'+unit('look302.inl')),
        ('    if(External){if(Dragging&&(X!=0||Y!=0)){',
         '''    if((External||Seated)&&!Dragging)return;
    if(X==0&&Y==0)return;
    WFLook302::Apply(External,Seated,X,Y);
    if(External){if(Dragging&&(X!=0||Y!=0)){'''),
        ('    if(Seated&&!Dragging)return;\n    auto R=PC->GetControlRotation();','    auto R=PC->GetControlRotation();'))
    # The original .inl is signed with the existing distribution. Expand it only
    # where the settings panel is instantiated so no additional cook is needed.
    s=read('WayfarerTitle316.inl')
    def swap(a,b):
        nonlocal s
        if s.count(a)!=1:raise ValueError('title anchor: '+a)
        s=s.replace(a,b)
    swap('void SelectTitle(const FString& Id){','''TSharedRef<SSlider> LookTrack302(int32 I){
    return SNew(SSlider).MinValue(25.f).MaxValue(250.f).StepSize(5.f).IsFocusable(false)
        .SliderBarColor(WFBenchColor::Secondary).SliderHandleColor(WFBenchColor::Amber)
        .Value_Lambda([I](){return float(WFLook302::Rate(I));})
        .OnValueChanged_Lambda([I](float V){WFLook302::Slide(I,V);})
        .OnMouseCaptureEnd_Lambda([this](){if(WFLook302::Commit())Rebuild();});
}
static const TCHAR* LookName302(int32 I){
    return I==0?TEXT("步行"):I==1?TEXT("坐姿"):TEXT("外景");
}
static FString LookPercent302(int32 I){return FString::Printf(TEXT("%d%%"),WFLook302::Rate(I));}
static FString LookFlip302(int32 I){return WFLook302::Flipped(I)?TEXT("反转纵轴  开"):TEXT("反转纵轴  关");}
void SelectTitle(const FString& Id){''')
    swap('}else if(Id==TEXT("motion")){','''}else if(TitleSettings&&Id.StartsWith(TEXT("look."))){
        if(Id==TEXT("look.reset"))WFLook302::Edit(-1,0);
        else for(int32 I=0;I<3;++I){
            const FString Base=FString::Printf(TEXT("look.%d."),I);
            if(Id==Base+TEXT("minus"))WFLook302::Edit(I,-1);
            if(Id==Base+TEXT("plus"))WFLook302::Edit(I,1);
            if(Id==Base+TEXT("flip"))WFLook302::Edit(I,0);
        }
        Rebuild();TitleIndex=FMath::Max(0,TitleActions.Find(Id));
    }else if(Id==TEXT("motion")){''')
    a=s.index('        // The switch stays')
    b=s.index('    }else if(TitleCredits){',a)
    swap(s[a:b],'''        auto Glass=SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
            .BorderBackgroundColor(SRGB(TEXT("06101bd8"))).Visibility(EVisibility::HitTestInvisible);
        Place(2,72,273,728,541,Glass);
        Place(2,110,301,325,48,WatchLabel(TEXT("视角灵敏度"),21,Amber));
        Item(TEXT("look.reset"),TEXT("恢复默认"),2,589,296,192,57,18);
        for(int32 I=0;I<3;++I){
            const float Y=366.f+I*75.f;
            const FString Base=FString::Printf(TEXT("look.%d."),I);
            Place(2,110,Y,79,60,SNew(SBox).VAlign(VAlign_Center)[WatchLabel(LookName302(I),20,WFBenchColor::Text)]);
            Item(Base+TEXT("minus"),TEXT("-"),2,183,Y,65,60,24);
            Place(2,254,Y+6,178,48,LookTrack302(I));
            Item(Base+TEXT("plus"),TEXT("+"),2,437,Y,65,60,22);
            Place(2,500,Y,88,60,SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)
                [SNew(STextBlock).Text_Lambda([I](){return T(LookPercent302(I));}).Font(Engrave(21,20)).ColorAndOpacity(Amber)]);
            Item(Base+TEXT("flip"),LookFlip302(I),2,596,Y,192,60,19);
        }
        Item(TEXT("motion"),Motion->Reduced?TEXT("减少动态效果　开"):TEXT("减少动态效果　关"),2,88,611,425,60,19);
        Item(TEXT("back"),TEXT("返回"),2,88,714,230,60,20);
''')
    pause='''                Body->AddSlot().AutoHeight().Padding(0,12,0,5)[WatchLabel(TEXT("视角灵敏度"),16,WFBenchColor::Secondary)];
                for(int32 I=0;I<3;++I){
                    auto Row302=SNew(SHorizontalBox);
                    auto Change302=[this,I](int32 Step){WFLook302::Edit(I,Step);Rebuild();};
                    Row302->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[Dynamic([I](){return FString(LookName302(I))+TEXT("  ")+LookPercent302(I);},17)];
                    Row302->AddSlot().AutoWidth().Padding(2,0)[Button(TEXT("-"),[Change302](){Change302(-1);},WFLook302::Rate(I)>25)];
                    Row302->AddSlot().AutoWidth().Padding(2,0)[Button(TEXT("+"),[Change302](){Change302(1);},WFLook302::Rate(I)<250)];
                    Row302->AddSlot().AutoWidth().Padding(2,0)[Button(LookFlip302(I),[Change302](){Change302(0);},true,FString(),WFLook302::Flipped(I))];
                    Body->AddSlot().AutoHeight().Padding(0,3,0,0)[Row302];
                    Body->AddSlot().AutoHeight().Padding(1,0,3,3)[SNew(SBox).HeightOverride(26.f)[LookTrack302(I)]];
                }
                Body->AddSlot().AutoHeight().Padding(0,5,0,9)[Button(TEXT("恢复视角默认值"),[this](){WFLook302::Edit(-1,0);Rebuild();})];
'''
    slot='                Cmd(Body,TEXT("报告问题   F8"),TEXT("report"));'
    change('ClientHUD.cpp',
       (pivot,pivot+'\n#include "Widgets/Input/SSlider.h"\nnamespace WFLook302 {int32 Rate(int32);bool Flipped(int32);void Edit(int32,int32);void Slide(int32,float);bool Commit();}'),
       ('void BuildTree(FString Key){','void BuildTree(FString Key){\n        WFLook302::Commit();'),
       ('#include "WayfarerTitle316.inl"',s),
       (slot,pause+slot))

def presentation(change):
    change('ClientHUD.cpp',
        ('#include "Widgets/Input/SSlider.h"', '#include "Widgets/Input/SSlider.h"\n#include "Brushes/SlateRoundedBoxBrush.h"'),
        ('TSharedRef<SSlider> LookTrack302(int32 I){', '''TSharedRef<SSlider> LookTrack302(int32 I){
    static const FSliderStyle Rail303=FSliderStyle()
        .SetNormalBarImage(FSlateRoundedBoxBrush(FLinearColor(.58f,.65f,.70f,1.f)))
        .SetHoveredBarImage(FSlateRoundedBoxBrush(FLinearColor::White))
        .SetNormalThumbImage(FSlateRoundedBoxBrush(FLinearColor::White,FVector2f(15.f,15.f)))
        .SetHoveredThumbImage(FSlateRoundedBoxBrush(FLinearColor::White,FVector2f(15.f,15.f)))
        .SetBarThickness(4.f);'''),
        ('.SliderBarColor(WFBenchColor::Secondary).SliderHandleColor(WFBenchColor::Amber)',
         '.Style(&Rail303).SliderBarColor(WFBenchColor::Secondary).SliderHandleColor(WFBenchColor::Amber)'),
        ('.WidthOverride(392).MaxDesiredHeight(670)[SAssignNew(Scroll,SScrollBox)',
         '.WidthOverride(392).MaxDesiredHeight(825)[SAssignNew(Scroll,SScrollBox)'))

def observer(hud, patch):
    # Route gestures through the same virtual offscreen Slate user as the freight lens.
    # Only the observer knows these handles. Never assign a preference directly.
    hud=patch(hud,'TSharedRef<SSlider> LookTrack302(int32 I){',
              'TWeakPtr<SWidget> SliderTargets302[3];\nTSharedRef<SSlider> LookTrack302(int32 I){')
    hud=patch(hud,'return SNew(SSlider).MinValue','auto Slider302=SNew(SSlider).MinValue')
    end='.OnMouseCaptureEnd_Lambda([this](){if(WFLook302::Commit())Rebuild();});'
    hud=patch(hud,end,end+'\n    SliderTargets302[I]=Slider302;return Slider302;')
    hud=patch(hud,'if(Op==TEXT("state") && Arg==TEXT("pointer") && FreightLens252){',
              'if(Op==TEXT("state") && ((Arg==TEXT("pointer")&&FreightLens252)||Arg==TEXT("lookslide"))){')
    hud=patch(hud,'DeferredPadPress=[this,In,Packet,Origin,Buttons](){',
              'const bool OnSlide302=Arg==TEXT("lookslide");\n        DeferredPadPress=[this,In,Packet,Origin,Buttons,OnSlide302](){')
    hud=patch(hud,'auto TargetPad=ActiveMiniature.Pin();','''TSharedPtr<SWidget> TargetPad;
            if(OnSlide302){
                const int32 Row302=I(In,"index");
                if(Row302>=0&&Row302<3)TargetPad=SliderTargets302[Row302].Pin();
            }else TargetPad=ActiveMiniature.Pin();''')
    hud=patch(hud,'auto& DeckLens=*FreightLens252;','''if(OnSlide302){
                            Reading->SetBoolField(TEXT("hit"),bHitsPad);
                            Reading->SetBoolField(TEXT("before"),bHoldingPad);
                            Reading->SetBoolField(TEXT("held"),SlatePerson->HasCapture(Finger));
                            Reading->SetBoolField(TEXT("handled"),bPadReply);
                            Reading->SetBoolField(TEXT("virtual"),SlatePerson->IsVirtualUser());
                            Reading->SetNumberField(TEXT("w"),PadSize.X);
                        }else{
                        auto& DeckLens=*FreightLens252;''')
    done='Packet->SetObjectField(TEXT("pointer"),PadResult);'
    hud=patch(hud,done,done+'\n                        }')
    # Do not set a camera or edit a preference here. Measure the two physical
    # angles of the same orbit vector used by the player's external view.
    return patch(hud,'    O::State(Packet);','''    if(Op==TEXT("state")&&Arg==TEXT("look302")){
        auto P=Make();
        P->SetArrayField(TEXT("rates"),Array({double(WFLook302::Rate(0)),double(WFLook302::Rate(1)),double(WFLook302::Rate(2))}));
        P->SetArrayField(TEXT("flips"),Array({int32(WFLook302::Flipped(0)),int32(WFLook302::Flipped(1)),int32(WFLook302::Flipped(2))}));
        P->SetArrayField(TEXT("arm"),Vector3(Pawn->OrbitState().Direction));
        P->SetBoolField(TEXT("flightCamera"),Pawn->FlightCameraCandidate);
        P->SetBoolField(TEXT("external"),Pawn->External);
        P->SetBoolField(TEXT("seated"),Pawn->Seated);
        P->SetBoolField(TEXT("settings"),TitleSettings);
        P->SetStringField(TEXT("focus"),TitleActions.IsValidIndex(TitleIndex)?TitleActions[TitleIndex]:FString());
        Packet->SetObjectField(TEXT("look302"),P);
    }
    O::State(Packet);''')

