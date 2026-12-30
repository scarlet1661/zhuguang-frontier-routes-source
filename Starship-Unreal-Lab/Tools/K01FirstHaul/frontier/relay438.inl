// The same three stores that RefreshWatch reads in the transfer hall.
// Quantity is the live shelf. Outstanding demand follows one signed receipt even if a
// shuttle arrives or the watch consumes supplies between the two pallets.
struct FWatchRack438 {
    int Level[3]={};
    int Posted=0;
    bool Valid=false;
    int Shifts()const{return FMath::Min3(Level[0],Level[1],Level[2]);}
    FString Need()const{
        if(!Valid)return {};
        if(Posted==8)return TEXT("等药包  4 U");
        if(Posted==4)return TEXT("等口粮、药包  各 4 U");
        if(!Posted)return TEXT("待交接  12 U");
        if(FMath::Max3(Level[0],Level[1],Level[2])>2)return TEXT("暂缓收货");
        return TEXT("可再收  12 U");
    }
};
static FWatchRack438 ReadRack438(const Map& D,const FString& id){
    FWatchRack438 r;
    if(id.IsEmpty()||S(D,"order_key")!=TEXT("relief")||S(M(D,"flight"),"dock")!=TEXT("relay")||
        !In(S(D,"stage"),{"rendezvous","settled"}))return r;
    const auto book=M(M(D,"economy"),"dispatch"),bins=M(book,"observe");
    const auto opened=M(book,"ticket");
    const auto bill=S(opened,"id")==id?opened:M(book,"last");
    if(S(bill,"id")!=id||S(bill,"order")!=TEXT("relief")||S(bill,"dest")!=TEXT("relay")||
        I(bill,"total")!=12||!Has(bins,"water")||!Has(bins,"food")||!Has(bins,"medicine"))return r;
    r.Level[0]=I(bins,"water");r.Level[1]=I(bins,"food");r.Level[2]=I(bins,"medicine");
    if(B(bill,"signed")&&S(M(D,"receipt"),"id")==id)r.Posted=I(bill,"posted");
    r.Valid=true;return r;
}
FWatchRack438 LiveRack438()const{
    if(!Runtime.IsValid()||!Runtime->Game)return {};
    const auto& s=Runtime->Game->Session;
    return ReadRack438(s.Data(),s.ContractId());
}
void HomeSlip438(TSharedRef<SVerticalBox> tray){
    const auto& G=*Runtime->Game;
    if(G.Cargo.Busy()||!CanReadBerthBoard()||WFEconomy::DueFreight(G.Session.Data())||
        LiveRack438().Posted!=12||G.Session.ReadOnly)return;
    const auto receipt=G.Session.ContractId();
    const auto origin=S(M(G.Session.Data(),"contract_terms"),"origin");
    if(origin.IsEmpty())return;
    // A real return quote; keep all alternatives and the pilot's previous
    // pencil mark. Browsing a recommendation never signs a contract.
    const auto quotes=G.Session.BerthQuotes();
    const Map* option=nullptr;
    for(const auto& q:quotes){
        if(!B(q,"acceptable")||S(q,"destination")!=origin)continue;
        if(!option||(S(*option,"id")==TEXT("relief")&&S(q,"id")!=TEXT("relief")))option=&q;
        if(SameBerthBill()&&Pencilled==S(q,"id")){option=&q;break;}
    }
    if(!option)return;
    const FString job=S(*option,"id");
    const int net=I(M(*option,"invoice"),"net"),units=I(*option,"units");
    const FString caption=FString::Printf(TEXT("回%s     %s   %d U      预计 %s CR"),
        *WFEconomy::PortName(origin),*S(*option,"name"),units,*GroupCR(net,true));
    tray->AddSlot().AutoHeight().Padding(0,17,0,0)[SNew(SBox).MinDesiredHeight(54.f)
        [BenchButton(TEXT("quay:home438"),caption,[this,receipt,job,origin,net,units](){
            const auto& live=*Runtime->Game;
            if(live.Cargo.Busy()||!CanReadBerthBoard()||receipt!=live.Session.ContractId()||
               LiveRack438().Posted!=12||WFEconomy::DueFreight(live.Session.Data()))return;
            for(const auto& q:live.Session.BerthQuotes()){
                if(S(q,"id")!=job||S(q,"destination")!=origin||!B(q,"acceptable")||
                   I(q,"units")!=units||I(M(q,"invoice"),"net")!=net)continue;
                PencilledBill=I(live.Session.Data(),"serial");PencilledAt=live.Session.Dock();Pencilled=job;
                OpenNextOrders();return;
            }
            Rebuild();
        })]];
}
void WatchRack438(TSharedRef<SVerticalBox> panel){
    if(!LiveRack438().Valid)return;
    Ruling(panel,9.f);
    auto title=SNew(SHorizontalBox);
    title->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(TEXT("观测组料架"),23,WFBenchColor::Text)];
    auto shifts=Dynamic([this](){
        const auto rack=LiveRack438();
        return rack.Shifts()?FString::Printf(TEXT("可值 %d 班"),rack.Shifts()):FString(TEXT("未凑齐一班"));
    },20);
    shifts->SetColorAndOpacity(TAttribute<FSlateColor>::CreateLambda([this](){
        return FSlateColor(LiveRack438().Shifts()?WFBenchColor::Good:WFBenchColor::Amber);
    }));
    title->AddSlot().FillWidth(1).VAlign(VAlign_Center).Padding(24,0)[shifts];
    title->AddSlot().AutoWidth().VAlign(VAlign_Center)[Dynamic([this](){return LiveRack438().Need();},18)];
    panel->AddSlot().AutoHeight().Padding(0,4,0,9)[title];
    auto rack=SNew(SHorizontalBox);
    for(int i=0;i<3;++i){
        const auto sku=i==0?TEXT("water"):i==1?TEXT("food"):TEXT("medicine");
        const auto label=i==0?TEXT("净水"):i==1?TEXT("口粮"):TEXT("药包");
        auto pair=SNew(SHorizontalBox);
        pair->AddSlot().AutoWidth().VAlign(VAlign_Center)
            [SNew(SBox).WidthOverride(98.f).HeightOverride(85.f)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
                [Sample256(sku,1.f)]]];
        auto chart=SNew(SVerticalBox);
        auto text=SNew(SHorizontalBox);
        text->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(label,18,WFBenchColor::Secondary)];
        text->AddSlot().AutoWidth()[Dynamic([this,i](){return FString::Printf(TEXT("%d U"),LiveRack438().Level[i]);},21)];
        chart->AddSlot().AutoHeight()[text];
        auto rail=SNew(SHorizontalBox);
        for(int u=0;u<6;++u){
            rail->AddSlot().FillWidth(1).Padding(0,0,3,0)[SNew(SBox).HeightOverride(10.f)
                [SNew(SImage).Image(FCoreStyle::Get().GetBrush(TEXT("WhiteBrush")))
                .ColorAndOpacity_Lambda([this,i,u](){
                    const auto filled=LiveRack438().Level[i];
                    return FSlateColor(u>=filled?FLinearColor(.036f,.052f,.059f,1.f):WFBenchColor::Good);
                })]];
        }
        chart->AddSlot().AutoHeight().Padding(0,6,0,0)[rail];
        pair->AddSlot().FillWidth(1).VAlign(VAlign_Center).Padding(4,0,10,0)[chart];
        rack->AddSlot().FillWidth(1).Padding(i?8:0,0,i<2?8:0,0)
            [SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush(TEXT("WhiteBrush")))
                .BorderBackgroundColor(FLinearColor(.014f,.026f,.036f,.78f)).Padding(FMargin(2.f))[pair]];
    }
    panel->AddSlot().AutoHeight()[rack];
    HomeSlip438(panel);
}
