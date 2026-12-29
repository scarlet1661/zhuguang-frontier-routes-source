void OtherDocks(TSharedRef<SVerticalBox> body,const Map& E,const FString& Good,int buying){
    const auto here=Runtime->Game->Session.Dock();
    if(!In(Good,{"parts","ore","food"}))return;
    const auto b=M(E,"district");
    const int age=I(b,"shift")-I(M(b,"wire"),"asof");
    const int aboard=I(M(M(E,"hold"),TCHAR_TO_UTF8(*Good)),"units");
    Ruling(body,6.f);
    Row298(body,TEXT("外港首价"),!Has(b,"wire")?FString(TEXT("待报盘")):age?
        FString::Printf(TEXT("%d 班前报价，余量估算"),age):FString(TEXT("刚更新")),WFBenchColor::Secondary);
    auto ports=SNew(SHorizontalBox);
    body->AddSlot().AutoHeight().Padding(0,10,0,5)[ports];
    // Price and room as published. Then the port's own word: how long this good lasts there, or how much of it waits,
    // and what the ships do about it.
    auto line=[&](const FString& id,const FString& port,const FString& quote,const FString& room,const Map& word,bool open){
        auto place=SNew(SOverlay);
        place->AddSlot()[Photo245(id,101)];
        place->AddSlot()[Tint245(EPrismInk::Beam)];
        auto signs=SNew(SVerticalBox);
        auto cost=SNew(SHorizontalBox);
        cost->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,18,0)[WatchLabel(port,18,WFBenchColor::Text)];
        cost->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(quote+(open?FString(TEXT(" CR/U")):FString()),21,open?WFBenchColor::Good:WFBenchColor::Secondary,true)];
        signs->AddSlot().AutoHeight()[cost];
        const auto store=S(word,"store"),ship=S(word,"ship");
        auto state=SNew(SHorizontalBox);
        // The store may be amber. It goes first, where the photo is dark.
        if(!store.IsEmpty())state->AddSlot().AutoWidth().Padding(0,0,18,0)[WatchLabel(store,16,B(word,"thin")?WFBenchColor::Amber:WFBenchColor::Text)];
        if(open)state->AddSlot().AutoWidth()[WatchLabel(TEXT("可收  ")+room,16,WFBenchColor::Text)];
        if(open||!store.IsEmpty())signs->AddSlot().AutoHeight()[state];
        if(!ship.IsEmpty())signs->AddSlot().AutoHeight()[WatchLabel(ship,15,WFBenchColor::Amber)];
        place->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(16,0,0,12)[signs];
        ports->AddSlot().FillWidth(1).Padding(0,0,7,0)[SNew(SBox).HeightOverride(101).Clipping(EWidgetClipping::ClipToBounds)[place]];
    };
    for(auto Place:{"haven","agri_surface","mine_surface"}){
        if(Key(Place)==here)continue;
        const auto snap=WFEconomy::DistrictBid(E,Key(Place),Good);
        const bool receives=snap&&B(snap,"accepts");
        const int room=receives?I(snap,"free"):0;
        auto title=FString(Key(Place)==TEXT("haven")?TEXT("启明"):Key(Place)==TEXT("agri_surface")?TEXT("青禾"):TEXT("石脊"));
        if(!Has(b,"wire")){line(Key(Place),title,TEXT("未知"),TEXT("—"),Make(),false);continue;}
        auto word=WFEconomy::DistrictWord(E,here,Key(Place),Good,aboard+buying,buying);
        if(!word)word=Make();
        line(Key(Place),title,room?FString::FromInt(I(snap,"bid")):FString(receives?TEXT("仓满"):TEXT("不收")),
            room?FString::FromInt(room)+TEXT(" U"):FString(TEXT("—")),word,room>0);
    }
    // The present port, for the crates that could be unloaded here now.
    const int selling=!buying&&WFEconomy::CanTrade(E,here,Good,false)?FMath::Min(aboard,Quantity):0;
    const auto word=WFEconomy::DistrictWord(E,here,here,Good,selling);
    const auto note=word?S(word,"line"):FString();
    if(!note.IsEmpty())body->AddSlot().AutoHeight().Padding(0,5)[WatchLabel(note,17,WFBenchColor::Amber)];
}
