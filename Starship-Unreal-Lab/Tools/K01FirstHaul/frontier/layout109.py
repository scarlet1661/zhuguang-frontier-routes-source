"""Payment, balance, room and the next step stay readable on every window and with large letters.

The dock pages get a sheet that follows the shape of the window (16:9 to 2:1) and the letter size. The right column keeps
its width, the middle takes the rest. What is secondary folds away first, then the picture of the ship gives way.
Each place below is (old text, new text). An old text that is not there exactly once stops the installation."""

WORKBENCH=(
    ('''    TSharedRef<WFWorkbenchMotion::FPlayer> Motion=MakeShared<WFWorkbenchMotion::FPlayer>();
''',
     '''    TSharedRef<WFWorkbenchMotion::FPlayer> Motion=MakeShared<WFWorkbenchMotion::FPlayer>();
    // The dock pages are laid out on a sheet that follows the window and the letter size: 1080 units high, 864 with
    // large text, and as wide as the window between 16 : 9 and 2 : 1. Work, flight, title, map and journal keep 1920 x 1080.
    FVector2f SheetRoom=FVector2f(1920.f,1080.f);
    bool LargeText=false;
    FVector2f SheetSize()const{
        const float High=LargeText?864.f:1080.f;
        return FVector2f(FMath::RoundToFloat(High*FMath::Clamp(SheetRoom.X/FMath::Max(SheetRoom.Y,1.f),16.f/9.f,2.f)),High);
    }
    // The right column keeps its width on every sheet. The middle one takes what is left, Mid is its room for content.
    struct FSheetPlan{
        FVector2f Sheet=FVector2f(1920.f,1080.f);
        FMargin Edge=FMargin(52.f,116.f,45.f,32.f);
        float Nav=252.007f,Side=633.416f,Mid=863.577f;
        bool Tight=false,Broad=false;
        float Row=8.f;      // padding above and below an entry of the menu
        FVector3f Pool=FVector3f(796.8f,390.96f,1.f);      // the shade under the ship: centre and scale
    } SheetPlan;
    // More rows than fit stay in reach, and a press on one of the lower rows does not jump back to the top.
    TSharedPtr<SScrollBox> MidScroll;
    FString MidPage;
    TSharedRef<SWidget> KeepScroll(TSharedRef<SWidget> Content,const FString& Place){
        const float At=MidScroll.IsValid()&&MidPage==Place?MidScroll->GetScrollOffset():0.f;
        MidPage=Place;
        SAssignNew(MidScroll,SScrollBox)+SScrollBox::Slot()[Content];
        MidScroll->SetScrollOffset(At);
        return MidScroll.ToSharedRef();
    }
    void PlanSheet(){
        SheetPlan=FSheetPlan();
        if(Bench!=EBench::Dock||ExtraServices)return;
        SheetPlan.Sheet=SheetSize();
        SheetPlan.Tight=SheetPlan.Sheet.Y<1000.f;
        SheetPlan.Broad=!SheetPlan.Tight&&SheetPlan.Sheet.X>2050.f;
        if(SheetPlan.Tight){SheetPlan.Edge=FMargin(28.f,104.f,28.f,20.f);SheetPlan.Nav=232.f;SheetPlan.Side=504.f;}
        else SheetPlan.Side=DockSection==TEXT("market")?573.178f:DockSection==TEXT("orders")?602.384f:633.416f;
        SheetPlan.Mid=SheetPlan.Sheet.X-SheetPlan.Edge.Left-SheetPlan.Edge.Right-SheetPlan.Nav-10.f-SheetPlan.Side-(SheetPlan.Tight?18.f+26.f:24.f+40.f);
    }
    // The port photo and its shade belong behind the middle column. In a wide window that column starts further right and has
    // more room, in a tall one the sheet starts lower. The usual sheet on a 16 : 9 window: nothing moved.
    struct FWall{FVector2f Size=FVector2f(1920.f,1080.f);float Left=0.f,Wide=1.f,Top=0.f,Down=1.f;};
    FWall SheetWall()const{
        FWall Wall;
        const float Shape=SheetRoom.X/FMath::Max(SheetRoom.Y,1.f),Unit=1080.f/SheetPlan.Sheet.Y;
        const bool Wider=Shape*9.f/16.f>1.005f,Taller=Shape*9.f/16.f<.995f;
        // With large text the tabs of the ports reach lower, in a wide window the photo is larger. It makes room for them; the shade still ends at 748.
        const float Room=(SheetPlan.Tight?62.f:0.f)+(Wider?16.f:0.f);
        Wall.Top=Room;Wall.Down=1.f-Room/748.f;
        if(Taller){Wall.Size.Y=1920.f/Shape;Wall.Top+=.5f*(Wall.Size.Y-1080.f);}
        if(!Wider)return Wall;
        Wall.Size.X=1080.f*Shape;
        Wall.Wide=SheetPlan.Mid*Unit/894.609f;
        Wall.Left=.5f*(Wall.Size.X-SheetPlan.Sheet.X*Unit)+(SheetPlan.Edge.Left+SheetPlan.Nav+10.f)*Unit-314.007f*Wall.Wide;
        return Wall;
    }
    float NoticeShift()const{return Bench==EBench::Dock&&SheetPlan.Tight?264.f:0.f;}
    void SetLargeText(bool Large){
        LargeText=Large;
        GConfig->SetBool(TEXT("WayfarerInterface"),TEXT("LargeText"),Large,GGameUserSettingsIni);
        GConfig->Flush(false,GGameUserSettingsIni);
    }
'''),
    # DeskButtonFace
    ('''        if(Row&&Bench==EBench::Dock&&In(Id,{"market","joint","orders","ledger","charter","rig","upgrades","crew","supply","yard","factory","prospect","field","relay_project"}))
''',
     '''        const bool Menu=Row&&Bench==EBench::Dock&&In(Id,{"market","joint","orders","ledger","charter","rig","upgrades","crew","supply","yard","factory","prospect","field","relay_project"});
        if(Menu)
'''),
    ('''        return SNew(SBox).Padding(Pad)[Pair];
''',
     '''        auto Key=SNew(SBox).Padding(Pad)[Pair];
        if(Menu&&SheetPlan.Tight)Key->SetPadding(TAttribute<FMargin>::CreateLambda([this](){return FMargin(12.f,SheetPlan.Row);}));
        return Key;
'''),
    # DataRow
    ('''    TSharedRef<SWidget> DataRow(const FString& Name,const FString& Value,FLinearColor Tint=WFBenchColor::Text,bool Numeric=false){
        const FString Face=FPaths::ProjectContentDir()/TEXT("Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf");
        const FSlateFontInfo FaceInfo=Numeric&&FCString::IsPureAnsi(*Value)&&!Value.IsNumeric()&&FPaths::FileExists(Face)?FSlateFontInfo(Face,26):Style(Numeric?24:22);
''',
     '''    // Trade, orders, charter and field: the pages where one decides about money and room. They follow the sheet themselves.
    bool Ledgered()const{
        return Bench==EBench::Dock&&!ExtraServices&&(In(DockSection,{"market","orders","charter","field"})||
            (DockSection==TEXT("joint")&&!In(Runtime->Game->Session.Dock(),{"haven","mine_surface"})));
    }
    static FString Grouped(FString Words){
        int Start=0;while(Start<Words.Len()&&!FChar::IsDigit(Words[Start]))++Start;
        int End=Start;while(End<Words.Len()&&FChar::IsDigit(Words[End]))++End;
        for(int i=End-3;i>Start;i-=3)Words.InsertAt(i,TCHAR(','));
        return Words;
    }
    FSlateFontInfo FigureFace(int Size,int Plain=0)const{
        const FString Face=FPaths::ProjectContentDir()/TEXT("Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf");
        return FPaths::FileExists(Face)?FSlateFontInfo(Face,Size):Style(Plain?Plain:Size);
    }
    // "1,155 CR", "24 U", "还差 354 CR": words, number and unit. Everything else is not a figure and stays as it is written.
    static bool ReadFigure(const FString& Value,FString& Words,FString& Number,FString& Unit){
        FString Front;
        if(!Value.Split(TEXT(" "),&Front,&Unit,ESearchCase::CaseSensitive,ESearchDir::FromEnd)||!In(Unit,{"CR","U"}))return false;
        int Start=0;while(Start<Front.Len()&&!(Front[Start]<128&&Front[Start]!=TCHAR(' ')))++Start;
        Words=Front.Left(Start).TrimEnd();Number=Front.Mid(Start);
        return !Number.IsEmpty()&&FCString::IsPureAnsi(*Number);
    }
    // The digits of all amounts end on one line. The unit follows in a narrow column of its own, on the same baseline.
    // A line of words may wrap, but never between a number and its unit.
    static FString Whole(const FString& Words){
        FString Out=Words;
        for(const TCHAR* Unit:{TEXT(" U"),TEXT(" CR"),TEXT(" 班")})for(int At=Out.Find(Unit);At>0;At=Out.Find(Unit,ESearchCase::CaseSensitive,ESearchDir::FromStart,At+1))
            if(FChar::IsDigit(Out[At-1]))Out[At]=TCHAR(0x00A0);
        return Out;
    }
    TSharedRef<SWidget> Figure(const FString& Number,const FString& Unit,int Size,FLinearColor Tint)const{
        auto Mark=SNew(SBox)[SNew(STextBlock).Text(T(Unit)).Font(FigureFace(FMath::Min(Size,26))).ColorAndOpacity(Tint)];
        if(In(Unit,{"CR","U"}))Mark->SetWidthOverride(39.f);
        return SNew(SHorizontalBox)
            +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom)[SNew(STextBlock).Text(T(Number)).Font(FigureFace(Size)).ColorAndOpacity(Tint)]
            +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(8.f,0,0,FMath::Max(0,Size-26)*.267f)[Mark];
    }
    TSharedRef<SWidget> DataRow(const FString& Name,const FString& Words,FLinearColor Tint=WFBenchColor::Text,bool Numeric=false){
        FString Value=Words;
        if(Ledgered()){
            FString Lead,Number,Unit;
            if(Value.EndsWith(TEXT(" CR")))Value=Grouped(Value);
            Numeric|=FCString::IsPureAnsi(*Value);
            if(ReadFigure(Value,Lead,Number,Unit)){
                auto Line=SNew(SHorizontalBox)+SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[SNew(STextBlock).Text(T(Name)).Font(Style(18)).ColorAndOpacity(WFBenchColor::Secondary)];
                if(!Lead.IsEmpty())Line->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,10,0)[SNew(STextBlock).Text(T(Lead)).Font(Style(20)).ColorAndOpacity(Tint)];
                Line->AddSlot().AutoWidth().VAlign(VAlign_Center)[Figure(Number,Unit,26,Tint)];
                return Line;
            }
        }
        const FSlateFontInfo FaceInfo=Numeric&&FCString::IsPureAnsi(*Value)&&!Value.IsNumeric()?FigureFace(26,24):Style(Numeric?24:22);
'''),
    # Row298
    ('''        Body->AddSlot().AutoHeight().Padding(0,7)[DataRow(Name,Value,Tint,Numeric)];
''',
     '''        Body->AddSlot().AutoHeight().Padding(0,SheetPlan.Tight&&Ledgered()?4.f:7.f)[DataRow(Name,Value,Tint,Numeric)];
'''),
    # WorkbenchColumn
    ('''        if(Section==Type::Nav)return SNew(SBox).Padding(12,22,20,20)[Content];
        if(Section==Type::Dispatch)return SNew(SBox).Padding(30,19,15,20)[Content];
        return SNew(SBox).Padding(FMargin(23,22,17,19))[Content];
''',
     '''        if(Section==Type::Nav)return SNew(SBox).Padding(SheetPlan.Tight?FMargin(6,14,14,12):FMargin(12,22,20,20))[Content];
        if(Section==Type::Dispatch)return SNew(SBox).Padding(SheetPlan.Tight?FMargin(18,14,8,12):FMargin(30,19,15,20))[Content];
        return SNew(SBox).Padding(SheetPlan.Tight?FMargin(16,14,10,12):FMargin(23,22,17,19))[Content];
'''),
    # PortStory
    ('''    auto Copy=Label(Caption,20);Copy->SetAutoWrapText(true);
''',
     '''    auto Copy=Label(Ledgered()?Whole(Caption):Caption,20);Copy->SetAutoWrapText(true);
'''),
    # LeadAmount
    ('''    FLinearColor c=WFBenchColor::Text,int size=54){
''',
     '''    FLinearColor c=WFBenchColor::Text,int size=54){
    if(Ledgered()){
        // The caption on the left, the amount where all other amounts of the column end.
        parent->AddSlot().AutoHeight().Padding(0,3,0,3)[SNew(SHorizontalBox)
            +SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(what,18,WFBenchColor::Secondary)]
            +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Figure(numeral,unit,size,c)]];
        return;
    }
'''),
    # Depot271
    ('''        auto badge=Hold245(Freight245(good),166);
''',
     '''        auto badge=Hold245(Freight245(good),SheetPlan.Tight?92:166);
'''),
    # PriceRow
    ('''                buyer=WFEconomy::PortName(target)+TEXT(" ≈");
''',
     '''                buyer=ShortPort(target)+TEXT(" ≈");
'''),
    # OtherDocks
    ('''    Ruling(body,6.f);
    Row298(body,TEXT("外港首价"),!Has(b,"wire")?FString(TEXT("待报盘")):age?
        FString::Printf(TEXT("%d 班前报价，余量估算"),age):FString(TEXT("刚更新")),WFBenchColor::Secondary);
    auto ports=SNew(SHorizontalBox);
    body->AddSlot().AutoHeight().Padding(0,10,0,5)[ports];
''',
     '''    const FString fresh=!Has(b,"wire")?FString(TEXT("待报盘")):age?
        FString::Printf(TEXT("%d 班前报价，余量估算"),age):FString(TEXT("刚更新"));
    // Three forms of the same news: cards under the ship, cards beside it in a wide window, words behind a key with large text.
    const bool beside=SheetPlan.Broad,plain=SheetPlan.Tight;
    if(plain){
        HomeNote(body,E,Good,buying);
        FoldKey(body,TEXT("docks"),TEXT("外港首价      ")+fresh);
        if(Folio!=TEXT("docks"))return;
    }else{
        if(!beside)Ruling(body,6.f);
        Row298(body,TEXT("外港首价"),fresh,WFBenchColor::Secondary);
    }
    auto ports=SNew(SHorizontalBox);
    auto tower=SNew(SVerticalBox);
    if(plain)body->AddSlot().AutoHeight().Padding(8,6,0,5)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly).HAlign(HAlign_Left)[ports]];
    else body->AddSlot().AutoHeight().Padding(0,10,0,5)[beside?StaticCastSharedRef<SWidget>(tower):StaticCastSharedRef<SWidget>(ports)];
'''),
    # Row298
    ('''        place->AddSlot()[Photo245(id,101)];
        place->AddSlot()[Tint245(EPrismInk::Beam)];
''',
     '''        const float high=beside?148.f:101.f;
        place->AddSlot()[Photo245(id,high)];
        place->AddSlot()[Tint245(EPrismInk::Beam)];
        // The sunrise over Stone Ridge stands right behind the price of a narrow card.
        if(!beside)place->AddSlot()[SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush(TEXT("NoBrush"))).Padding(0)
            .ColorAndOpacity(FLinearColor(1.f,1.f,1.f,.6f))[Tint245(EPrismInk::Beam)]];
'''),
    ('''        if(!store.IsEmpty())state->AddSlot().AutoWidth().Padding(0,0,18,0)[WatchLabel(store,16,B(word,"thin")?WFBenchColor::Amber:WFBenchColor::Text)];
''',
     '''        if(!store.IsEmpty())state->AddSlot().AutoWidth().Padding(0,0,plain?11.f:18.f,0)[WatchLabel(store,16,B(word,"thin")?WFBenchColor::Amber:WFBenchColor::Text)];
'''),
    ('''        place->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(16,0,0,12)[signs];
        ports->AddSlot().FillWidth(1).Padding(0,0,7,0)[SNew(SBox).HeightOverride(101).Clipping(EWidgetClipping::ClipToBounds)[place]];
''',
     '''        if(plain){
            ports->AddSlot().AutoWidth().Padding(0,0,30,0)[signs];
            return;
        }
        place->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(16,0,0,12)[signs];
        auto card=SNew(SBox).HeightOverride(high).Clipping(EWidgetClipping::ClipToBounds)[place];
        if(beside)tower->AddSlot().AutoHeight().Padding(0,0,0,9)[card];
        else ports->AddSlot().FillWidth(1).Padding(0,0,7,0)[card];
'''),
    ('''    // The present port, for the crates that could be unloaded here now.
    const int selling=!buying&&WFEconomy::CanTrade(E,here,Good,false)?FMath::Min(aboard,Quantity):0;
    const auto word=WFEconomy::DistrictWord(E,here,here,Good,selling);
    const auto note=word?S(word,"line"):FString();
    if(!note.IsEmpty())body->AddSlot().AutoHeight().Padding(0,5)[WatchLabel(note,17,WFBenchColor::Amber)];
}
void TradeAmount298(TSharedRef<SVerticalBox> body,const TCHAR* label,int total,int count){
    LeadAmount(body,label,GroupCR(total),TEXT("CR"),WFBenchColor::Text,38);
    if(count>1)
''',
     '''    if(!plain)HomeNote(body,E,Good,buying);
}
// The present port, for the crates that could be unloaded here now.
FString HomeWord(const Map& E,const FString& Good,int buying)const{
    const auto here=Runtime->Game->Session.Dock();
    const int aboard=I(M(M(E,"hold"),TCHAR_TO_UTF8(*Good)),"units");
    const int selling=!buying&&WFEconomy::CanTrade(E,here,Good,false)?FMath::Min(aboard,Quantity):0;
    const auto word=WFEconomy::DistrictWord(E,here,here,Good,selling);
    return word?S(word,"line"):FString();
}
void HomeNote(TSharedRef<SVerticalBox> body,const Map& E,const FString& Good,int buying){
    const auto note=HomeWord(E,Good,buying);
    if(!note.IsEmpty())body->AddSlot().AutoHeight().Padding(0,5)[WatchLabel(note,17,WFBenchColor::Amber)];
}
void TradeAmount298(TSharedRef<SVerticalBox> body,const TCHAR* label,int total,int count,bool two=false){
    // With large text, or with two offers on the page, the price per unit stands with the caption and costs no line.
    const bool shared=(SheetPlan.Tight||two)&&count>1;
    LeadAmount(body,shared?label+FString::Printf(TEXT("  ·  每 U %.2f"),double(total)/count):FString(label),GroupCR(total),TEXT("CR"),WFBenchColor::Text,38);
    if(count>1&&!shared)
'''),
    # Company298
    ('''        area->AddSlot().AutoHeight().Padding(0,3)[BenchButton(key,why?label+TEXT("  ·  ")+MandateWhy298(why):label,
''',
     '''        const bool open=!why&&!g.Session.ReadOnly&&!g.EngineerSaveFailed,next=strong&&area==BenchActions;
        const FString shown=Grouped(label);
        area->AddSlot().AutoHeight().Padding(0,next?4:3)[SNew(SBox).MinDesiredHeight(next?72:0)[SNew(SOverlay)
            +SOverlay::Slot()[BenchButton(key,why?shown+TEXT("  ·  ")+MandateWhy298(why):shown,
'''),
    ('''            },!why&&!g.Session.ReadOnly&&!g.EngineerSaveFailed,false,strong)];
''',
     '''            },open,false,strong)]
            +SOverlay::Slot()[SNew(SBox).Visibility(next&&open?EVisibility::HitTestInvisible:EVisibility::Collapsed)[Tint245(EPrismInk::Primary)]]]];
'''),
    ('''        row->AddSlot().FillWidth(.62f).VAlign(VAlign_Center)[WatchLabel(title,18,WFBenchColor::Secondary)];
        row->AddSlot().FillWidth(.38f).VAlign(VAlign_Center)[WatchLabel(v,19,WFBenchColor::Text)];
''',
     '''        // The values end on one line in front of the two keys.
        row->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(title,18,WFBenchColor::Secondary)];
        row->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,17,0)[SNew(STextBlock).Text(T(v))
            .Font(FCString::IsPureAnsi(*v)?FigureFace(26):Style(20)).ColorAndOpacity(WFBenchColor::Text)];
'''),
    ('''        adjust(name,title,FString::FromInt(v),[ptr=&v,increment,lo,hi](int k){*ptr=FMath::Clamp(*ptr+k*increment,lo,hi);});
''',
     '''        adjust(name,title,GroupCR(v),[ptr=&v,increment,lo,hi](int k){*ptr=FMath::Clamp(*ptr+k*increment,lo,hi);});
'''),
    ('''        adjust(TEXT("co:lane"),TEXT("航线"),FString(),
''',
     '''        adjust(TEXT("co:lane"),TEXT("航线"),SheetPlan.Tight&&Folio==TEXT("rates")?FString(FreightLine298(p.Lane)):FString(),
'''),
    ('''        LeadAmount(Mid,TEXT("每趟预估净利"),GroupCR(q.Gross-q.Cost-q.Fees,true),TEXT("CR"),
            q.Gross-q.Cost-q.Fees>=p.Margin?WFBenchColor::Good:WFBenchColor::Amber,40);
        if(!b.Active)act(Mid,Ch::Commission,TEXT("委托船长"),CharterCash,true);
''',
     '''        // The next step stands where it stands on every dock page: at the lower right, below the amounts.
        if(!b.Active)act(BenchActions.ToSharedRef(),Ch::Commission,TEXT("委托船长"),CharterCash,true);
'''),
    ('''                act(Mid,Ch::Reassign,done&&!edit?TEXT("续签"):TEXT("改签"),0,true);
''',
     '''                act(BenchActions.ToSharedRef(),Ch::Reassign,done&&!edit?TEXT("续签"):TEXT("改签"),0,true);
'''),
    ('''const bool tally=CharterPage==2;
''',
     '''const bool tally=CharterPage==2;
    const auto forecast=[&](){
        const int net=q.Gross-q.Cost-q.Fees;
        if(CharterPage==0)LeadAmount(Right,TEXT("每趟预估净利"),GroupCR(net,true),TEXT("CR"),net>=p.Margin?WFBenchColor::Good:WFBenchColor::Amber,40);
    };
'''),
    ('''        LeadAmount(Right,canReturn&&done?TEXT("周转金 · 待转回"):TEXT("周转金"),GroupCR(b.Float),TEXT("CR"),WFBenchColor::Text,43);
''',
     '''        LeadAmount(Right,canReturn&&done?TEXT("周转金 · 待转回"):TEXT("周转金"),GroupCR(b.Float),TEXT("CR"),WFBenchColor::Text,43);
        forecast();
'''),
    ('''            LeadAmount(Right,TEXT("首趟所需"),GroupCR(view362.Required),TEXT("CR"));
''',
     '''            LeadAmount(Right,TEXT("首趟所需"),GroupCR(view362.Required),TEXT("CR"));
            forecast();
'''),
    # FieldDesk298
    ('''    if(FieldTab==1&&!n)mid->AddSlot().AutoHeight()[Stage246(TEXT("lab"),349)];
''',
     '''    if(FieldTab==1&&!n)mid->AddSlot().AutoHeight()[Stage246(TEXT("lab"),SheetPlan.Tight?270.f:349.f)];
'''),
    ('''        right->AddSlot().AutoHeight().Padding(0,4,0,12)[SNew(SBox).HeightOverride(222)
''',
     '''        right->AddSlot().AutoHeight().Padding(0,4,0,12)[SNew(SBox).HeightOverride(SheetPlan.Tight?176.f:222.f)
'''),
    ('''                mid->AddSlot().AutoHeight().Padding(0,7,0,15)[SNew(SBox).HeightOverride(441)
''',
     '''                mid->AddSlot().AutoHeight().Padding(0,7,0,15)[SNew(SBox).HeightOverride(SheetPlan.Tight?360.f:441.f)
'''),
    # Kicker
    ('''            LeadAmount(column,Name391,GroupCR(Quote391.Cash,true),TEXT("CR"),WFBenchColor::Good,39);
''',
     '''            LeadAmount(column,Name391,GroupCR(Quote391.Cash,true),TEXT("CR"),WFBenchColor::Good,SheetPlan.Tight?29:39);
'''),
    # TradeFloor250
    ('''                Row298(Details,TEXT("余舱"),FString::Printf(TEXT("%d U"),UI.Free-Trade.Quantity));
''',
     '''                Row298(Details,TEXT("余舱"),FString::Printf(TEXT("%d U"),UI.Free-Trade.Quantity));
                const auto Outlet=WFEconomy::Destination(D);
                if(SheetPlan.Tight&&estimate&&!Outlet.IsEmpty()&&Outlet!=G.Session.Dock()){
                    FoldKey(Details,TEXT("unit"),TEXT("均价"));
                    const double Paid=Trade.Total.GetValue(),Back=Paid+Trade.Profit.GetValue();
                    if(Folio==TEXT("unit"))Row298(Details,TEXT("买入 / 估售"),
                        FString::Printf(TEXT("%.2f / %.2f CR/U"),Paid/Trade.Quantity,Back/Trade.Quantity),WFBenchColor::Text,true);
                }
'''),
    ('''                        TradeAmount298(Details,TEXT("应收"),I(bid,"total"),qty);
''',
     '''                        TradeAmount298(Details,TEXT("应收"),I(bid,"total"),qty,CanBuy&&!saleOnly);
'''),
    ('''                    if(qty<=stock)TradeAmount298(Details,TEXT("应付"),cost,qty);
                    if(qty>stock)Line(Details,TEXT("本港现货不足"),17);
                    else if(qty>free)Row298(Details,TEXT("舱位不足"),FString::Printf(TEXT("还差 %d U"),qty-free),WFBenchColor::Amber);
                    else if(missing>0)Row298(Details,TEXT("余额不足"),TEXT("还差 ")+CR298(missing),WFBenchColor::Amber);
''',
     '''                    if(qty<=stock)TradeAmount298(Details,TEXT("应付"),cost,qty,CanSell&&Held>0);
                    if(qty>stock)Row298(Details,TEXT("现货不足"),FString::Printf(TEXT("还差 %d U"),qty-stock),WFBenchColor::Amber);
                    else if(qty>free)Row298(Details,TEXT("舱位不足"),FString::Printf(TEXT("还差 %d U"),qty-free),WFBenchColor::Amber);
                    else if(missing>0)Row298(Details,TEXT("余额不足"),TEXT("还差 ")+CR298(missing),WFBenchColor::Amber);
                    else Row298(Details,TEXT("余款"),CR298(-missing),WFBenchColor::Text,true);
'''),
    # FreightDeck249
    ('''TSharedRef<SWidget> FreightDeck249(const FString& good,int requested,bool selling,bool interactive){
''',
     '''// The picture of the ship in the place the trading floor has for it: 44 units of keys above, 88 with the bays below.
static FVector2f DeckGlass(const FVector2f& room){
    const float high=FMath::Clamp(FMath::Min(room.Y-132.f,room.X*416.f/848.f),120.f,416.f);
    return FVector2f(high*848.f/416.f,high);
}
// Without a place of its own (F3) the deck keeps its table of 848 x 568. On the trading floor only the ship gives way,
// the words keep their size.
TSharedRef<SWidget> FreightDeck249(const FString& good,int requested,bool selling,bool interactive,FVector2f room=FVector2f(0.f,0.f)){
'''),
    # FTray249
    ('''    constexpr float width=848.f,height=568.f;
''',
     '''    const bool fitted=room.X>0.f;
    const float width=848.f,height=fitted?room.Y:568.f;
    const FVector2f glass=fitted?DeckGlass(room):FVector2f(width,416.f);
'''),
    ('''    trays.Sort([](const FTray249& a,const FTray249& b){return a.slot<b.slot;});
''',
     '''    trays.Sort([](const FTray249& a,const FTray249& b){return a.slot<b.slot;});
    const float rail=fitted?FMath::Clamp(FMath::Max(glass.X,235.f*trays.Num()),glass.X,room.X):width;
    const float cell=rail/FMath::Max(1,trays.Num())-30.f;      // the room for words on one bay
'''),
    ('''        field->AddSlot().VAlign(VAlign_Top).Padding(0,44,0,0)
            [SNew(SBox).WidthOverride(width).HeightOverride(416.f).Clipping(EWidgetClipping::ClipToBounds)
''',
     '''        field->AddSlot().VAlign(VAlign_Top).HAlign(HAlign_Center).Padding(0,fitted?44.f+FMath::Max(0.f,height-132.f-glass.Y)*.5f:44.f,0,0)
            [SNew(SBox).WidthOverride(glass.X).HeightOverride(glass.Y).Clipping(EWidgetClipping::ClipToBounds)
'''),
    ('''        const FString caption=FString(tray.upper?TEXT("上层 "):TEXT("货位 "))+number;
''',
     '''        const FString caption=fitted&&cell<165.f?(tray.upper?TEXT("上 "):TEXT(""))+number:FString(tray.upper?TEXT("上层 "):TEXT("货位 "))+number;
'''),
    ('''        head->AddSlot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(7,0,0,0)
''',
     '''        // Five narrow bays with large text: what changes is worth more than the count, the scale below shows both.
        if(!fitted||cell>=125.f||marker333.IsEmpty())head->AddSlot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(7,0,0,0)
'''),
    ('''            .StretchDirection(EStretchDirection::DownOnly)[SNew(SBox).MinDesiredWidth(trays.Num()>4?139.f:173.f)[head]]];
''',
     '''            .StretchDirection(EStretchDirection::DownOnly)[SNew(SBox).MinDesiredWidth(fitted?cell-1.f:trays.Num()>4?139.f:173.f)[head]]];
'''),
    ('''        TSharedRef<SWidget> cover=Glass245(spec,changing?EPrismInk::Accent:EPrismInk::Parcel,FMargin(11,11,11,12));
''',
     '''        auto ground=SNew(SOverlay);
        // The bays stand before the lit haze. Amber words need a darker ground than grey ones.
        for(int32 layer=0;layer<(changing?4:2);++layer)ground->AddSlot()[Tint245(EPrismInk::Parcel)];
        ground->AddSlot()[Glass245(spec,changing?EPrismInk::Accent:EPrismInk::Parcel,FMargin(11,11,11,12))];
        TSharedRef<SWidget> cover=ground;
'''),
    ('''    field->AddSlot().VAlign(VAlign_Bottom).Padding(2,0,0,9)[bar];
''',
     '''    field->AddSlot().VAlign(VAlign_Bottom).Padding(2,0,0,9)[bar];
    if(fitted)return SNew(SBox).WidthOverride(rail).HeightOverride(height).Clipping(EWidgetClipping::ClipToBounds)[field];
'''),
    # Port247
    ('''    const auto top=WFEconomy::PortName(dest);
    const auto caption=count>1?FString::Printf(TEXT("%d 单"),count):S(choice,"name");
''',
     '''    // In a narrow tab: the short name of the port and the number of orders. The order itself is named on the page.
    const auto top=width<150.f?ShortPort(dest):WFEconomy::PortName(dest);
    const auto caption=count>1||width<150.f?FString::Printf(TEXT("%d 单"),count):S(choice,"name");
'''),
    # Dispatch247
    ('''TSharedRef<SWidget> Dispatch247(const Map& offer,bool only,bool comparison,const TArray<Map>& all){
''',
     '''TSharedRef<SWidget> Dispatch247(const Map& offer,bool only,bool comparison,const TArray<Map>& all,float band=343.f){
'''),
    ('''    const float height=only?509.f:343.f;
''',
     '''    const float height=only?509.f:band;
'''),
    # Ports247
    ('''        auto icon=Port247(choice,group.Num(),open,fit,796.f/FMath::Max(cols,1));
''',
     '''        auto icon=Port247(choice,group.Num(),open,fit,SheetPlan.Mid/FMath::Max(cols,1)-6.f);
'''),
    ('''    mid->AddSlot().AutoHeight().Padding(0,0,0,8)[Dispatch247(quote,single,paired&&In(id,{"relief","greenhouse"}),offers)];
''',
     '''    // With large text the list of orders comes first. The picture takes the height that is left.
    const float room=SheetPlan.Sheet.Y-SheetPlan.Edge.Top-SheetPlan.Edge.Bottom-188.f-(ports.Num()>5?83.f:0.f)-((selected.Num()+1)/2)*119.5f;
    mid->AddSlot().AutoHeight().Padding(0,0,0,8)[Dispatch247(quote,single,paired&&In(id,{"relief","greenhouse"}),offers,
        SheetPlan.Tight?FMath::Clamp(room,192.f,343.f):343.f)];
'''),
    # Corridor248
    ('''    const float H=dense?147.f:249.f;
''',
     '''    const float H=dense?147.f:SheetPlan.Tight?205.f:249.f;
'''),
    ('''    ports->AddSlot().FillWidth(1).HAlign(HAlign_Center)[WatchLabel(WFEconomy::PortName(a),22,WFBenchColor::Text)];
    ports->AddSlot().FillWidth(2).HAlign(HAlign_Center)[WatchLabel(WFEconomy::GoodName(kind),18,WFBenchColor::Amber)];
    ports->AddSlot().FillWidth(1).HAlign(HAlign_Center)[WatchLabel(WFEconomy::PortName(b),22,WFBenchColor::Text)];
    face->AddSlot().VAlign(VAlign_Bottom).Padding(0,0,0,H*.044f)[ports];
    pane->AddSlot().AutoHeight().Padding(0,8,0,7)[SNew(SBox).HeightOverride(H)[face]];
''',
     '''    ports->AddSlot().FillWidth(1).HAlign(HAlign_Center)[WatchLabel(WFEconomy::PortName(a),dense?18:22,WFBenchColor::Text)];
    ports->AddSlot().FillWidth(2).HAlign(HAlign_Center)[WatchLabel(WFEconomy::GoodName(kind),18,WFBenchColor::Amber)];
    ports->AddSlot().FillWidth(1).HAlign(HAlign_Center)[WatchLabel(WFEconomy::PortName(b),dense?18:22,WFBenchColor::Text)];
    face->AddSlot().VAlign(VAlign_Bottom).Padding(0,0,0,H*.044f)[ports];
    if(!dense||!SheetPlan.Tight)pane->AddSlot().AutoHeight().Padding(0,8,0,7)[SNew(SBox).HeightOverride(H)[face]];
'''),
    # Offer248
    ('''    pair->AddSlot().AutoWidth().Padding(0,0,11,0).VAlign(VAlign_Center)[Icon245(Mounted251(freight),85,111,fit||selected?1.f:.65f)];
''',
     '''    pair->AddSlot().AutoWidth().Padding(0,0,11,0).VAlign(VAlign_Center)[Icon245(Mounted251(freight),SheetPlan.Tight?72:85,SheetPlan.Tight?94:111,fit||selected?1.f:.65f)];
'''),
    # Approach251
    ('''    auto scene=SNew(SBox).HeightOverride(640)
        .RenderTransform(FSlateRenderTransform(FVector2f(-554,0)))
        [SNew(SImage).Image(PortPhoto(port))];
    landscape->AddSlot().VAlign(VAlign_Top).Padding(0,tall?183.f:84.f,0,0)[scene];
    landscape->AddSlot()[Tint245(EPrismInk::Departure,0,tall)];
''',
     '''    // The subject of every photo stands at 745.8, the centre of the middle column. A wider column shows it up to a fifth larger.
    const FWall wall=SheetWall();
    const float size=FMath::Clamp(wall.Wide,1.f,1.2f);
    auto scene=SNew(SBox).WidthOverride(1920.f*size).HeightOverride(640.f*size)
        .RenderTransform(FSlateRenderTransform(FVector2f(wall.Left+745.8f*wall.Wide-1299.8f*size,0)))
        [SNew(SImage).Image(PortPhoto(port))];
    landscape->AddSlot().VAlign(VAlign_Top).HAlign(HAlign_Left).Padding(0,wall.Top+(tall?183.f:84.f),0,0)[scene];
    landscape->AddSlot()[SNew(SPrismInk).Scene(EPrismInk::Departure).Live(tall)
        .Terminal(FVector4f(wall.Left/wall.Size.X,wall.Wide*1920.f/wall.Size.X,wall.Top/wall.Size.Y,wall.Down*1080.f/wall.Size.Y))];
'''),
    # Parcel248
    ('''        const FString dest=WFEconomy::PortName(here)+TEXT("   →   ")+WFEconomy::PortName(there);
''',
     '''        const FString dest=WFEconomy::PortName(here)+TEXT("   →   ")+WFEconomy::PortName(there);
        if(SheetPlan.Tight){
            // Payment, balance and room come before the photo and the price per unit. Those wait behind a key further down.
            pane->AddSlot().AutoHeight().Padding(0,0,0,6)[WatchLabel(dest,19,WFBenchColor::Text)];
            Row298(pane,TEXT("预估差价"),GroupCR(difference,true)+TEXT(" CR"),
                difference<0?WFBenchColor::Loss:difference?WFBenchColor::Good:WFBenchColor::Secondary,true);
            Ruling(pane,9);
            return;
        }
'''),
    # PriceStrip250
    ('''TSharedRef<SWidget> PriceStrip250(const FString& good,const FString& holding,int first,int high,const FString& other,bool selected){
    auto box=SNew(SVerticalBox);
''',
     '''// 启明, 石脊, 青禾: a port in a tile has two characters. 工业港 stays whole.
static FString ShortPort(const FString& Place){
    const FString Name=WFEconomy::PortName(Place);
    return Name.Len()>3||Name==TEXT("启明港")?Name.Left(2):Name;
}
// Height of a row of goods with the gap around it, and the width of one tile for words.
float TileRoom()const{return SheetPlan.Mid/5.f-7.f-(SheetPlan.Tight?16.f:18.f);}
float TileRow()const{return SheetPlan.Tight?(TileRoom()<140.f?163.f:141.f):166.f;}
TSharedRef<SWidget> PriceStrip250(const FString& good,const FString& holding,int first,int high,const FString& other,bool selected){
    auto box=SNew(SVerticalBox);
    // Both prices on one line as long as they have room there, otherwise one under the other. Never smaller.
    const FString place=other.Replace(TEXT(" ≈"),TEXT(""));
    const float need=16.f*(FString::FromInt(first).Len()+(high>0?FString::FromInt(high).Len():0))+19.f*place.Len()+15.f;
    const bool stack=!place.IsEmpty()&&(TileRoom()<140.f||need>TileRoom());
'''),
    ('''    box->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0,1,0,5)
        [Sample256(key,selected?1.f:!quoted&&!held?.51f:.86f)];
    head->AddSlot().FillWidth(1)[WatchLabel(WFEconomy::GoodName(good),17,ink)];
    if(held)head->AddSlot().AutoWidth()[WatchLabel(holding,15,WFBenchColor::Good,true)];
    box->AddSlot().AutoHeight().Padding(0,0,0,5)[head];
    auto p=SNew(SHorizontalBox);
    p->AddSlot().AutoWidth()[WatchLabel(first?FString::FromInt(first):FString(TEXT("—")),20,ink,true)];
    if(!other.IsEmpty())p->AddSlot().AutoWidth().Padding(8,1,7,0).VAlign(VAlign_Center)[WatchLabel(other.Replace(TEXT(" ≈"),TEXT("")),14,WFBenchColor::Secondary)];
    if(high>0)p->AddSlot().AutoWidth()[WatchLabel(FString::FromInt(high),20,high>first&&first?WFBenchColor::Good:ink,true)];
    box->AddSlot().AutoHeight()[SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)[p]];
    return SNew(SOverlay)+SOverlay::Slot()[Tint245(EPrismInk::Selection,0,selected)]+SOverlay::Slot().Padding(9,7,9,14)[box];
''',
     '''    TSharedRef<SWidget> sample=Sample256(key,selected?1.f:!quoted&&!held?.51f:.86f);
    // In a narrow tile a smaller crate stands over its name. What is aboard is written beside it, the name needs its line.
    const bool slim=TileRoom()<140.f,above=held&&slim;
    if(SheetPlan.Tight)sample=SNew(SBox).WidthOverride(slim?75.f:91.f).HeightOverride(slim?46.f:56.f)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[sample]];
    box->AddSlot().AutoHeight().HAlign(slim?HAlign_Left:HAlign_Center).Padding(slim?-16.f:0.f,1,0,SheetPlan.Tight?2.f:5.f)[sample];
    head->AddSlot().FillWidth(1)[WatchLabel(WFEconomy::GoodName(good),17,ink)];
    if(held&&!above)head->AddSlot().AutoWidth()[WatchLabel(holding,15,WFBenchColor::Good,true)];
    box->AddSlot().AutoHeight().Padding(0,0,0,SheetPlan.Tight?2.f:5.f)[head];
    auto p=SNew(SHorizontalBox);
    p->AddSlot().AutoWidth()[WatchLabel(first?FString::FromInt(first):FString(TEXT("—")),20,ink,true)];
    auto away=stack?SNew(SHorizontalBox):p;
    if(!place.IsEmpty())away->AddSlot().AutoWidth().Padding(stack?0.f:8.f,1,7,0).VAlign(VAlign_Center)[WatchLabel(place,14,WFBenchColor::Secondary)];
    if(high>0)away->AddSlot().AutoWidth()[WatchLabel(FString::FromInt(high),20,high>first&&first?WFBenchColor::Good:ink,true)];
    auto fit=[](TSharedRef<SWidget> line){return SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly).HAlign(HAlign_Left)[line];};
    box->AddSlot().AutoHeight()[fit(p)];
    if(stack)box->AddSlot().AutoHeight()[fit(away)];
    auto tile=SNew(SOverlay)+SOverlay::Slot()[Tint245(EPrismInk::Selection,0,selected)]
        +SOverlay::Slot().Padding(SheetPlan.Tight?FMargin(8,6,8,9):FMargin(9,7,9,14))[box];
    if(above)tile->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0,5,8,0)[WatchLabel(holding,15,WFBenchColor::Good,true)];
    return tile;
'''),
    # Heading250
    ('''    pane->AddSlot().AutoHeight().Padding(0,0,0,trail.IsEmpty()?21.f:6.f)[Light247(caption,trail.IsEmpty()?48:35,WFBenchColor::Text,482)];
''',
     '''    const bool large=trail.IsEmpty()&&!SheetPlan.Tight;
    pane->AddSlot().AutoHeight().Padding(0,0,0,large?21.f:6.f)[Light247(caption,large?48:35,WFBenchColor::Text,482)];
'''),
    # TradeFloor250
    ('''    item->AddSlot().AutoHeight().Padding(0,0,0,8).VAlign(VAlign_Center)
        [SNew(SBox).HeightOverride(wire?457.f:564.f).VAlign(VAlign_Center)[FreightDeck249(id,test,sell,tap)]];
''',
     '''    const bool watch=wire&&In(id,{"food","parts"})&&Has(e,"dispatch")&&
        Runtime->Game->Session.Dock()==TEXT("meadow")&&S(M(e,"frontier"),"phase")==TEXT("recovered");
    const bool beside=wire&&SheetPlan.Broad;
    // Words, goods and ports have their full size first. The ship takes the height that is left.
    FVector2f room(FMath::Min(848.f,SheetPlan.Mid-(beside?324.f:0.f)),SheetPlan.Broad?548.f:wire?468.f:564.f);
    if(SheetPlan.Tight){
        float left=SheetPlan.Sheet.Y-SheetPlan.Edge.Top-SheetPlan.Edge.Bottom-26.f-42.f-TileRow()*FMath::Max(1,bins->GetChildren()->Num());
        if(wire)left-=57.f+(Folio==TEXT("docks")?96.f:0.f)+(HomeWord(e,id,sell?0:test).IsEmpty()?0.f:37.f);
        if(watch)left-=35.f;
        room.Y=FMath::Clamp(left,300.f,FMath::Min(548.f,132.f+room.X*416.f/848.f));
    }
    if(SheetPlan.Tight||SheetPlan.Broad){
        // The shade in the background stays under the ship.
        const FVector2f glass=DeckGlass(room);
        const float lane=SheetPlan.Mid-(beside?324.f:0.f);
        SheetPlan.Pool=FVector3f(SheetPlan.Edge.Left+SheetPlan.Nav+10.f+(SheetPlan.Tight?16.f:23.f)+lane*.5f-2.f,
            SheetPlan.Edge.Top+(SheetPlan.Tight?14.f:22.f)+44.f+(room.Y-132.f)*.5f+glass.Y*.15f,glass.X/683.f);
    }
    auto deck=SNew(SBox).HeightOverride(room.Y).HAlign(HAlign_Center).VAlign(VAlign_Center)[FreightDeck249(id,test,sell,tap,room)];
    if(beside){
        auto ports=SNew(SVerticalBox);
        OtherDocks(ports,e,id,sell?0:test);
        item->AddSlot().AutoHeight().Padding(0,0,0,8)[SNew(SHorizontalBox)
            +SHorizontalBox::Slot().FillWidth(1)[deck]
            +SHorizontalBox::Slot().AutoWidth().Padding(24,0,0,0)[SNew(SBox).WidthOverride(300.f)[ports]]];
    }else item->AddSlot().AutoHeight().Padding(0,0,0,8).VAlign(VAlign_Center)[deck];
'''),
    ('''    if(wire&&In(id,{"food","parts"})&&Has(e,"dispatch")&&
        Runtime->Game->Session.Dock()==TEXT("meadow")&&S(M(e,"frontier"),"phase")==TEXT("recovered"))
        item->AddSlot().AutoHeight().Padding(7,5,7,2)[NurseryLine345()];
    if(wire)OtherDocks(item,e,id,sell?0:test);
''',
     '''    if(watch)
        item->AddSlot().AutoHeight().Padding(7,5,7,2)[NurseryLine345()];
    if(wire&&!beside)OtherDocks(item,e,id,sell?0:test);
'''),
    # Masthead250
    ('''    frame->AddSlot().VAlign(VAlign_Top).HAlign(HAlign_Left).Padding(58,28,0,0)[mast];
''',
     '''    frame->AddSlot().VAlign(VAlign_Top).HAlign(HAlign_Left).Padding(SheetPlan.Edge.Left+6.f,SheetPlan.Tight?22.f:28.f,0,0)[mast];
'''),
    ('''    frame->AddSlot().VAlign(VAlign_Top).HAlign(HAlign_Right).Padding(0,22,68,0)[id];
''',
     '''    frame->AddSlot().VAlign(VAlign_Top).HAlign(HAlign_Right).Padding(0,SheetPlan.Tight?15.f:22.f,SheetPlan.Edge.Right+(SheetPlan.Tight?10.f:23.f),0)[id];
'''),
    # ChartWindow
    ('''    const float ph=Wide?323.f:214.f;
''',
     '''    const float ph=SheetPlan.Tight&&Ledgered()?(Wide?236.f:176.f):Wide?323.f:214.f;
'''),
    # CargoSlip
    ('''        [WatchLabel(FString::Printf(TEXT("%d U"),Batch->Units()),29,WFBenchColor::Text,true)];
''',
     '''        [Figure(FString::FromInt(Batch->Units()),TEXT("U"),29,WFBenchColor::Text)];
'''),
    ('''            [WatchLabel(FString::Printf(TEXT("%d U"),n),24,WFBenchColor::Text,true)];
        Items->AddSlot().AutoHeight().Padding(2,4)[line];
''',
     '''            [Figure(FString::FromInt(n),TEXT("U"),24,WFBenchColor::Text)];
        Items->AddSlot().AutoHeight().Padding(FMargin(2,4,0,4))[line];
'''),
    # BalanceStub
    ('''    auto Current=Dynamic([this](){return CR298(I(Runtime->Game->Session.Data(),"credits"));},21);
    Slip->AddSlot().AutoHeight().Padding(0,7,0,3)[Current];
''',
     '''    auto Current=Dynamic([this](){return Grouped(CR298(I(Runtime->Game->Session.Data(),"credits")));},21);
    Current->SetAutoWrapText(false);
    Slip->AddSlot().AutoHeight().Padding(0,7,0,3)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly).HAlign(HAlign_Left)[Current]];
'''),
    # OfferColumns
    ('''    FString Income=Header?TEXT("净收入 CR"):FString::FromInt(I(M(Item,"invoice"),"net"));
''',
     '''    FString Income=Header?TEXT("净收入 CR"):GroupCR(I(M(Item,"invoice"),"net"));
'''),
    # ExpectedHold
    ('''    auto Head=SNew(SHorizontalBox);
    if(ShowTemp&&B(Q,"cold"))Head->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(TEXT("冷藏"),19,WFBenchColor::Secondary)];
    if(Away)Head->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(16,0)[WatchLabel(FString::Printf(TEXT("%d U"),Units),26,WFBenchColor::Text,true)];
''',
     '''    if(Away){Row298(Sheet,ShowTemp&&B(Q,"cold")?TEXT("货量  ·  冷藏"):TEXT("货量"),FString::Printf(TEXT("%d U"),Units));return;}
    auto Head=SNew(SHorizontalBox);
    if(ShowTemp&&B(Q,"cold"))Head->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(TEXT("冷藏"),19,WFBenchColor::Secondary)];
'''),
    ('''        Head->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(12,0,0,0)[WatchLabel(
            FString::Printf(TEXT("%d / %d U"),actual?occupied:Used+Units,Capacity),24,WFBenchColor::Text,true)];
''',
     '''        Head->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(12,0,0,0)[Figure(
            FString::Printf(TEXT("%d / %d"),actual?occupied:Used+Units,Capacity),TEXT("U"),24,WFBenchColor::Text)];
'''),
    # AccountTotal
    ('''    if(Estimate.IsValid()&&Has(Estimate,"gross")&&Has(Estimate,"service")){
        auto Terms=SNew(SHorizontalBox);
        Terms->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(TEXT("报酬"),17,Soft)];
        Terms->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(12,0,0,0)[WatchLabel(CR298(I(Estimate,"gross")),22,Ink,true)];
        Terms->AddSlot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center)[WatchLabel(TEXT("服务费"),17,Soft)];
        Terms->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(12,0,0,0)[WatchLabel(CR298(-I(Estimate,"service")),22,Ink,true)];
        Body->AddSlot().AutoHeight()[Terms];
        Body->AddSlot().AutoHeight().Padding(0,9,0,7)[GaugeRail(0,1.f,Ink298(TEXT("9baba9")))];
    }
    auto Total=SNew(SHorizontalBox);
    Total->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(Caption,20,Ink)];
    Total->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(Paid?FString::Printf(TEXT("%+d"),Value):FString::FromInt(Value),39,Ink,true)];
    Total->AddSlot().AutoWidth().Padding(9,0,0,5).VAlign(VAlign_Bottom)[WatchLabel(TEXT("CR"),21,Ink,true)];
    Body->AddSlot().AutoHeight()[Total];
    Sheet->AddSlot().AutoHeight().Padding(0,12,0,9)[SNew(SOverlay)
        +SOverlay::Slot()[SNew(WFBenchColor::SPlate).Section(Paid?WFBenchColor::ELeaf::Paid:WFBenchColor::ELeaf::Quote)]
        +SOverlay::Slot().Padding(20,13,20,12)[Body]];
''',
     '''    // The card stands 10 units inside the column. Its smaller unit lets the digits end on the line of the rows around it.
    const auto Entry=[&](const FString& Name,const FString& Digits,int Words,int Size,FLinearColor Tone){
        Body->AddSlot().AutoHeight()[SNew(SHorizontalBox)
            +SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[SNew(STextBlock).Text(T(Name)).Font(Style(Words)).ColorAndOpacity(Tone)]
            +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom)[SNew(STextBlock).Text(T(Digits)).Font(FigureFace(Size)).ColorAndOpacity(Ink)]
            +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Bottom).Padding(8.f,0,0,(Size-19)*.267f)[SNew(SBox).WidthOverride(29.f)
                [SNew(STextBlock).Text(T(TEXT("CR"))).Font(FigureFace(19)).ColorAndOpacity(Ink)]]];
    };
    if(Estimate.IsValid()&&Has(Estimate,"gross")&&Has(Estimate,"service")){
        Entry(TEXT("报酬"),GroupCR(I(Estimate,"gross")),17,23,Soft);
        Entry(TEXT("服务费"),GroupCR(-I(Estimate,"service")),17,23,Soft);
        Body->AddSlot().AutoHeight().Padding(0,7,10,5)[GaugeRail(0,1.f,Ink298(TEXT("9baba9")))];
    }
    Entry(Caption,GroupCR(Value,Paid),20,39,Ink);
    Sheet->AddSlot().AutoHeight().Padding(0,12,0,9)[SNew(SOverlay)
        +SOverlay::Slot()[SNew(WFBenchColor::SPlate).Section(Paid?WFBenchColor::ELeaf::Paid:WFBenchColor::ELeaf::Quote)]
        +SOverlay::Slot().Padding(20,13,10,12)[Body]];
'''),
    # MarketTransfer
    ('''        MotionLabel->SetColorAndOpacity(FSlateColor(WFBenchColor::Amber));
''',
     '''        MotionLabel->SetColorAndOpacity(FSlateColor(WFBenchColor::Amber));
        MotionLabel->SetAutoWrapText(false);
'''),
    # Orders299
    ('''            if(AwayOrders)Content=SNew(SBox).Padding(FMargin(14,6))[DataRow(S(Offer,"name")+
''',
     '''            if(AwayOrders)Content=SNew(SBox).Padding(FMargin(14,SheetPlan.Tight?5:6))[DataRow(S(Offer,"name")+
'''),
    ('''            media->AddSlot().AutoHeight().Padding(0,4)[Row];
''',
     '''            media->AddSlot().AutoHeight().Padding(0,SheetPlan.Tight?2:4)[Row];
'''),
    ('''        Detail->AddSlot().AutoHeight()[Hold245(Freight245(S(Q,"id")),206)];
''',
     '''        Detail->AddSlot().AutoHeight()[Hold245(Freight245(S(Q,"id")),SheetPlan.Tight?150:206)];
'''),
    # DrawWorkbench
    ('''        Root->AddSlot()[SNew(SScaleBox).Stretch(EStretch::ScaleToFit).Visibility(EVisibility::SelfHitTestInvisible)
            [SNew(SBox).WidthOverride(1920).HeightOverride(1080).Visibility(EVisibility::SelfHitTestInvisible)[Motion->Bind(Cue::Switch,Frame)]]];
        if(!ExtraServices&&Bench!=EBench::Helm)
            {
            const bool Sun250=Bench==EBench::Dock&&DockSection==TEXT("market");
        if(!Sun250)Frame->AddSlot()[SNew(SBackgroundBlur).BlurStrength(11.f).BlurRadius(25).Visibility(EVisibility::HitTestInvisible)];
''',
     '''        const bool Paged=!ExtraServices&&Bench!=EBench::Helm;
        PlanSheet();
        auto OnSheet=[this](TSharedRef<SWidget> Content)->TSharedRef<SWidget>{
            return SNew(SScaleBox).Stretch(EStretch::ScaleToFit).Visibility(EVisibility::SelfHitTestInvisible)
                [SNew(SBox).WidthOverride(SheetPlan.Sheet.X).HeightOverride(SheetPlan.Sheet.Y).Visibility(EVisibility::SelfHitTestInvisible)[Content]];
        };
        auto Page=SNew(SOverlay);
        Root->AddSlot()[Motion->Bind(Cue::Switch,Page)];
        if(Paged)
            {
            // Sky, port photo and their shade cover the window whatever its shape. Only the sheet with the words is fitted into it.
            auto Back=SNew(SOverlay).Visibility(EVisibility::HitTestInvisible).Clipping(EWidgetClipping::ClipToBounds);
            Page->AddSlot()[Back];
            auto Cover=[Back](TSharedRef<SWidget> Content,FVector2f Size=FVector2f(1920.f,1080.f)){
                Back->AddSlot()[SNew(SScaleBox).Stretch(EStretch::ScaleToFill).HAlign(HAlign_Center).VAlign(VAlign_Center)
                    [SNew(SBox).WidthOverride(Size.X).HeightOverride(Size.Y)[Content]]];
            };
            const bool Sun250=Bench==EBench::Dock&&DockSection==TEXT("market");
        if(!Sun250)Back->AddSlot()[SNew(SBackgroundBlur).BlurStrength(11.f).BlurRadius(25).Visibility(EVisibility::HitTestInvisible)];
'''),
    ('''            Frame->AddSlot()[SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
''',
     '''            Back->AddSlot()[SNew(SImage).Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
'''),
    ('''        Frame->AddSlot()[daylight];
        if(Sun250){
            Frame->AddSlot()[Tint245(EPrismInk::GlassHood)];
            Frame->AddSlot()[SNew(SProjectionField)];
        }
        Frame->AddSlot()[SAssignNew(Horizon251,SBox).Visibility(EVisibility::HitTestInvisible)];
            Frame->AddSlot()[Tint245(EPrismInk::Body)];
''',
     '''        Cover(daylight);
        if(Sun250){
            Cover(Tint245(EPrismInk::GlassHood));
            Back->AddSlot()[OnSheet(SNew(SProjectionField).Pool_Lambda([this](){return SheetPlan.Pool;}))];
        }
        Cover(SAssignNew(Horizon251,SBox).Visibility(EVisibility::HitTestInvisible),SheetWall().Size);
            Cover(Tint245(EPrismInk::Body));
        Frame->AddSlot()[SNew(SPrismInk).Scene(EPrismInk::Body).Reading(SheetPlan.Tight?92.f:99.f).Terminal(FVector4f(SheetPlan.Edge.Left+9.f,0,0,0))];
'''),
    ('''                [SNew(WFBenchColor::SPlate).Section(WFBenchColor::ELeaf::Top)]];
''',
     '''                [SNew(WFBenchColor::SPlate).Section(WFBenchColor::ELeaf::Top)]];
        Page->AddSlot()[OnSheet(Frame)];
'''),
    ('''        if(!NavigationOpen580())Frame->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(Bench==EBench::Helm||ExtraServices?34.f:313.f,22)[Tabs];
''',
     '''        if(!NavigationOpen580())Frame->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(Paged?SheetPlan.Edge.Left+SheetPlan.Nav+(SheetPlan.Tight?16.f:8.993f):34.f,SheetPlan.Tight?16.f:22.f)[Tabs];
'''),
    ('''            Ruling(Left,18.f);
            if(Dock){
                int previousGroup=-1;
''',
     '''            Ruling(Left,SheetPlan.Tight?12.f:18.f);
            if(Dock){
                int previousGroup=-1,entries=0;
'''),
    ('''                Left->AddSlot().AutoHeight().Padding(0,2)[Select];
                }
''',
     '''                Left->AddSlot().AutoHeight().Padding(0,SheetPlan.Tight?1.f:2.f)[Select];
                ++entries;
                }
                // Heading, rules and balance take 211 units of the column, a line of the menu 30.
                if(SheetPlan.Tight)SheetPlan.Row=FMath::Clamp(((SheetPlan.Sheet.Y-SheetPlan.Edge.Top-SheetPlan.Edge.Bottom-26.f-211.f)/FMath::Max(entries,1)-32.f)*.5f,1.f,8.f);
'''),
    ('''        if(!extended)Columns->AddSlot().FillWidth(.139f)[WorkbenchColumn(Left,WFBenchColor::ELeaf::Nav)];
        instrument->AddSlot().FillWidth(extended?.55f:market250?.528f:freight250?.512f:.495f).Padding(0,0,12,0)[WorkbenchColumn(Mid,WFBenchColor::ELeaf::Manifest)];
        if(HasOperations||Right->GetChildren()->Num()||(CanRetryDockOrder()&&G.SaveStatusCode==TEXT("failed")))
        instrument->AddSlot().FillWidth(extended?.45f:market250?.314f:freight250?.330f:.347f).VAlign(VAlign_Fill).Padding(0,market250&&!TradePanel.Quote?64.f:10.f,12,21)
            [WorkbenchColumn(Decision,WFBenchColor::ELeaf::Dispatch)];
        Columns->AddSlot().FillWidth(extended?1.f:.861f).Padding(10,0,0,0)[instrument];
        Frame->AddSlot().Padding(52,116,45,32)[Columns];
''',
     '''        if(!extended)Columns->AddSlot().AutoWidth()[SNew(SBox).WidthOverride(SheetPlan.Nav)[WorkbenchColumn(Left,WFBenchColor::ELeaf::Nav)]];
        auto Middle=WorkbenchColumn(Ledgered()&&In(DockSection,{"charter","field"})?
            KeepScroll(Mid,FString::Printf(TEXT("%s:%d"),*DockSection,DockSection==TEXT("field")?FieldTab:CharterPage)):
            StaticCastSharedRef<SWidget>(Mid),WFBenchColor::ELeaf::Manifest);
        // These pages are composed for the usual sheet. With large text their middle keeps its proportions and only the rest grows.
        if(SheetPlan.Tight&&!Ledgered())
            Middle=SNew(SScaleBox).Stretch(EStretch::ScaleToFit).VAlign(VAlign_Top).HAlign(HAlign_Left)[SNew(SBox).WidthOverride(904.f).HeightOverride(932.f)[Middle]];
        instrument->AddSlot().FillWidth(extended?.55f:1.f).Padding(0,0,12,0)[Middle];
        if(HasOperations||Right->GetChildren()->Num()||(CanRetryDockOrder()&&G.SaveStatusCode==TEXT("failed"))){
            const FMargin Rim=SheetPlan.Tight?FMargin(0,4,6,6):FMargin(0,market250&&!TradePanel.Quote?64.f:10.f,12,21);
            auto Side=WorkbenchColumn(Decision,WFBenchColor::ELeaf::Dispatch);
            if(extended)instrument->AddSlot().FillWidth(.45f).Padding(Rim)[Side];
            else instrument->AddSlot().AutoWidth().Padding(Rim)[SNew(SBox).WidthOverride(SheetPlan.Side)[Side]];
        }
        Columns->AddSlot().FillWidth(1.f).Padding(10,0,0,0)[instrument];
        Frame->AddSlot().Padding(SheetPlan.Edge)[Columns];
'''),
)

