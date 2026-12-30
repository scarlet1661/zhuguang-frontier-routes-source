#ifndef ZG_FLEET_123
#define ZG_FLEET_123
// Several idle ships of one company. Each keeps its own plan, money, crew and goods. The shelves and berths of the ports stay
// shared: all ships land first, the plants run once, then the ships load in the order in which they lined up.
namespace ZGFleet123 {
using namespace ZGCharter;
constexpr int Most=8;                           // the hired shuttle and seven own ships
constexpr int InLine=NoShip+1;                  // one more reason not to sail: another company ship has first call
constexpr int Personal[Lanes]={8,4,8,8,12};     // what the pilot's own order on this road brings to the port
struct Fleet {
    int Count=0,Me=0;                           // Me: the ship that a page or a forecast is about
    Book Ship[Most];
    int Place[Most]={};                         // in the line, 0 outside it
    Book& me(){return Ship[Me];}
    const Book& me()const{return Ship[Me];}
};
inline int shelf(const Book& b){return Roads[b.Plan.Lane].From;}
inline int dock(const Book& b){return Roads[b.Plan.Lane].To;}
inline bool ready(const Book& b){return b.Active&&b.Mode==Home&&!b.Stop&&b.Run<b.Plan.Runs;}
// A ship lines up when it is home and may sail. Whoever stands there already stays in front.
inline void line(Fleet& f){
    int last=0;
    for(int i=0;i<f.Count;++i){
        if(!ready(f.Ship[i]))f.Place[i]=0;
        last=larger(last,f.Place[i]);
    }
    for(int i=0;i<f.Count;++i)if(!f.Place[i]&&ready(f.Ship[i]))f.Place[i]=++last;
}
// The next in line behind this place, or -1.
inline int next(const Fleet& f,int place){
    int found=-1;
    for(int i=0;i<f.Count;++i)if(f.Place[i]>place&&(found<0||f.Place[i]<f.Place[found]))found=i;
    return found;
}
// The same fleet after an order for the ship in question. A newly signed plan lines up again.
inline Fleet with(Fleet f,const Book& b,bool anew=false){
    f.me()=b;
    if(anew)f.Place[f.Me]=0;
    line(f);
    return f;
}
// While another company ship has goods on the way to this port, one lot of berths there is left to the pilot's own order.
inline int spared(const State& x,const Fleet& f,int i){
    const int to=dock(f.Ship[i]);
    int company=0,others=0;
    for(int k=0;k<f.Count;++k)if(dock(f.Ship[k])==to){
        const int n=reserved(f.Ship[k]);
        company+=n;
        if(k!=i)others+=n;
    }
    return others?larger(0,Personal[f.Ship[i].Plan.Lane]-(x.Held[to]-company)):0;
}
// Berths that this ship still misses at its port.
inline int berths(const State& x,const Fleet& f,int i){
    const auto& b=f.Ship[i];
    return b.Pledged?0:larger(0,b.Plan.Units+spared(x,f,i)-space(x,dock(b)));
}
// The signed terms of one ship, whoever else is waiting.
inline int terms(const State& x,const Fleet& f,int i){
    const int code=quote(x,f.Ship[i]).ReasonCode;
    return code==Clear&&berths(x,f,i)?Filled:code;
}
// Scarce or Filled if this ship would sail with just the missing goods or just the missing berths. They are kept for it.
inline int lacks(State x,const Fleet& f,int i){
    const auto& b=f.Ship[i];
    const int code=ready(b)?terms(x,f,i):Clear;
    if(code==Scarce)x.Qty[shelf(b)]+=b.Plan.Units-smaller(b.Stored,b.Plan.Units)-usable(x,b.Plan.Lane);
    else if(code==Filled){
        const int n=berths(x,f,i),used=smaller(n,x.Qty[dock(b)]);
        x.Qty[dock(b)]-=used;x.Held[dock(b)]-=n-used;
    }else return Clear;
    return quote(x,b).ReasonCode==Clear?code:Clear;
}
// The ship that may load or unload before this one, or -1.
inline int ahead(const State& x,const Fleet& f,int i,bool goods,bool berth){
    const auto& b=f.Ship[i];
    for(int k=next(f,0);k>=0&&k!=i;k=next(f,f.Place[k])){
        const int lack=lacks(x,f,k);
        if((goods&&lack==Scarce&&shelf(f.Ship[k])==shelf(b))||(berth&&lack==Filled&&dock(f.Ship[k])==dock(b)))return k;
    }
    return -1;
}
inline int ahead(const State& x,const Fleet& f,int i){
    const auto& b=f.Ship[i];
    return ready(b)?ahead(x,f,i,b.Stored<b.Plan.Units,!b.Pledged):-1;
}
// Why it does not sail now. Its own terms come first, a shortage names the ship in front.
inline int why(const State& x,const Fleet& f,int i){
    const int code=terms(x,f,i);
    return (code==Clear||code==Scarce||code==Filled)&&ahead(x,f,i)>=0?InLine:code;
}
// The quote for other terms than the signed ones. Goods in store belong to the signed line.
inline Estimate offered(const State& x,Book b,const Terms& p,bool own){
    if(!b.Active){b.Run=0;b.Stop=0;}
    if(p.Lane!=b.Plan.Lane)b.Stored=b.Basis=b.Pledged=0;
    b.Plan=p;b.Own=own;
    return quote(x,b);
}
// An order that the ship's own terms allow may still take what another one has first call on. x and f as the order leaves them.
inline int taken(const State& x,const Fleet& f,int op){
    const auto& b=f.me();
    if(op==Expand){
        for(int k=0;k<f.Count;++k)if(k!=f.Me&&(f.Ship[k].Built&(1<<origin(b.Plan.Lane))))return NoInvestment;
    }else if(op==BuyLot){
        if(ahead(x,f,f.Me,true,false)>=0)return InLine;
    }else if(op==Contract){
        if(ahead(x,f,f.Me,false,true)>=0)return InLine;
        if(space(x,dock(b))<spared(x,f,f.Me))return Filled;
    }
    return Clear;
}
// All ships in one book, for the checks that concern the company as a whole.
inline Book whole(const Fleet& f){
    Book all;
    for(int i=0;i<f.Count;++i){
        const auto& b=f.Ship[i];
        all.Built|=b.Built;all.Extra+=b.Extra;
        all.Net+=b.Net;all.Pay+=b.Pay;all.Turnover+=b.Turnover;all.Shipped+=b.Shipped;
        all.Float+=b.Float;all.Basis+=b.Basis;
        if(b.Mode==InTransit){all.Mode=InTransit;all.Bought+=b.Bought;all.Wages+=b.Wages;}
    }
    return all;
}
// The signed rules do every single move. They are only called apart, so that no ship depends on its number.
inline bool berth(State& x,Book& b){
    Activity none;
    const int plants=b.Built,stop=b.Stop,due=b.Pledged;
    b.Built=0;b.Stop=1;
    const bool sound=step(x,none,b);
    b.Built=plants;b.Stop=stop||(due&&!b.Pledged);
    return sound;
}
inline bool sail(State& x,Book& b){
    Activity none;
    const int plants=b.Built;
    b.Built=0;
    const bool sound=step(x,none,b);
    b.Built=plants;
    return sound;
}
// What a page says before anyone has loaded: the ships in front sail first, as things stand now. front: the one it waits for, or -1.
inline int turn(State x,Fleet f,int i,int& front){
    const int now=why(x,f,i);
    front=now==InLine?ahead(x,f,i):-1;
    if(now!=Clear)return now;
    for(int k=next(f,0);k>=0&&k!=i;){
        const int place=f.Place[k];
        if(why(x,f,k)==Clear&&sail(x,f.Ship[k])){
            f.Place[k]=0;
            if(why(x,f,i)!=Clear){front=k;return InLine;}
        }
        k=next(f,place);
    }
    return Clear;
}
inline bool step(State& x,Activity& a,Fleet& f){
    for(int i=0;i<f.Count;++i)if(!berth(x,f.Ship[i]))return false;
    line(f);
    // A plant belongs to the ship whose money built it, and there is one of each.
    for(int i=0;i<f.Count;++i)output(x,f.Ship[i],a);
    for(int k=next(f,0);k>=0;){
        const int place=f.Place[k];
        if(why(x,f,k)==Clear&&!sail(x,f.Ship[k]))return false;
        if(f.Ship[k].Mode==InTransit)f.Place[k]=0;
        k=next(f,place);
    }
    // Every claim stands once on the receiving shelf.
    int claims[ZGRegion::Count]={},plants=0;
    for(int i=0;i<f.Count;++i){
        const auto& b=f.Ship[i];
        if(!valid(b,x)||(plants&b.Built))return false;
        plants|=b.Built;claims[dock(b)]+=reserved(b);
    }
    for(int i=0;i<ZGRegion::Count;++i)if(claims[i]>x.Held[i])return false;
    return true;
}
}
#endif
