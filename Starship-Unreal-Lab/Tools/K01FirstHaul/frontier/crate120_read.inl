// ZG-DESK-120. One reading of a crate. The label, the strip in front of it and the list on the desk take their words from here.
// Derived from the crates that stand in the hold and from the ledger. Nothing is saved, no rule of the game is changed.
namespace WFCrate
{
FString Owner(const FWayfarerCase& Box)
{
    return Box.Role==TEXT("contract")?TEXT("委托"):Box.Role==TEXT("trade")?TEXT("自营"):TEXT("");
}
namespace
{
// The hold as the ledger has it now. Until the truck has been, sold and delivered crates still stand in the bays.
struct FBook
{
    const FWayfarerCargo& Hold;const Map& D;
    TArray<FWayfarerBay> Next;TMap<FString,FString> Said;
    FBook(const FWayfarerCargo& InHold,const Map& InData):Hold(InHold),D(InData)
    {
        if(!Hold.Busy()||!Hold.TransferOutbound())return;
        const auto Ship=WFVessel::Current(D);
        if(const auto* Frame=WFVessel::Find(S(Ship,"model"),I(Ship,"definition"),false))
            FWayfarerCargo::TryPlan(D,*Frame,WFEconomy::Capacity(M(D,"economy")),Next);
    }
    // As many crates of a lot as the ledger no longer has. First the ones whose place will be empty: those are the ones the truck takes.
    bool Leaving(int32 Bay,int32 Case) const
    {
        if(!Next.IsValidIndex(Bay)||Hold.PendingOutboundAt(Bay)<=0)return false;
        const auto& Now=Hold.Visible[Bay].Cases;const auto& Then=Next[Bay].Cases;const auto& Box=Now[Case];
        const auto Lot=[&](const FWayfarerCase& X){return X.Role==Box.Role&&X.Good==Box.Good&&X.ContentName==Box.ContentName;};
        const auto Kept=[&](const FWayfarerCase& X){return Then.ContainsByPredicate([&](const FWayfarerCase& Y){return Lot(Y)&&Y.Position.Equals(X.Position,.01f);});};
        const bool Stays=Kept(Box);int32 Go=0;
        for(const auto& Y:Then)if(Lot(Y))Go-=Y.Units;
        for(int32 K=0;K<Now.Num();++K)if(Lot(Now[K])&&!(Kept(Now[K])==Stays?K<Case:Stays))Go+=Now[K].Units;
        return Go>0;
    }
    // Own goods ask the counter itself, so nothing is promised here that it would refuse.
    FString Counter(const FString& Good) const
    {
        const FString Dock=S(M(D,"flight"),"dock");
        if(Dock.IsEmpty())return TEXT("可自行出售");
        if(!WFEconomy::CanTrade(M(D,"economy"),Dock,Good,false))return TEXT("本港不收");
        const auto Offer=WFEconomy::Quote(D,Good,1,false);
        if(B(Offer,"ok"))return Hold.Busy()?TEXT("搬运车归位后可出售"):TEXT("本港收购");
        // Its shelf is full, or in its own first sentence whatever else holds it back.
        const FString Why=S(Offer,"message");FString First;
        return Why.Contains(TEXT("仓"))?FString(TEXT("本港仓满")):Why.Split(TEXT("。"),&First,nullptr)?First:Why;
    }
    FString Terms(int32 Bay,int32 Case)
    {
        if(Leaving(Bay,Case))return TEXT("等待卸货");
        const auto& Box=Hold.Visible[Bay].Cases[Case];
        if(Box.Role==TEXT("trade"))
        {
            if(!Said.Contains(Box.Good))Said.Add(Box.Good,Counter(Box.Good));
            return Said[Box.Good];
        }
        const FString To=S(D,"destination");
        return To.IsEmpty()?FString(TEXT("不能出售")):To==S(M(D,"flight"),"dock")?FString(TEXT("在本港交货，不能出售")):
            TEXT("送往")+WFEconomy::PortName(To)+TEXT("，不能出售");
    }
    Map Crate(int32 Bay,int32 Case)
    {
        const auto& Box=Hold.Visible[Bay].Cases[Case];
        return Make({{"bay",Bay+1},{"client",Box.Role==TEXT("contract")},{"owner",Owner(Box)},
            {"name",WFCargoLabels::Describe(Box).Name},{"units",Box.Units},{"terms",Terms(Bay,Case)}});
    }
};
}
// Empty when no crate stands there.
Map Read(const FWayfarerCargo& Hold,int32 Bay,int32 Case,const Map& D)
{
    if(!D||!Hold.BayVisible.IsValidIndex(Bay)||!Hold.BayVisible[Bay]||!Hold.Visible[Bay].Cases.IsValidIndex(Case))return nullptr;
    return FBook(Hold,D).Crate(Bay,Case);
}
// Every crate in the hold through the same reading, one row for each owner and what may be done with it.
TArray<Map> Manifest(const FWayfarerCargo& Hold,const Map& D)
{
    TArray<Map> Rows;if(!D)return Rows;
    FBook Book(Hold,D);
    for(int32 Bay=0;Bay<Hold.Visible.Num();++Bay)
        for(int32 Case=0;Hold.BayVisible[Bay]&&Case<Hold.Visible[Bay].Cases.Num();++Case)
        {
            const auto Crate=Book.Crate(Bay,Case);
            int32 At=Rows.IndexOfByPredicate([&](const Map& R){return S(R,"owner")==S(Crate,"owner")&&S(R,"terms")==S(Crate,"terms");});
            if(At==INDEX_NONE)
                At=Rows.Add(Make({{"client",B(Crate,"client")},{"owner",S(Crate,"owner")},{"terms",S(Crate,"terms")},{"units",0},{"lots",Array()}}));
            const auto Lots=A(Rows[At],"lots");
            const auto Last=Lots.Num()?Lots.Last()->AsObject():Map();
            Set(Rows[At],"units",I(Rows[At],"units")+I(Crate,"units"));
            if(Last&&I(Last,"bay")==Bay+1&&S(Last,"name")==S(Crate,"name"))Set(Last,"units",I(Last,"units")+I(Crate,"units"));
            else Add(Rows[At],"lots",Make({{"bay",Bay+1},{"name",S(Crate,"name")},{"units",I(Crate,"units")}}));
        }
    return Rows;
}
// The same row in print: 02  常温医疗包 4 U、药品 4 U. One line for each bay.
FString Lots(const Map& Row)
{
    FString Out;int32 Bay=0;
    for(const auto& Lot:A(Row,"lots"))
    {
        const auto L=Lot->AsObject();
        Out+=I(L,"bay")==Bay?FString(TEXT("、")):FString::Printf(TEXT("%s%02d  "),Bay?TEXT("\n"):TEXT(""),I(L,"bay"));
        Bay=I(L,"bay");Out+=FString::Printf(TEXT("%s %d U"),*S(L,"name"),I(L,"units"));
    }
    return Out;
}
// The crate in the line of sight, bay*100+crate, in the hold's own centimetres. Near comes in as the reach and leaves as the distance.
int32 Struck(const FWayfarerCargo& Hold,const FVector& Eye,const FVector& Way,double& Near)
{
    int32 Best=INDEX_NONE;const FVector End=Eye+Way*Near;double First=1.;
    for(int32 Bay=0;Bay<Hold.Visible.Num()&&Bay<Hold.Homes.Num();++Bay)
        for(int32 Case=0;Hold.BayVisible[Bay]&&Case<Hold.Visible[Bay].Cases.Num();++Case)
        {
            // Neighbours meet halfway across the gap between them, or the reading would blink at every joint.
            const auto& Box=Hold.Visible[Bay].Cases[Case];
            const FVector3f At=Hold.Homes[Bay]+Box.Position;
            const FVector Middle(At.Z*100.,At.X*100.,At.Y*100.+Box.Size.Y*50.),Half(Box.Size.Z*50.+1.3,Box.Size.X*50.+1.8,Box.Size.Y*50.+1.8);
            FVector Point,Normal;float When=1.f;
            if(FMath::LineExtentBoxIntersection(FBox::BuildAABB(Middle,Half),Eye,End,FVector::ZeroVector,Point,Normal,When)&&When<First)
            {
                First=When;Best=Bay*100+Case;
            }
        }
    Near*=First;
    return Best;
}
}
