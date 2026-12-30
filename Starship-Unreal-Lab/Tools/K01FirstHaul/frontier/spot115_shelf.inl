// 115. Shelves without a bulletin: Farwatch, Polaris, water and medicine at Haven. What a pilot can know of them from afar
// follows from the public calendar and from the pilot's own trades there. Every third shift a shelf moves up to 8 U back
// to its usual stock, then the good in demand gives 6 U. The live shelf is never read, so nothing new shows before its shift.
namespace Far115 {
constexpr int Trace=40;                             // rotations without a trade after which none of them is felt any more
static bool shelf(const Map& E,const FString& port,const FString& good){
    if(port==TEXT("industrial_exchange"))return good==TEXT("food");
    return District::index(port,good)<0&&Stations(E).Contains(port)&&!(port==TEXT("meadow")&&In(good,{"food","parts"}));
}
// The aid run to the greenhouse has its date too. With it the greenhouse stops asking for parts. Returns the units it brings.
static int aid(const Map& view,int turn){
    const int missing=Remaining(view);
    if(missing>0&&S(M(view,"frontier"),"booked").IsEmpty()&&turn*3>=I(M(view,"district"),"aid_due"))Supply(view,8,false);
    return missing-Remaining(view);
}
// One rotation of the calendar. The view keeps its own clock, demand goes by it.
static int turned(const Map& view,const FString& port,const FString& good,int stock,int turn,int cycleStart=0){
    if(port==TEXT("industrial_exchange"))return FMath::Max(0,stock-4);
    stock=Move(stock,Base(port,good,2),8);
    if(turn<=0)return stock;
    Set(M(view,"district"),"shift",turn*3);
    // Before the first repair all demand at the farm was for pump assemblies.
    // A later delivery cannot make yesterday's mineral shelf lose 6 U.
    if(turn<cycleStart)return stock;
    return Focus(view,port)==good?FMath::Max(0,stock-6):stock;
}
// The view of a far port gets these shelves as they stood in the published shift, or at the pilot's last trade there if
// that is newer. Its clock says which.
static void publish(const Map& E,const Map& view,const FString& port){
    struct Lot {int Good,Turn,Units;};
    TArray<Lot> lots;                                  // newest first
    const auto goods=Goods(E);
    const auto book=M(E,"district");
    const int asof=port==TEXT("meadow")?I(book,"shift"):I(M(book,"wire"),"asof");  // the greenhouse reports its stores itself
    const auto rows=A(E,"ledger");
    int turn=I(book,"shift")/3,quiet=turn,known=asof/3;
    int opened=-1;                                      // the outer station lays out its shelf when the pilot first docks
    const bool farm=port==TEXT("meadow"),mill=port==TEXT("industrial_exchange");
    const auto garden=Dispatch::garden(E);
    int cycleStart=farm?(I(book,"aid_due")+2)/3:0;
    int withdrawn=0,meals=0,posted=I(garden,"trade");
    bool clock=true,growing=true;
    for(int i=rows.Num()-1;i>=0&&(quiet-turn<Trace||(farm&&growing));--i){
        const auto row=rows[i]->AsObject();const auto kind=S(row,"kind");
        if(kind==TEXT("outer_market_open")&&port==TEXT("outer_hub")){opened=turn;break;}
        if(farm&&kind==TEXT("port_watch"))growing=false;
        if(farm&&kind==TEXT("greenhouse_accept"))cycleStart=FMath::Min(cycleStart,turn+1);
        if(mill&&kind==TEXT("industrial_market_open")){opened=turn;break;}
        clock=clock&&kind!=TEXT("district_open");
        if(kind==TEXT("market_tick")){turn-=!clock;continue;}  // before the shift clock every change of port was a rotation
        if(kind==TEXT("district_shift")){
            const int through=I(row,"through");
            if(port==TEXT("relay")&&through<=asof&&Has(row,"rescue"))for(const auto* good:{"parts","food"})
                lots.Add({goods.Find(Key(good)),through/3,-I(M(row,"rescue"),good)});
            turn=(through-I(row,"count"))/3;continue;
        }
        if(S(row,"port")!=port)continue;
        // Repair purchases also move ordinary parts. Only a counted unload (trade_rack)
        // moves a rules-9 sale. A return shipment reserves food on signature.
        const bool part=kind==TEXT("kit_buy")||(kind==TEXT("yard_repair")&&S(row,"source")==TEXT("port"));
        if(farm&&growing&&kind==TEXT("client_accept")&&S(row,"order")==TEXT("meadow_return"))meals+=I(row,"qty");
        const int units=part?-1:kind==TEXT("buy")?-I(row,"qty"):kind==TEXT("trade_rack")?I(row,"to")-I(row,"from"):
            kind==TEXT("sell")&&I(row,"rules")!=9?I(row,"qty"):0;
        if(!units)continue;
        const auto what=part?FString(TEXT("parts")):S(row,"good");
        if(farm&&growing&&what==TEXT("parts")){
            if(units<0)withdrawn-=units;
            else {
                if(posted>=8&&posted-units<8)cycleStart=FMath::Min(cycleStart,turn+1);
                posted-=units;
            }
        }
        lots.Add({goods.Find(what),turn,units});quiet=turn;
        known=FMath::Max(known,turn);
    }
    // Use the cooperative's production statement and our own receipts. Do not
    // copy unreported rack changes at the farm, even on the current shift.
    if(farm&&Has(garden,"originFood")){
        const auto bins=TradeInventory(view,port);
        const int food=I(garden,"originFood")+I(garden,"harvest")-I(garden,"customer")-I(garden,"reserve")-meals;
        const int received=I(garden,"trade")+I(garden,"handoff")+I(garden,"assist");
        const int delivered=I(M(E,"frontier"),"delivered");
        const int fitted=FMath::Min(delivered,6)-FMath::Clamp(delivered-received,0,6);
        Set(bins,"food",FMath::Max(0,food));
        Set(bins,"parts",FMath::Max(0,I(garden,"originParts")+received-fitted-I(garden,"sparesUsed")-withdrawn));
    }
    for(int k=0;k<goods.Num();++k){
        if(!shelf(E,port,goods[k]))continue;
        int at=known,stock=mill?8:Base(port,goods[k],2);
        for(const auto& lot:lots)if(lot.Good==k)at=lot.Turn;
        if(mill)at=opened>=0?opened:FMath::Max(0,at-Trace);
        else if(at>opened)stock=turned(view,port,goods[k],stock,at,cycleStart);
        for(int i=lots.Num()-1;i>=0;--i){
            if(lots[i].Good!=k)continue;
            while(at<lots[i].Turn)stock=turned(view,port,goods[k],stock,++at,cycleStart);
            stock=FMath::Max(0,stock+lots[i].Units);
        }
        while(at<known)stock=turned(view,port,goods[k],stock,++at,cycleStart);
        TradeInventory(view,port)->SetNumberField(goods[k],stock);
    }
    Set(M(view,"district"),"shift",FMath::Max(asof,known*3));
}
}
