// 115. What the whole load can bring at a far port, for a landing within the next two shifts. Marginal prices from the last
// bulletin, the public rules and the pilot's own papers. No live figure of that port goes in. A signed order never comes here.
Map Span115(const Map& E,const FString& port,const FString& good,int qty,double quality){
    using namespace ZGRegion;
    constexpr int Ahead=2;
    if(qty<1||!Has(E,"district")||port==Dispatch::location(E)||!CanTrade(E,port,good,false))return {};
    const auto book=M(E,"district"),wire=ReceivingWire408(E,book);
    const int now=I(book,"shift"),asof=I(wire,"asof"),bin=District::index(port,good);
    if(!Has(wire,"asof"))return {};
    const auto view=ProjectedMarket(E,port);
    const int seen=bin<0?I(M(view,"district"),"shift"):asof;
    const int told=TradeTotal(view,port,good,qty,false,quality);
    int low=told,high=told,fit=qty;
    State heard;
    const bool boat=Wants105::heard(E,Dispatch::location(E),heard)&&ZGRescue::wait(now)<=Ahead&&ZGRescue::stopped(heard);
    if(bin>=0){
        const auto item=M(wire,District::Stat[bin]);
        const auto own=Partner::read(E);
        const bool hired=Has(E,"charter")&&own.Active&&ZGCharter::legible(own.Plan);
        const int shifts=now-asof+Ahead,due=I(item,"qty")+I(item,"in"),held=FMath::Max(I(item,"due"),District::snapshot(E).Held[bin]);
        // Local ships fill a shelf up to its working stock and no further. The foundry, a hired ship and the supply boat can add.
        int top=bin==HubParts?due+held+4*(shifts+(own.Built&1)):FMath::Max(Target[bin],due+held);
        if(hired&&Roads[own.Plan.Lane].To==bin&&!own.Stop&&!own.Pledged&&own.Run<own.Plan.Runs)top+=own.Plan.Units;
        if(boat)top+=bin==MineParts?ZGRescue::Parts:bin==MineFood?ZGRescue::Food:0;
        // On the other side it gives what plants, meals, benches and ships can take at most.
        int bottom=due;
        for(int i=1;i<=shifts;++i)bottom-=bin==HubParts?3+4+6:Wants105::use(bin,asof+i);
        if(own.Built&(1<<Wants105::place(bin)))bottom-=Wants105::Lot[bin];
        if(hired&&Roads[own.Plan.Lane].From==bin)bottom-=2*own.Plan.Units;
        const int missed=I(M(wire,"low"),District::Err[Wants105::place(bin)]);
        const auto sum=[&](int stock,int hungry){
            State x;for(int& n:x.Short)n=hungry;
            int total=0;for(int j=0;j<qty;++j)total+=offer(x,bin,stock+j,false);
            return total;
        };
        low=FMath::Min(low,sum(FMath::Min(top,Limit[bin]-qty),0));
        high=FMath::Max(high,sum(FMath::Max(0,bottom),bottom>0?missed:FMath::Min(6,missed+shifts)));
        fit=FMath::Clamp(Limit[bin]-top,0,qty);
    }else if(Far115::shelf(E,port,good)){
        // The feeder and the supply boat draw on Farwatch unannounced.
        const int drawn=port!=TEXT("relay")?0:(good==TEXT("parts")?0:2)+(!boat?0:good==TEXT("parts")?ZGRescue::Parts:good==TEXT("food")?ZGRescue::Food:0);
        const auto shelf=TradeInventory(view,port);
        int turn=I(M(view,"district"),"shift")/3,stock=Stock(view,port,good);
        for(;;){
            low=FMath::Min(low,TradeTotal(view,port,good,qty,false,quality));
            shelf->SetNumberField(good,FMath::Max(0,stock-drawn));
            high=FMath::Max(high,TradeTotal(view,port,good,qty,false,quality));
            if(turn>=(now+Ahead)/3)break;
            if(port==TEXT("meadow"))Far115::aid(view,turn+1);
            shelf->SetNumberField(good,stock=Far115::turned(view,port,good,stock,++turn));
        }
    }else{
        // The greenhouse reports its two stores itself. What its next rotation makes of them is a public rule too.
        while(fit&&IntakeFull(view,port,good,fit))--fit;
        if(const int turn=now/3+1;turn*3<=now+Ahead){
            Set(M(view,"district"),"shift",turn*3);
            const int brought=Far115::aid(view,turn);
            Dispatch::turn(view,turn-1,true,brought,true);
            const int then=TradeTotal(view,port,good,qty,false,quality);
            low=FMath::Min(low,then);high=FMath::Max(high,then);
            while(fit&&IntakeFull(view,port,good,fit))--fit;
        }
    }
    return Make({{"asof",seen},{"told",told},{"low",low},{"high",high},{"fit",fit}});
}
