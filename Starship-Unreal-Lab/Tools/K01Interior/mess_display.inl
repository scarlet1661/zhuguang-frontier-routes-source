// A second physical panel at the original mess binding. Does not take over a helm target.
class SK01Mess1031 final : public SLeafWidget {
    UFont* Typeface=nullptr;
    FString PortName, ModeText, NextPort;
    int32 Occupied=-1, Total=-1;
public:
    SLATE_BEGIN_ARGS(SK01Mess1031){} SLATE_ARGUMENT(UFont*,Font) SLATE_END_ARGS()
    void Construct(const FArguments& Args){Typeface=Args._Font;SetCanTick(false);}
    bool Update(const WFUI225::FSnapshot& V,int32 Count,int32 Capacity){
        if(PortName==V.CurrentPort && NextPort==V.Destination && ModeText==V.Mode && Occupied==Count && Total==Capacity)return false;
        PortName=V.CurrentPort;NextPort=V.Destination;ModeText=V.Mode;Occupied=Count;Total=Capacity;
        Invalidate(EInvalidateWidgetReason::Paint);
        return true;
    }
    virtual FVector2D ComputeDesiredSize(float)const override{return FVector2D(1024,512);}
    virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle&,bool)const override{
        auto Ink=[](const TCHAR* Hex){return FLinearColor(FColor::FromHex(Hex));};
        const auto Bg=Ink(TEXT("0E1D22")),Rail=Ink(TEXT("29414A")),Paper=Ink(TEXT("D1DAD5")),Sea=Ink(TEXT("7FC7B8")),Amber=Ink(TEXT("E7AD62"));
        auto Box=[&](double X,double Y,double W,double H,FLinearColor C){
            FSlateDrawElement::MakeBox(Out,Layer++,G.ToPaintGeometry(FVector2f(W,H),FSlateLayoutTransform(FVector2f(X,Y))),FCoreStyle::Get().GetBrush(TEXT("WhiteBrush")),ESlateDrawEffect::None,C);
        };
        auto Label=[&](double X,double Y,const FString& Value,int Pt,FLinearColor C,double Limit,bool AlignRight=false){
            FSlateFontInfo Info(Typeface,Pt);Info.TypefaceFontName=TEXT("Regular");
            auto Measure=FSlateApplication::Get().GetRenderer()->GetFontMeasureService();auto Extent=Measure->Measure(Value,Info);
            if(Extent.X>Limit){Info.Size=FMath::Max(1,FMath::FloorToInt(Info.Size*Limit/Extent.X));Extent=Measure->Measure(Value,Info);}
            FSlateDrawElement::MakeText(Out,Layer++,G.ToPaintGeometry(Extent,FSlateLayoutTransform(FVector2f(X-(AlignRight?Extent.X:0),Y-Extent.Y*.5))),Value,Info,ESlateDrawEffect::None,C);
        };
        Box(0,0,1024,512,Bg);
        Box(54,58,12,34,Sea);
        Label(86,75,ModeText,31,Sea,387);
        Label(970,75,TEXT("目的地"),31,Sea,280,true);
        Label(51,190,PortName,62,Paper,370);
        Label(972,190,NextPort,62,Paper,370,true);
        TArray<FVector2f> Course={{447,190},{562,190},{543,170},{562,190},{543,210}};
        FSlateDrawElement::MakeLines(Out,Layer++,G.ToPaintGeometry(),Course,ESlateDrawEffect::None,Amber,true,5);
        Box(54,278,916,3,Rail);
        Label(54,348,TEXT("货舱"),35,Paper,240);
        Label(968,348,FString::Printf(TEXT("%d / %d U"),Occupied,Total),40,Paper,500,true);
        const int32 Segments=FMath::Clamp(Total,1,48);
        const double Pitch=920./Segments;
        for(int32 I=0;I<Segments;++I){
            const double Fraction=FMath::Clamp(Occupied*1.0*Segments/FMath::Max(1,Total)-I,0.,1.);
            Box(54+I*Pitch,415,Pitch-6,37,Rail);
            if(Fraction>0)Box(54+I*Pitch,415,(Pitch-6)*Fraction,37,Amber);
        }
        return Layer;
    }
};
// INSERT AT DEVICE UPDATE
    if(HelmModuleCount>0 && InteriorModuleCount>0 && Font && !IsRunningCommandlet()){
        if(!MessGlass.IsValid()){
            if(const auto* Binding=Texts.Find(TEXT("instrument2"))){
                const auto& Dm=Binding->Data;
                auto* Wall=NewObject<UWidgetComponent>(this);AddInstanceComponent(Wall);Wall->SetupAttachment(RootComponent);
                Wall->SetMobility(EComponentMobility::Movable);Wall->SetWidgetSpace(EWidgetSpace::World);
                Wall->SetManuallyRedraw(true);Wall->SetBlendMode(EWidgetBlendMode::Masked);Wall->SetTwoSided(false);
                Wall->SetDrawSize(FVector2D(1024,512));Wall->SetBackgroundColor(FLinearColor::Black);
                Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);Wall->SetGenerateOverlapEvents(false);
                Wall->SetCastShadow(false);Wall->SetCanEverAffectNavigation(false);
                if(auto* Film=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Route552/MI_InstrumentMasked.MI_InstrumentMasked")))Wall->SetMaterial(0,Film);
                Wall->RegisterComponent();
                const FVector Nrm=Vec(A(Dm,"normal"));
                Wall->SetRelativeLocation(Vec(A(Dm,"position"))-Nrm*.215);
                Wall->SetRelativeRotation(FRotationMatrix::MakeFromXZ(Nrm,Vec(A(Dm,"up"))).ToQuat());
                Wall->SetRelativeScale3D(FVector(70./1024.));
                MessPanel=SNew(SK01Mess1031).Font(Font.Get());Wall->SetSlateWidget(MessPanel.ToSharedRef());MessGlass=Wall;
            }
        }
        if(MessGlass.IsValid() && MessPanel->Update(Projection,Used,Cap))MessGlass->RequestRedraw();
    }
