// An unreserved suggestion. Only the pilot who is actually alongside sees
// this price. Charter stock, wages and in-flight cargo are never a wallet.
struct FBackhaul442 {
    FString Port,Good;
    int Units=0,Cost=0,Low=0,High=0;
    Map Span;
};
bool CanBring442(const Map& offer,FBackhaul442& result)const{
    auto& game=*Runtime->Game;
    auto& s=game.Session;
    if(AwayOrders||s.ReadOnly||!game.RemoteServices()||game.Cargo.Busy()||
       s.Stage()!=TEXT("available")||!B(offer,"acceptable")||
       S(offer,"destination")!=TEXT("haven"))return false;
    const auto d=s.Data(),e=M(d,"economy");
    result.Port=s.Dock();
    const bool relay=result.Port==TEXT("relay");
    if(!relay&&(WFLane::SharedFreightEnabled()||!Has(e,"district")||
       !In(result.Port,{"mine_surface","agri_surface"})))return false;
    if(WFEconomy::Destination(d)!=TEXT("haven")||WFEconomy::DueFreight(d)>0)return false;
    result.Good=result.Port==TEXT("agri_surface")?TEXT("food"):TEXT("ore");
    if(I(M(M(e,"hold"),TCHAR_TO_UTF8(*result.Good)),"units")>0)return false;
    // Keep the relay's single lot. A surface port quotes the full remaining
    // whole lots or stays out of the way. No order or inventory is reserved.
    const int room=I(offer,"freeAfter");
    if(room<4)return false;
    result.Units=relay?4:(room/4)*4;
    const auto bid=s.Quote(result.Good,result.Units,true);
    if(!B(bid,"ok")||I(bid,"profit")<=0||I(bid,"total")<=0||
       (Has(bid,"forecastAvailable")&&!B(bid,"forecastAvailable")))return false;
    result.Cost=I(bid,"total");
    if(I(d,"credits")<result.Cost)return false;
    result.Span=WFEconomy::Span115(e,TEXT("haven"),result.Good,result.Units,100.);
    if(!relay&&(!result.Span||I(result.Span,"fit")<result.Units))return false;
    result.Low=result.Span?I(result.Span,"low")-result.Cost:I(bid,"profit");
    result.High=result.Span?I(result.Span,"high")-result.Cost:result.Low;
    return result.High>0;
}
void ReturnCoLoad(TSharedRef<SVerticalBox> Box,const Map& Offered){
    FBackhaul442 option;
    if(!CanBring442(Offered,option))return;
    const auto what=FString::Printf(TEXT("顺带%s  %d U"),*WFEconomy::GoodName(option.Good),option.Units);
    const auto amount=GroupCR(option.Low,true)+(option.Low==option.High?FString():TEXT(" 至 ")+GroupCR(option.High,true))+TEXT(" CR");
    const auto action=option.Good==TEXT("ore")?TEXT("order:ore-offer"):TEXT("order:food-offer");
    auto line=SNew(SHorizontalBox);
    line->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(what,19,WFBenchColor::Text)];
    auto economics=SNew(SVerticalBox);
    economics->AddSlot().AutoHeight()[WatchLabel(TEXT("预估差价  ")+amount,18,option.Low<0?WFBenchColor::Amber:WFBenchColor::Good)];
    if(option.Span)economics->AddSlot().AutoHeight()[WatchLabel(TEXT("启明港 · ")+Heard115(option.Span),16,WFBenchColor::Secondary)];
    line->AddSlot().FillWidth(1.f).Padding(14,0,6,0).VAlign(VAlign_Center)[economics];
    line->AddSlot().AutoWidth().VAlign(VAlign_Center)[BenchButton(action,TEXT("查看买价"),[this,chosen=S(Offered,"id"),option](){
        auto& game=*Runtime->Game;
        FBackhaul442 current;
        if(Bench!=EBench::Dock||DockSection!=TEXT("orders")||OrderPreview!=chosen||
           !CanBring442(game.Session.OrderOffer(chosen),current)||current.Port!=option.Port||
           current.Good!=option.Good||current.Units!=option.Units||current.Cost!=option.Cost||
           current.Low!=option.Low||current.High!=option.High){Rebuild();return;}
        ReturnOrder=chosen;
        DockSection=TEXT("market");Good298=current.Good;QuantityChosen=true;Quantity=current.Units;
        PreviewBenchTrade(Good298,Quantity,true);
        Rebuild();
    })];
    Box->AddSlot().AutoHeight().Padding(0,6,0,0)[line];
}