HUD=(
    # OnPaint
    ('''            for(const auto& s:stops)keys.Emplace(FVector2D(d*s.Key),s.Value*tint);
''',
     '''            // Behind a port photo the stops are measured on a 16 : 9 window. Terminal lays them on a window of another shape.
        const bool lay=Scene==EPrismInk::Departure&&Terminal.Y>0.f;
        for(const auto& s:stops)keys.Emplace(FVector2D(lay?PV(w*FMath::Clamp(Terminal.X+Terminal.Y*s.Key,0.f,1.f),h*FMath::Clamp(Terminal.Z+Terminal.W*s.Key,0.f,1.f)):d*s.Key),s.Value*tint);
'''),
    ('''if(Scene==EPrismInk::Body){
''',
     '''if(Scene==EPrismInk::Body){
    // The shade covers the window. The rule under the masthead is drawn on the sheet, alone, at the height in Reading.
    if(Reading>0.f){line(Terminal.X,Reading,w-Terminal.X,Reading,salt,.12f,1.f);return z+2;}
'''),
    # fog
    ('''    line(61,99,w-61,99,salt,.12f,1.f);
''',
     ''),
    # Layer
    ('''// Registration against the whole 1920 x 1080 workbench, not a screen crop.
''',
     '''// Registration against the whole sheet of the workbench, not a screen crop.
'''),
    # SLATE_BEGIN_ARGS
    ('''    SLATE_BEGIN_ARGS(SProjectionField){} SLATE_END_ARGS()
    void Construct(const FArguments&){SetVisibility(EVisibility::HitTestInvisible);}
''',
     '''    SLATE_BEGIN_ARGS(SProjectionField):_Pool(FVector3f(796.8f,390.96f,1.f)){} SLATE_ATTRIBUTE(FVector3f,Pool) SLATE_END_ARGS()
    void Construct(const FArguments& a){Pool=a._Pool;SetVisibility(EVisibility::HitTestInvisible);}
'''),
    # OnPaint
    ('''        WFOrbitalPrint::Layer(g,out,z,*FCoreStyle::Get().GetBrush("WhiteBrush"),88,54,0,1,[tint](float u,float v){
            const float x=(u-.415f)*1920.f,y=(v-.362f)*1080.f;
''',
     '''        const FVector3f at=Pool.Get();const FVector2f size(g.GetLocalSize());
        WFOrbitalPrint::Layer(g,out,z,*FCoreStyle::Get().GetBrush("WhiteBrush"),88,54,0,1,[tint,at,size](float u,float v){
            const float x=(u*size.X-at.X)/at.Z,y=(v*size.Y-at.Y)/at.Z;
'''),
    ('''        return z;
    }
};
''',
     '''        return z;
    }
private:
    TAttribute<FVector3f> Pool;
};
'''),
    # SLATE_BEGIN_ARGS
    ('''            [this](bool Active334){MarketActive334(Active334);});
''',
     '''            [this](bool Active334){MarketActive334(Active334);});
        if(GConfig&&!GGameUserSettingsIni.IsEmpty())GConfig->GetBool(TEXT("WayfarerInterface"),TEXT("LargeText"),LargeText,GGameUserSettingsIni);
'''),
    # Tick
    ('''    virtual void Tick(const FGeometry& Geometry,double Time,float Delta) override{
''',
     '''    virtual void Tick(const FGeometry& Geometry,double Time,float Delta) override{
        if(Geometry.GetLocalSize().X>1.f&&Geometry.GetLocalSize().Y>1.f)SheetRoom=FVector2f(Geometry.GetLocalSize());
'''),
    # StructureKey
    ('''            Key+=TEXT("|market:")+FString::FromInt(I(M(M(D,"economy"),"district"),"shift"));
''',
     '''            Key+=TEXT("|market:")+FString::FromInt(I(M(M(D,"economy"),"district"),"shift"));
        if(Bench==EBench::Dock)Key+=FString::Printf(TEXT("|sheet:%.0fx%.0f:%.2f"),SheetSize().X,SheetSize().Y,SheetRoom.X/FMath::Max(SheetRoom.Y,1.f));
'''),
    # SelectTitle
    ('''        TitleIndex=FMath::Max(0,TitleActions.Find(Id));
''',
     '''        TitleIndex=FMath::Max(0,TitleActions.Find(Id));
    }else if(Id==TEXT("letters")){
        SetLargeText(!LargeText);Rebuild();
        TitleIndex=FMath::Max(0,TitleActions.Find(Id));
'''),
    # Place
    ('''        Place(2,72,273,728,541,Glass);
''',
     '''        Place(2,72,273,728,611,Glass);
'''),
    ('''        Item(TEXT("back"),TEXT("返回"),2,88,714,230,60,20);
''',
     '''        Item(TEXT("letters"),LargeText?TEXT("放大靠港文字　开"):TEXT("放大靠港文字　关"),2,88,681,425,60,19);
        Item(TEXT("back"),TEXT("返回"),2,88,784,230,60,20);
'''),
    # BuildTree
    ('''        Root->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0,32,0,0)[SNew(SBox).WidthOverride(560)[SAssignNew(AlertBox,SBorder).BorderImage(Theme->Brush(TEXT("toast"))).Visibility_Lambda([this](){return UI.Alert.IsEmpty()||Runtime->Game->Paused?EVisibility::Collapsed:EVisibility::SelfHitTestInvisible;}).Padding(FMargin(14,10))[SNew(SHorizontalBox)+SHorizontalBox::Slot().AutoWidth()[Icon(TEXT("warning"))]+SHorizontalBox::Slot().FillWidth(1).Padding(10,0)[ApproachLine.ToSharedRef()]]]];
        Notification=Dynamic([this](){return ToastText();},18);Notification->SetAutoWrapText(true);
        Root->AddSlot().HAlign(HAlign_Center).VAlign((G.Seated||G.External)?VAlign_Top:VAlign_Bottom).Padding(TAttribute<FMargin>::CreateLambda([this](){return (Runtime->Game->Seated||Runtime->Game->External)?FMargin(32,UI.Alert.IsEmpty()?32:92,32,0):FMargin(32,0,32,100);}))[SNew(SBox).MinDesiredWidth(456).MaxDesiredWidth(560)[SNew(SBorder).BorderImage(Theme->Brush(TEXT("toast"))).Visibility_Lambda([this](){return Runtime->Game->Panel!=TEXT("journal")&&!Runtime->Game->Paused&&!ToastText().IsEmpty()&&FPlatformTime::Seconds()<ToastUntil?EVisibility::SelfHitTestInvisible:EVisibility::Collapsed;}).Padding(FMargin(16,10))[SNew(SHorizontalBox)+SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Icon(TEXT("info"))]+SHorizontalBox::Slot().FillWidth(1).Padding(8,0)[Notification.ToSharedRef()]+SHorizontalBox::Slot().AutoWidth()[Plain(TEXT("J 日志"),18)]]]];
''',
     '''        Root->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(TAttribute<FMargin>::CreateLambda([this](){return FMargin(NoticeShift(),32,0,0);}))[SNew(SBox).WidthOverride(560)[SAssignNew(AlertBox,SBorder).BorderImage(Theme->Brush(TEXT("toast"))).Visibility_Lambda([this](){return UI.Alert.IsEmpty()||Runtime->Game->Paused?EVisibility::Collapsed:EVisibility::SelfHitTestInvisible;}).Padding(FMargin(14,10))[SNew(SHorizontalBox)+SHorizontalBox::Slot().AutoWidth()[Icon(TEXT("warning"))]+SHorizontalBox::Slot().FillWidth(1).Padding(10,0)[ApproachLine.ToSharedRef()]]]];
        Notification=Dynamic([this](){return ToastText();},18);Notification->SetAutoWrapText(true);
        Root->AddSlot().HAlign(HAlign_Center).VAlign((G.Seated||G.External)?VAlign_Top:VAlign_Bottom).Padding(TAttribute<FMargin>::CreateLambda([this](){return (Runtime->Game->Seated||Runtime->Game->External)?FMargin(32+NoticeShift(),UI.Alert.IsEmpty()?32:92,32,0):FMargin(32,0,32,100);}))[SNew(SBox).MinDesiredWidth(456).MaxDesiredWidth(560)[SNew(SBorder).BorderImage(Theme->Brush(TEXT("toast"))).Visibility_Lambda([this](){return Runtime->Game->Panel!=TEXT("journal")&&!Runtime->Game->Paused&&!ToastText().IsEmpty()&&FPlatformTime::Seconds()<ToastUntil?EVisibility::SelfHitTestInvisible:EVisibility::Collapsed;}).Padding(FMargin(16,10))[SNew(SHorizontalBox)+SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[Icon(TEXT("info"))]+SHorizontalBox::Slot().FillWidth(1).Padding(8,0)[Notification.ToSharedRef()]+SHorizontalBox::Slot().AutoWidth()[Plain(TEXT("J 日志"),18)]]]];
'''),
    ('''                    [this](){SetReducedMotion(!Motion->Reduced,true);Rebuild();})];
''',
     '''                    [this](){SetReducedMotion(!Motion->Reduced,true);Rebuild();})];
                Body->AddSlot().AutoHeight().Padding(0,4)[Button(LargeText?TEXT("放大靠港文字    开"):TEXT("放大靠港文字    关"),
                    [this](){SetLargeText(!LargeText);Rebuild();})];
'''),
)

def install(change,read,unit):
    change('Workbench298.inl',*WORKBENCH)
    change('ClientHUD.cpp',*HUD)
