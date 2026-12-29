// In a hard glance the physical glass has already left the frustum.
// Carry just the two changing readings to the visor. Never steer the view.
    if(!Pursuit404&&!UI.Docked&&!G.External&&G.Seated){
        const auto Glance385=[this]()->FRotator{
            if(Runtime.IsValid()&&Runtime->GetWorld())
                if(auto* At385=Runtime->GetWorld()->GetFirstPlayerController())
                    return At385->GetControlRotation().GetNormalized();
            return FRotator(-8.,0.,0.);
        };
        static const FSlateRoundedBoxBrush Visor385(FLinearColor(.003f,.012f,.018f,.94f),5.f);
        auto Rate385=Dynamic([this]()->FString{
            const double V=UI.Speed;
            if(!FMath::IsFinite(V)||V<0.)return TEXT("—");
            const double Unit=V>=1.e6?1.e6:V>=1.e4?1.e3:1.;
            const auto Speed385=V>=100.&&Unit==1.?FString::Printf(TEXT("%.0f"),V):FString::Printf(TEXT("%.1f"),V/Unit);
            return Speed385+(Unit>1000.?TEXT(" Mm/s"):Unit>1.?TEXT(" km/s"):TEXT(" m/s"));
        },21);
        Rate385->SetAutoWrapText(false);
        Rate385->SetColorAndOpacity(FLinearColor(.94f,.97f,.97f));
        auto Cue385=Dynamic([this,Glance385]()->FString{
            const bool Valid385=UI.DynamicVisible&&UI.Guide.Valid&&UI.Guide.Distance>=.5
                &&FMath::IsFinite(UI.Guide.RightDegrees)&&FMath::IsFinite(UI.Guide.UpDegrees);
            const double Angle385=FRotator::NormalizeAxis((Valid385?UI.Guide.RightDegrees:0.)-Glance385().Yaw);
            const TCHAR* Name385=!Valid385?TEXT("船首"):UI.HasBerthPlot?TEXT("泊位"):TEXT("引导点");
            const int32 Degrees385=FMath::RoundToInt(FMath::Abs(Angle385));
            const FString Side385=Degrees385==180?FString(TEXT("正后")):Degrees385==0?FString(TEXT("正前")):
                FString::Printf(TEXT("%s %d°"),Angle385<0.?TEXT("左"):TEXT("右"),Degrees385);
            return FString(Name385)+TEXT("  ")+Side385;
        },18);
        Cue385->SetAutoWrapText(false);
        Cue385->SetColorAndOpacity(FLinearColor(.25f,.86f,.82f));
        Frame->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(34,86,0,0)
        [SNew(SBorder).BorderImage(&Visor385).Padding(12,6)
            .Visibility_Lambda([this,Glance385](){
                if(!Runtime.IsValid()||!Runtime->Game||Runtime->Game->Paused||!Runtime->Game->Seated||
                   Runtime->Game->External||!Runtime->Game->Panel.IsEmpty()||UI.Docked||Bench!=EBench::Helm||ExtraServices)
                    return EVisibility::Collapsed;
                const auto R385=Glance385();
                return FMath::Abs(R385.Yaw)>12.||R385.Pitch>-3.5||R385.Pitch<-25.?
                    EVisibility::HitTestInvisible:EVisibility::Collapsed;
            })
            [SNew(SHorizontalBox)
                +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)
                    [SNew(SBox).MinDesiredWidth(115)[Rate385]]
                +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(10,0,0,0)[Cue385]]];
    }
    static const FSlateRoundedBoxBrush KeyShade385(FLinearColor(.002f,.008f,.014f,.83f),5.f);
