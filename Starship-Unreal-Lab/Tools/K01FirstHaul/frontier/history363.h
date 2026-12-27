// On-demand only. A delivered passage never owns a saved JSON row.
// No new fields are saved, and validation of the live book remains independent.
namespace ZGHistory363 {
struct Passage {
    int Start=0,End=0,Line=0,Units=0,Cost=0,Sales=0,Payroll=0,Hire=0,FromStock=0,Locked=0;
    int profit()const{return Sales-Cost-Payroll-Hire;}
};
struct Totals {
    int64 WalletIn=0,WalletOut=0;
    int Goods=0,Sales=0,Payroll=0,Hire=0,Lease=0,Plant=0,Liquidation=0,Units=0,Count=0;
    int profit()const{return Sales-Goods-Payroll-Hire-Lease-Plant+Liquidation;}
    void add(const Passage& row){
        ++Count;Units+=row.Units;Goods+=row.Cost;Sales+=row.Sales;
        Payroll+=row.Payroll;Hire+=row.Hire;
    }
    void book(int op,int delta,int change){
        if(op==ZGCharter::Rent)Lease-=change;
        if(op==ZGCharter::Expand)Plant-=change;
        if(op==ZGCharter::ClearLot)Liquidation+=change;
        if(delta<0)WalletIn-=int64(delta);
        if(delta>0)WalletOut+=delta;
    }
};
struct Route {
    int Lane=0,Issue=0,At=0,Line=0,Loss=0;
    Totals Sum;
    TArray<Passage> Trips;
    void alert(int code,int at,int line,int loss=0){
        if(Issue)return;
        Issue=code;At=at;Line=line;Loss=loss;
    }
};
struct Vessel {
    FString Id;
    Totals Sum;
    TArray<Route> Routes;
    Route& route(int lane){
        for(auto& r:Routes)if(r.Lane==lane)return r;
        auto& r=Routes.AddDefaulted_GetRef();r.Lane=lane;return r;
    }
};
struct Archive {
    WFData::Map Source;
    TArray<Vessel> Ships;
    Totals All;
    Vessel& vessel(const FString& id){
        for(auto& v:Ships)if(v.Id==id)return v;
        auto& v=Ships.AddDefaulted_GetRef();v.Id=id;return v;
    }
    void order(const FString& target,int lane,int op,int delta,int change,int at,int line){
        auto& v=vessel(target);auto& r=v.route(lane);
        All.book(op,delta,change);v.Sum.book(op,delta,change);r.Sum.book(op,delta,change);
        if(op==ZGCharter::ClearLot&&change<0)r.alert(-1,at,line,-change);
    }
    void shift(const FString& target,const ZGCharter::Book& b,int at,int line,int from,int rate,int why){
        if(!b.Active)return;
        if(why>0)vessel(target).route(b.Plan.Lane).alert(why,at,line);
        if(at!=b.Delivered)return;
        auto& v=vessel(target);auto& r=v.route(b.Source);
        const int lease=b.Own?0:29;
        const Passage p{b.Depart,at,line,b.Freight,b.Bought,b.Sold,b.Wages-lease,lease,from,rate};
        r.Trips.Add(p);r.Sum.add(p);v.Sum.add(p);All.add(p);
        if(p.profit()<0)r.alert(-2,at,line,-p.profit());
    }
    bool reconciled(const ZGCharter::Book& b)const{
        const bool moving=b.Mode==ZGCharter::InTransit;
        return All.profit()==b.Net&&All.Sales==b.Turnover&&All.Units==b.Shipped&&
            All.Payroll+All.Hire+(moving?b.Wages:0)==b.Pay&&
            All.WalletIn-All.WalletOut+All.profit()==int64(b.Float)+b.Basis+(moving?b.Bought+b.Wages:0);
    }
};
}
namespace WFEconomy {
bool Statement363(const WFData::Map& project,ZGHistory363::Archive& archive);
}
