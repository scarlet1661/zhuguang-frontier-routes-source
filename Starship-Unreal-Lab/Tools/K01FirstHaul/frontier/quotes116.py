"""ZG-DESK-116. The voyage screen over the mess table gets a page with the next port's prices, and the seat says when
there is time to go and look. Text in four sources, no header, no save field, no rule of the game."""


def install(change, read, unit):
    change('CabinPresentation.cpp',
        ('// A second physical panel at the original mess binding. Does not take over a helm target.\n',
         unit('quotes116_rule.inl') + '// A second physical panel at the original mess binding. Does not take over a helm target.\n'),
        ('    int32 Page=0, Level=4;\n    SLATE_BEGIN_ARGS(SK01Mess1031)',
         '    int32 Page=0, Level=4;\n    bool Newer116=false, Offered116=false;\n    WFQuotes116::FPage Quotes116;\n    FString Basis116;\n    SLATE_BEGIN_ARGS(SK01Mess1031)'),
        ('    virtual FVector2D ComputeDesiredSize(float)const override{return FVector2D(1024,512);}\n    virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle&,bool)const override{\n        auto Ink=[this](const TCHAR* Hex){auto C=FLinearColor(FColor::FromHex(Hex));const float B=.16f+.21f*Level;',
         unit('quotes116_feed.inl') + '    virtual FVector2D ComputeDesiredSize(float)const override{return FVector2D(1024,512);}\n    virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle&,bool)const override{\n        auto Ink=[this](const TCHAR* Hex){auto C=FLinearColor(FColor::FromHex(Hex));const float B=.16f+.21f*Level;'),
        ('        if(Page){\n            Label(86,75,TEXT("货舱"),31,Sea,387);\n',
         unit('quotes116_page.inl') + '            Label(86,75,TEXT("货舱"),31,Sea,387);\n'),
        ('        const int32 Segments=FMath::Clamp(Total,1,48);\n        const double Pitch=920./Segments;\n',
         '        if(Page==1)return Layer;\n        const int32 Segments=FMath::Clamp(Total,1,48);\n        const double Pitch=920./Segments;\n'),
        ('        if(AdjustMessWheel(Axis-Into*5.,Into,J?1:-1)<0)return false;\n',
         '        // On a quote page that is out of date the key takes in the new report, and the page stays.\n'
         '        const bool Refresh=J==1&&MessPanel.IsValid()&&MessPanel->Page==1&&MessPanel->Newer116;\n'
         '        if(!Refresh&&AdjustMessWheel(Axis-Into*5.,Into,J?1:-1)<0)return false;\n'),
        ('        else MessPanel->Page=1-MessPanel->Page;\n',
         '        else if(MessPanel->Offered116)MessPanel->Page=(MessPanel->Page+(Step>0?1:2))%3;\n        else MessPanel->Page=MessPanel->Page?0:2;\n'),
        ('(MessPanel->Level-4)*28.:MessPanel->Page*45.', '(MessPanel->Level-4)*28.:(MessPanel->Offered116?MessPanel->Page:MessPanel->Page/2)*45.'),
        ('Projection.Docked && Game.Session.Stage()==TEXT("available") && Game.Session.Dock()!=TEXT("industrial_exchange")))MessGlass->RequestRedraw();\n',
         'Projection.Docked && Game.Session.Stage()==TEXT("available") && Game.Session.Dock()!=TEXT("industrial_exchange")))MessGlass->RequestRedraw();\n'
         '        if(MessGlass.IsValid() && MessPanel->Take116(Game)){\n'
         '            if(!MessPanel->Page && WheelPage.IsValid())WheelPage->SetRelativeLocationAndRotation(FVector::ZeroVector,FQuat::Identity);\n'
         '            MessGlass->RequestRedraw();\n'
         '        }\n'))
    change('GameRuntime.cpp',
        ('void AWayfarerGameRuntime::Interact(){', 'namespace WFQuotes116 { void Receive(FWayfarerGameplay& G); }\nvoid AWayfarerGameRuntime::Interact(){'),
        ('    if(Cabin&&Cabin->PressCabinKey(Id))return;',
         '    if(Cabin&&Cabin->PressCabinKey(Id)){if(Id==TEXT("RoutePage")&&Cabin->MessReadback()/10==1)WFQuotes116::Receive(*Game);return;}'))
    change('ClientHUD.cpp',
        ('#include "Fonts/FontMeasure.h"\n',
         '#include "Fonts/FontMeasure.h"\n'
         '// The rules of the voyage screen stand with the screen, in WayfarerCabinPresentation.cpp.\n'
         'namespace WFQuotes116 {\n'
         'bool Open(const FWayfarerGameplay& G,const WFUI225::FSnapshot& V);\n'
         'FString Walk(const FWayfarerGameplay& G,const WFUI225::FSnapshot& V);\n'
         'FString KeyHint(const FWayfarerGameplay& G,int32 Page);\n'
         '}\n'),
        ('        return FlightUI.Next;\n    }\n    FString FlightStrip()const',
         '        return FlightUI.Next.IsEmpty()&&!G.Seated&&!G.External?WFQuotes116::Walk(G,UI):FlightUI.Next;\n    }\n    FString FlightStrip()const'),
        ('        Key+=TEXT("|counter:")+G.StationService;\n',
         '        Key+=TEXT("|counter:")+G.StationService;\n        if(Bench==EBench::Helm&&WFQuotes116::Open(G,UI))Key+=TEXT("|quotes");\n'),
        ('        if(Id==TEXT("RoutePage"))return TEXT("E 切换航程页");\n',
         '        if(Id==TEXT("RoutePage")&&Runtime->Cabin)return WFQuotes116::KeyHint(*Runtime->Game,Runtime->Cabin->MessReadback()/10);\n'))
    change('Workbench298.inl',
        ('G.External?TEXT("进入船内 · E"):TEXT("离座 · E")',
         'G.External?TEXT("进入船内 · E"):WFQuotes116::Open(G,UI)?TEXT("离座看行情 · E"):TEXT("离座 · E")'))