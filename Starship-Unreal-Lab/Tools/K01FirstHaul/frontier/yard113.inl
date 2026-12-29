// 113. General freight for the ports that keep no yard book of their own. The two surface ports work through it at a
// station's pace, the outposts have about half the floor and half the pace. What still lies there follows from the
// deliveries in the ledger: nothing is stored, and no replay asks for it.
static bool outpost(const Map& E,const FString& order,const FString& dest){
    return Has(E,"district")&&In(dest,{"agri_surface","mine_surface","outer_hub","belt_mine","silent_relay"})&&
        In(order,{"relief","bulk","medical","cold_bulk","outer_supply","belt_supply","belt_ore"});
}
static FString pile(const FString& order){return order==TEXT("belt_ore")?FString(TEXT("works")):channel(order);}
static int lying(const Map& E,const FString& dest,const FString& line,int size,int pace){
    struct Lot {int Turn,Units;};
    TArray<Lot> lots;                                  // newest first
    const int now=I(M(E,"district"),"shift")/3,clear=(size+pace-1)/pace;
    const auto rows=A(E,"ledger");
    int turn=now,since=now;
    // Back to the last time when the floor was surely empty: no such lot for as long as a full floor takes to clear.
    for(int i=rows.Num()-1;i>=0&&since-turn<clear;--i){
        const auto row=rows[i]->AsObject();const auto kind=S(row,"kind");
        if(kind==TEXT("district_open"))break;
        if(kind==TEXT("district_shift"))turn=(I(row,"through")-I(row,"count"))/3;
        else if(kind==TEXT("contract")){
            const auto terms=M(row,"terms");const auto job=S(terms,"contract");
            if(S(terms,"destination")!=dest||!outpost(E,job,dest)||pile(job)!=line)continue;
            if(const auto* lot=WFCatalog::FindRevision(job,I(terms,"revision"))){lots.Add({turn,lot->Units()});since=turn;}
        }
    }
    int held=0;
    for(int i=lots.Num()-1;i>=0;--i){
        held=FMath::Min(size,held+lots[i].Units);
        held=FMath::Max(0,held-pace*((i?lots[i-1].Turn:now)-lots[i].Turn));
    }
    return held;
}
// Shifts until the lot fits, 0 when it fits now.
static int until(const Map& E,const FString& order,const FString& dest,int u){
    const bool heavy=pile(order)==TEXT("works"),small=In(dest,{"outer_hub","belt_mine","silent_relay"});
    const int size=small?(heavy?20:12):heavy?40:20,pace=small?(heavy?3:2):rate(pile(order));
    const int over=(outpost(E,order,dest)?lying(E,dest,pile(order),size,pace):quantity(E,dest,channel(order)))+u-size;
    return over<=0?0:(over+pace-1)/pace*3-I(M(E,"district"),"shift")%3;
}
