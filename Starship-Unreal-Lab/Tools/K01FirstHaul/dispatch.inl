// This unit lives inside WFEconomy. A FIRST operation upgrades a live ledger
// by one ordinary entry. Until then old saves replay their original rules.
// Contract stock is bonded, never an unlimited resale inventory. The greenhouse
// uses the actual trade store instead. A market turn is a change of port.
namespace Dispatch {
static int cycle(const Map& E){return I(M(E,"market"),"cycle");}
static FString location(const Map& E){return S(M(E,"market"),"last_port");}
static Map log(const Map& E){return M(E,"dispatch");}
static Map ticket(const Map& E){return M(log(E),"ticket");}
static Map watch(const Map& E){return M(log(E),"observe");}
static Map farm(const Map& E){return M(M(E,"stocks"),"meadow");}
static Map garden(const Map& E){return M(log(E),"nursery");}
static const char* bin[]={"water","food","medicine"};
static int shifts(const Map& E){
    if(!Has(E,"dispatch"))return 1;
    const auto r=watch(E);
    return FMath::Min(I(r,"water"),FMath::Min(I(r,"food"),I(r,"medicine")));
}
static int held(const Map& E){
    const auto t=ticket(E);
    return S(t,"dest")==TEXT("relay") && S(t,"order")==TEXT("relief")?4:0;
}
static bool supports(const FString& route,const FString& dest){
    return In(dest,{"haven","relay","meadow"}) &&
        In(route,{"relief","greenhouse","meadow_return","bulk","medical","precision","cold_bulk","industrial_bulk"});
}
static bool start(const Map& E){
    if(Has(E,"dispatch")||!Has(E,"market")||!Has(E,"frontier"))return false;
    const int turn=cycle(E);
    auto open=Make({{"kind","port_watch"},{"rules",1},{"delta",0},{"cycle",turn},{"origin",location(E)}});
    auto book=Make({{"opened",turn},{"observe",Make({{"water",1},{"food",1},{"medicine",1},
       {"complete",0},{"short",0},{"own",0},{"feeder",0},{"lastShip",-1},{"consumed",0}})},
       {"nursery",Make({{"harvest",0},{"sparesUsed",0},{"lost",0},{"originFood",I(farm(E),"food")},
                        {"originParts",I(farm(E),"parts")},{"customer",0},{"crop",0},{"assist",0},
                        {"trade",0},{"handoff",0},{"reserve",0}})},{"yards",Make()},{"ticket",Make()},{"last",Make()}});
    Set(E,"dispatch",book); Add(E,"ledger",open);return true;
}
static FString channel(const FString& order){
    if(order==TEXT("medical")||order==TEXT("cold_bulk"))return TEXT("chilled");
    if(order==TEXT("bulk")||order==TEXT("industrial_bulk"))return TEXT("works");
    if(order==TEXT("precision"))return TEXT("optical");
    if(order==TEXT("meadow_return"))return TEXT("harvest");
    return TEXT("outfit");
}
template<typename Line> static int rate(const Line& line){
    return line==TEXT("works")?6:line==TEXT("chilled")?3:line==TEXT("optical")?2:4;
}
static int quantity(const Map& E,const FString& dest,const FString& line){
    return I(Child(M(log(E),"yards"),dest),TCHAR_TO_UTF8(*line));
}
static bool room(const Map& E,const FString& order,const FString& dest,int u){
    if(!supports(order,dest)||!Has(E,"dispatch"))return true;
    if(order==TEXT("greenhouse"))
        return I(farm(E),"parts")+u<=16+FMath::Max(0,Remaining(E)-2);
    if(order==TEXT("meadow_return"))return true;
    if(dest==TEXT("relay")&&order==TEXT("relief")){
        for(auto key:bin)if(I(watch(E),key)>2)return false;
        return true;
    }
    return quantity(E,dest,channel(order))+u<= (channel(order)==TEXT("works")?40:20);
}
static bool reserve(const Map& E,const Map& terms){
    if(!WFCatalog::ValidSnapshot(terms)||!Has(E,"dispatch")||ticket(E)->Values.Num())return false;
    const auto route=S(terms,"contract"),dest=S(terms,"destination");
    const auto* order=WFCatalog::FindRevision(route,I(terms,"revision"));
    if(!order || !supports(route,dest) || S(terms,"origin")!=location(E) || dest==location(E) ||
       !room(E,route,dest,order->Units()))return false;
    const auto id=S(terms,"instance");
    if(route==TEXT("greenhouse") && (dest!=TEXT("meadow") || S(M(E,"frontier"),"booked")!=id))return false;
    if(route==TEXT("meadow_return")&&S(WFRegion::Reservation(E),"id")!=id)return false;
    const auto T=Make({{"order",route},{"id",id},{"dest",dest},{"total",order->Units()},
        {"posted",0},{"signed",false},{"terms",Clone(terms)},{"opened",cycle(E)}});
    Set(log(E),"ticket",T);
    Add(E,"ledger",Make({{"kind","port_book"},{"id",id},{"cycle",cycle(E)},{"delta",0},{"terms",Clone(terms)}}));
    return true;
}
static bool sign(const Map& E,const Map& entry){
    const auto T=ticket(E);
    if(!T->Values.Num())return !Has(E,"dispatch") || !supports(S(entry,"order"),S(M(entry,"terms"),"destination")) ||
        WFFleet::Model(E)!=TEXT("kestrel_k01");
    if(!Equal(Get(T,"terms"),Get(entry,"terms"))||S(T,"id")!=S(entry,"id")||
        S(T,"dest")!=location(E)||B(T,"signed"))return false;
    Set(T,"signed",true);return true;
}
static void charge(const Map& r,const char* k,int delta){Set(r,k,I(r,k)+delta);}
static int span(int before,int after,int begin,int end){
    return FMath::Max(0,FMath::Min(after,end)-FMath::Max(before,begin));
}
static bool receive(const Map& E,const FString& id,int cumulative){
    const auto T=ticket(E);
    const int was=I(T,"posted"),qty=cumulative-was;
    if(!B(T,"signed")||id!=S(T,"id")||S(T,"dest")!=location(E)||qty<=0||
        cumulative>I(T,"total") || cumulative%4 || qty>8)return false;
    const auto order=S(T,"order"),port=S(T,"dest");
    // A returned pallet can contain more than one 4 U order line.
    auto row=Make({{"kind","port_rack"},{"id",id},{"order",order},{"port",port},{"source","ship"},
        {"cycle",cycle(E)},{"from",was},{"to",cumulative},{"delta",0}});
    if(port==TEXT("relay")&&order==TEXT("relief")){
        auto r=watch(E);
        for(int i=0;i<3;i++){
            const int piece=span(was,cumulative,i*4,i*4+4);
            if(I(r,bin[i])+piece>6)return false;
            charge(r,bin[i],piece);Set(row,bin[i],piece);
        }
        charge(r,"own",qty); Set(row,"receiver","watch");
        Set(r,"lastOrder",id);
    }else if(order==TEXT("greenhouse")){
        // Six installation units + two replaceable part sets. Any previous
        // contribution to the repair becomes extra stock, not double credit.
        if(S(M(E,"frontier"),"booked")!=id||port!=TEXT("meadow"))return false;
        int used=FMath::Min(qty,Remaining(E));
        Supply(E,used);
        const int spare=qty-used+span(I(M(E,"frontier"),"delivered")-used,I(M(E,"frontier"),"delivered"),6,8);
        charge(farm(E),"parts",spare);charge(garden(E),"handoff",qty);
        Set(row,"installed",qty-spare);Set(row,"spare",spare);Set(row,"receiver","house3");
    }else{
        const auto route=channel(order);
        auto yard=M(log(E),"yards");
        auto binMap=Child(yard,port);
        charge(binMap,TCHAR_TO_UTF8(*route),qty);
        yard->SetObjectField(port,binMap);
        Set(row,"receiver",route);
    }
    Set(T,"posted",cumulative);
    if(cumulative==I(T,"total")){
        Set(log(E),"last",T); Set(log(E),"ticket",Make());
    }
    Add(E,"ledger",row);
    return true;
}
// Digest the named inter-port service on its own market turn. Automatic aid
// for house 3 remains a separate contribution with no player receipt.
static void turn(const Map& E,int previous,bool farmWasOpen,int aid){
    const auto r=watch(E),g=garden(E),s=farm(E);
    const int n=cycle(E);
    if(Has(E,"dispatch")&&previous+1==n){
        if(shifts(E)>0){
            for(auto key:bin)charge(r,key,-1);
            charge(r,"complete",1);charge(r,"consumed",3);
        }else charge(r,"short",1);
        // An interport resupply does not draw on a capacity promised to
        // the pilot. Dock service supply is sealed and is not market stock.
        int local=0;
        if(n%3==0&&shifts(E)<=1){
            local=2;
            for(auto key:bin)local=FMath::Min(local,6-I(r,key)-held(E));
            if(local>0){
                for(auto key:bin)charge(r,key,local);
                charge(r,"feeder",local*3);Set(r,"lastShip",n);
            }
        }
        Set(r,"shuttle",local*3);
        for(auto& named:M(log(E),"yards")->Values){
            auto store=named.Value->AsObject();
            for(auto& pair:store->Values)
                pair.Value=V(FMath::Max(0,int32(pair.Value->AsNumber())-rate(pair.Key))).Data;
        }
        const bool ready=S(M(E,"frontier"),"phase")==TEXT("recovered");
        if(aid>0){
            charge(g,"assist",aid);
            charge(s,"parts",span(8-aid,8,6,8));
        }
        // The storm shutters are closed during the first repair. The old
        // local stock feeds the crew, without a phantom +8 every visit.
        const int eaten=FMath::Min(I(s,"food"),ready?2:6);
        charge(s,"food",-eaten);charge(g,"customer",eaten);
        Set(g,"crop",0);
        if(!ready)return;
        if(!farmWasOpen)Set(g,"first",n);
        const int available=FMath::Max(0,30-I(s,"food"));
        // A greenhouse run consumes a serviced filter, yields up to ten
        // units of food and needs enough clearance for one tote.
        int output=available<4?0:FMath::Min(10,available);
        if(!I(s,"parts"))output=0;
        if(output){
            charge(s,"parts",-1);charge(g,"sparesUsed",1);
            charge(s,"food",output);charge(g,"harvest",output);
            Set(g,"crop",output);
        }else charge(g,"lost",1);
    }
}
}

