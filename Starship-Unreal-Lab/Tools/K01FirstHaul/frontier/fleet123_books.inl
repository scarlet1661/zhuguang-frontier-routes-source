// One journal per ship. The first is the company account of older saves, the ships that came later stand in its "others".
static TArray<Map> journals(const Map& E){
    TArray<Map> all;
    if(!Has(E,"charter"))return all;
    all.Add(M(E,"charter"));
    for(const auto& item:A(all[0],"others"))all.Add(item->AsObject());
    return all;
}
// The ship's own journal, or the next free one. A single plan that has ended hands its journal on, as it always did.
static int slot(const TArray<Map>& all,const FString& ship){
    for(int i=0;i<all.Num();++i)if(S(all[i],"target")==ship)return i;
    return all.Num()==1&&!I(M(all[0],"state"),"Active")?0:all.Num();
}
static ZGFleet123::Fleet fleet(const TArray<Map>& all){
    ZGFleet123::Fleet f;
    f.Count=FMath::Min(all.Num(),ZGFleet123::Most);
    for(int i=0;i<f.Count;++i){f.Ship[i]=book(all[i]);f.Place[i]=I(all[i],"place");}
    ZGFleet123::line(f);
    return f;
}
static ZGFleet123::Fleet fleet(const Map& E){return fleet(journals(E));}
// The same with this ship in question. Without a plan it stands at the end with an empty book.
static ZGFleet123::Fleet fleet(const Map& E,const FString& ship){
    const auto all=journals(E);
    auto f=fleet(all);
    f.Me=FMath::Min(slot(all,ship),ZGFleet123::Most-1);
    f.Count=FMath::Max(f.Count,f.Me+1);
    return f;
}
static bool legible(const ZGFleet123::Fleet& f){
    for(int i=0;i<f.Count;++i)if(!ZGCharter::legible(f.Ship[i].Plan))return false;
    return true;
}
static bool tick(const Map& E,ZGRegion::State& x,ZGRegion::Activity& a){
    const auto all=journals(E);
    auto f=fleet(all);
    if(f.Count!=all.Num()||!legible(f)||!ZGFleet123::step(x,a,f))return false;
    for(int i=0;i<f.Count;++i){
        const auto& journal=all[i];const auto& b=f.Ship[i];
        if(b.Delivered==x.Shift){
            auto paid=A(journal,"paid");
            if(paid.Num()>=16)paid.RemoveAt(0);
            paid.Add(V(Make({{"target",Get(journal,"target")},{"model",Get(journal,"model")},
                {"off",b.Depart},{"at",x.Shift},{"lane",b.Source},{"units",b.Freight},{"cost",b.Bought},
                {"take",b.Sold},{"wage",b.Wages},{"net",b.Last},{"crew",b.Plan.Crew},
                {"from_bin",Get(journal,"issued")},{"pact",Get(journal,"rate")}})).Data);
            Set(journal,"paid",paid);
        }
        if(b.Depart==x.Shift){
            const auto prior=M(journal,"state");
            Set(journal,"issued",I(prior,"Stored")-b.Stored);
            Set(journal,"rate",I(prior,"Pledged")>0?b.Rate:0);
        }
        Set(journal,"state",write(b));
        if(f.Count>1)Set(journal,"place",f.Place[i]);
    }
    return true;
}
