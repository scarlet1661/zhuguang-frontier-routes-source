// Port dispatch. The plate is baked; every label and every amount below is live.
// Keeping one brush per chart prevents previous slate trees referencing a reallocated brush.
struct FChartStock{
    TStrongObjectPtr<UTexture2D> Page;
    FSlateBrush Paper;
};
TMap<FString,TSharedPtr<FChartStock>> PortCharts;
static FString AtlasName(const FString& Place){
    if(Place==TEXT("relay"))return TEXT("Relay");
    if(Place==TEXT("haven"))return TEXT("Haven");
    if(Place==TEXT("meadow"))return TEXT("Meadow");
    if(Place==TEXT("agri_surface"))return TEXT("Agri");
    if(Place==TEXT("mine_surface"))return TEXT("Mines");
    return TEXT("Outer");
}
const FSlateBrush* PortPhoto(const FString& Place){
    const FString Key=AtlasName(Place);
    auto& Page=PortCharts.FindOrAdd(Key);
    if(!Page.IsValid()){
        const FString Address=FString::Printf(TEXT("/Game/FirstHaulPrint/T_%s.T_%s"),*Key,*Key);
        Page=MakeShared<FChartStock>();
        Page->Page.Reset(LoadObject<UTexture2D>(nullptr,*Address));
        if(!Page->Page.IsValid())UE_LOG(LogTemp,Error,TEXT("Cannot display chart %s"),*Address);
        Page->Paper.DrawAs=ESlateBrushDrawType::Image;
        Page->Paper.ImageSize=FVector2f(3.f,1.f);
        Page->Paper.SetResourceObject(Page->Page.Get());
    }
    if(!Page->Page.IsValid())return FCoreStyle::Get().GetBrush("BlackBrush");
    return &Page->Paper;
}
TSharedRef<STextBlock> WatchLabel(const FString& Text,int32 Size,FLinearColor Ink,bool Digits=false){
    FSlateFontInfo Face=Style(Size);
    if(Digits){
        const FString Path=FPaths::ProjectContentDir()/TEXT("Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf");
        if(FPaths::FileExists(Path))Face=FSlateFontInfo(Path,Size);
    }
    return SNew(STextBlock).Text(T(Text)).Font(Face).ColorAndOpacity(Ink);
}
TSharedRef<SWidget> GaugeRail(float Wide,float High,FLinearColor Ink){
    auto Rail=SNew(SBox).HeightOverride(High);
    if(Wide>0.f)Rail->SetWidthOverride(Wide);
    Rail->SetContent(SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush")).ColorAndOpacity(Ink));
    return Rail;
}
void Ruling(TSharedRef<SVerticalBox> Below,float Space=10.f){
    Below->AddSlot().AutoHeight().Padding(0,Space)[GaugeRail(0,1.f,Ink298(TEXT("31434a")))];
}
void ChartWindow(TSharedRef<SVerticalBox> Body,const FString& Place,const FString& Caption,bool Wide=false){
    if(Place.IsEmpty())return;
    const auto Size=Place.Len()>16?24:30;
    auto Title=SNew(SVerticalBox);
    Title->AddSlot().AutoHeight().Padding(0,0,0,8)[WatchLabel(Caption,16,Ink298(TEXT("adc6ce")))];
    Title->AddSlot().AutoHeight()[WatchLabel(WFEconomy::PortName(Place),Size,WFBenchColor::Text)];
    Title->AddSlot().AutoHeight().Padding(0,16,0,0).HAlign(HAlign_Left)
        [GaugeRail(31.f,3.f,Place==TEXT("meadow")?WFBenchColor::Good:WFBenchColor::Amber)];
    auto Cover=SNew(SBox).HeightOverride(Wide?266.f:196.f)[SNew(SOverlay)
        +SOverlay::Slot()[SNew(SImage).Image(PortPhoto(Place))]
        +SOverlay::Slot().Padding(Wide?33.f:23.f,0).VAlign(VAlign_Center).HAlign(HAlign_Left)[Title]];
    Body->AddSlot().AutoHeight().Padding(0,0,0,18)[Cover];
}
// These are the units on the bill. The live rack layout, with 8 U or
// 4 U per position, is kept separate from the supplier's list of contents.
void CargoSlip(TSharedRef<SVerticalBox> Body,const Map& Quote,const Map& Data){
    const auto* Batch=WFCatalog::StateContract(Data);
    if(!Batch||Batch->Id!=S(Quote,"id"))return;
    const bool Paid=B(Quote,"settled");
    auto Columns=SNew(SHorizontalBox);
    Columns->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(S(Quote,"name"),25,WFBenchColor::Text)];
    Columns->AddSlot().AutoWidth().VAlign(VAlign_Center)
        [WatchLabel(FString::Printf(TEXT("%d U"),Batch->Units()),29,WFBenchColor::Text,true)];
    Body->AddSlot().AutoHeight().Padding(0,11,0,11)[Columns];
    ChartWindow(Body,S(Quote,"destination"),Paid?TEXT("交付港"):TEXT("收货港"),true);
    Body->AddSlot().AutoHeight().Padding(0,9)[WatchLabel(TEXT("运单明细"),19,WFBenchColor::Secondary)];
    auto Items=SNew(SVerticalBox);
    int32 N=0;
    for(const FString& Item:Batch->Batches){
        ++N;
        Ruling(Items,3.f);
        auto Contents=SNew(SHorizontalBox);
        Contents->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,24,0)
            [WatchLabel(FString::Printf(TEXT("%02d"),N),19,WFBenchColor::Muted,true)];
        Contents->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(Item,20,WFBenchColor::Text)];
        Contents->AddSlot().AutoWidth().VAlign(VAlign_Center)
            [WatchLabel(FString::Printf(TEXT("%d U"),Batch->Units()/Batch->Batches.Num()),24,WFBenchColor::Text,true)];
        Items->AddSlot().AutoHeight().Padding(2,4)[Contents];
    }
    Body->AddSlot().FillHeight(1.f)[SNew(SScrollBox)+SScrollBox::Slot()[Items]];
}
void BalanceStub(TSharedRef<SVerticalBox> Box){
    auto Slip=SNew(SVerticalBox);
    Ruling(Slip,13.f);
    Slip->AddSlot().AutoHeight()[WatchLabel(TEXT("账户余额"),16,WFBenchColor::Secondary)];
    auto Current=Dynamic([this](){return CR298(I(Runtime->Game->Session.Data(),"credits"));},21);
    Slip->AddSlot().AutoHeight().Padding(0,7,0,3)[Current];
    Box->AddSlot().FillHeight(1.f).VAlign(VAlign_Bottom)[Slip];
}
TSharedRef<SWidget> OfferColumns(const Map& Item,bool Selected,bool Header){
    const auto Rank=Header?0:I(M(Item,"security"),"tier");
    const FString UnitT=Header?TEXT("货量"):FString::Printf(TEXT("%d U"),I(Item,"units"));
    const FString Place=Header?TEXT("送往"):WFEconomy::PortName(S(Item,"destination"));
    const bool Follow=!Header&&S(Item,"id")==TEXT("meadow_return")&&
        I(WFRegion::Customer(M(Runtime->Game->Session.Data(),"economy")),"playerUnits")>0;
    const FString CargoName=Header?TEXT("本港委托"):(Rank==3?FString(TEXT("Ⅲ  ")):Rank==2?FString(TEXT("Ⅱ  ")):FString())
        +S(Item,"name")+(Follow?TEXT("  ·  后续"):TEXT(""));
    FString Income=Header?TEXT("上限 CR"):FString::FromInt(I(M(Item,"invoice"),"net"));
    bool Amount=!Header;
    if(!Header&&S(Item,"id")==TEXT("meadow_return")&&!B(Item,"acceptable")){
        const auto Message=PortOfferAmount(M(Runtime->Game->Session.Data(),"economy"),Item,false);
        if(!Message.IsEmpty()&&!FChar::IsDigit(Message[0])){Income=Message;Amount=false;}
    }
    const auto Ink=Header?WFBenchColor::Secondary:Selected?WFBenchColor::Amber:WFBenchColor::Text;
    const auto Soft=Selected?Ink298(TEXT("ffdf9d")):WFBenchColor::Secondary;
    auto Row=SNew(SHorizontalBox);
    Row->AddSlot().FillWidth(.445f).VAlign(VAlign_Center)[WatchLabel(CargoName,Header?16:19,Ink)];
    Row->AddSlot().FillWidth(.255f).VAlign(VAlign_Center)[WatchLabel(Place,Header?16:17,Soft)];
    Row->AddSlot().FillWidth(.122f).VAlign(VAlign_Center).HAlign(HAlign_Right)[WatchLabel(UnitT,Header?16:24,Soft,!Header)];
    Row->AddSlot().FillWidth(.178f).VAlign(VAlign_Center).HAlign(HAlign_Right)[WatchLabel(Income,Amount?25:16,Ink,Amount)];
    return SNew(SBox).Padding(FMargin(14,Header?5:8))[Row];
}
void AccountTotal(TSharedRef<SVerticalBox> Detail,const FString& Caption,int32 Value,bool Paid){
    const auto Ink=Paid?WFBenchColor::Good:WFBenchColor::Amber;
    Ruling(Detail,9.f);
    auto Total=SNew(SHorizontalBox);
    Total->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(Caption,19,Ink)];
    Total->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(Paid?FString::Printf(TEXT("%+d CR"),Value):CR298(Value),32,Ink,true)];
    Detail->AddSlot().AutoHeight()[Total];
}