bool ReserveFreight(const Map& E,const Map& T){
    using namespace Dispatch;
    if(!Has(E,"frontier") || WFFleet::Model(E)!=TEXT("kestrel_k01") ||
        !supports(S(T,"contract"), S(T,"destination")))return true;
    if(!Has(E,"dispatch")&&!start(E))return false;
    return reserve(E,T);
}
FString IntakeReason(const Map& E,const FString& order,const FString& port,int units){
    if(WFFleet::Model(E)!=TEXT("kestrel_k01") || Dispatch::room(E,order,port,units))return {};
    if(order==TEXT("relief")&&port==TEXT("relay"))
    {
        const auto stores=Dispatch::watch(E);
        if(Dispatch::shifts(E)>2)
            return FString::Printf(TEXT("远望站的补给够用 %d 班，暂不收整批。"),Dispatch::shifts(E));
        if(I(stores,"water")>2)return TEXT("远望站的水仓放不下整批饮用水。");
        if(I(stores,"food")>2)return TEXT("远望站的食品仓放不下整批口粮。");
        return TEXT("远望站的药品柜放不下整批药品。");
    }
    return PortName(port)+TEXT("的接货位不足，等用掉一批再来。");
}
int DueFreight(const Map& D){
    const auto T=Dispatch::ticket(M(D,"economy"));
    return B(T,"signed")?I(T,"total")-I(T,"posted"):0;
}
bool PostFreight(const Map& D,int count){
    const auto E=M(D,"economy");
    if(S(D,"stage")!=TEXT("settled") || S(M(D,"flight"),"dock")!=Dispatch::location(E))return false;
    return Dispatch::receive(E,S(M(D,"receipt"),"id"),count);
}
bool ManifestIntact(const Map& D,const Map& actual,const Map& model){
    if(Has(actual,"dispatch")!=Has(model,"dispatch"))return false;
    if(!Has(actual,"dispatch"))return true;
    if(!Equal(Get(actual,"dispatch"),Get(model,"dispatch")))return false;
    const auto T=Dispatch::ticket(model);
    if(T->Values.Num()){
        if(!Equal(Get(T,"terms"),Get(D,"contract_terms"))||S(T,"order")!=S(D,"order_key")||
            S(D,"stage")==TEXT("available")||B(T,"signed")!=(S(D,"stage")==TEXT("settled")))return false;
        if(B(T,"signed")&&(S(T,"dest")!=S(M(D,"flight"),"dock")||S(T,"id")!=S(M(D,"receipt"),"id")))return false;
    }else if(WFFleet::Model(actual)==TEXT("kestrel_k01") &&
             !In(S(D,"stage"),{"available","settled"}) &&
             Dispatch::supports(S(D,"order_key"),S(M(D,"contract_terms"),"destination")))return false;
    return true;
}
static bool IntakeFull(const Map& E,const FString& port,const FString& good,int units){
    if(!Has(E,"dispatch")||port!=TEXT("meadow")||!In(good,{"food","parts"}))return false;
    int room=good==TEXT("food")?30:16;
    if(good==TEXT("parts")){
        // The permanent first-repair id is an attribution, not a hold on stock.
        // Of the eight original units only six leave the warehouse on fitting.
        const auto t=Dispatch::ticket(E);
        const int inbound=S(t,"order")==TEXT("greenhouse")?I(t,"total")-I(t,"posted"):0;
        room+=FMath::Max(0,WFEconomy::Remaining(E)-2)-inbound;
    }
    return units>room-Count(Dispatch::farm(E),good);
}
static void NurseryTrade(const Map& E,const Map& stock,const FString& Port,const FString& Good,int Qty,bool Buying){
    if(Port!=TEXT("meadow"))return;
    if(Good==TEXT("parts")&&!Buying){
        const int Used=FMath::Min(Qty,Unreserved(E));
        int held=0;
        if(Has(E,"dispatch")){
            const int before=8-Remaining(E);
            held=Dispatch::span(before,before+Used,6,8);
            Dispatch::charge(Dispatch::garden(E),"trade",Qty);
        }
        stock->SetNumberField(Good,Count(stock,Good)-Used+held);
        Supply(E,Used);
    }
    if(Has(E,"dispatch") && Good==TEXT("food"))Dispatch::charge(Dispatch::garden(E),"reserve",Buying?Qty:-Qty);
}
// Compact player-facing line, computed from the current state on the choices
// and handover pages. No look-ahead into quotes from future market ticks.
FString PortWatch(const Map& D,const FString& order,const FString& dest,bool settled){
    const auto E=M(D,"economy");
    const auto Bins=Dispatch::watch(E);
    const auto G=Dispatch::garden(E);
    const auto T=Dispatch::ticket(E);
    const auto R=Dispatch::farm(E);
    const auto& site=dest;
    if(settled&&B(T,"signed")&&S(T,"order")==order){
        return FString::Printf(TEXT("%s已签收，实收入库 %d / %d U。"),
            *PortName(site),I(T,"posted"),I(T,"total"));
    }
    if(order==TEXT("relief")&&site==TEXT("relay")){
        const int turns=Dispatch::shifts(E);
        if(settled && S(M(Dispatch::log(E),"last"),"id")==S(M(D,"receipt"),"id"))
            return FString::Printf(TEXT("本船交清三批补给，观测组现可值 %d 班。"),turns);
        if(turns>2)return FString::Printf(TEXT("远望站已备 %d 班物资，暂缓接货。"),turns);
        return FString::Printf(TEXT("远望只余 %d 班物资。净水、食品和药包各 4 U。"),turns);
    }
    if(order==TEXT("greenhouse") || order==TEXT("meadow_return")){
        if(Remaining(E)>0)return FString::Printf(TEXT("麦穗三号温室还缺 %d U 泵件。"),Remaining(E));
        if(S(M(E,"frontier"),"phase")==TEXT("restoring"))
            return TEXT("泵件已进三号温室，工人正在接管路。");
        if(I(R,"food")>=26)return TEXT("收成仓快满了，运走食品才能多收一茬。");
        if(!I(R,"parts"))return FString::Printf(TEXT("收成余 %d U，温室下一茬缺工程配件。"),I(R,"food"));
        if(I(G,"crop")>0)return FString::Printf(TEXT("三号温室本轮收成 %d U，食品在库 %d U。"),I(G,"crop"),I(R,"food"));
        return FString::Printf(TEXT("麦穗站食品在库 %d U。"),I(R,"food"));
    }
    return {};
}
