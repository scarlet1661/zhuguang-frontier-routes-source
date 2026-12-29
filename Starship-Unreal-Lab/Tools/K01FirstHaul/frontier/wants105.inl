// What a pilot can know about the three ports' wants, and nothing beyond it.
// The bulletin goes out before each shift's departures. It is moved on by that one public shift. The present port and the
// pilot's own paper are read as they stand, no live figure of another port is. No price and no income is foretold.
// Read-only: a bulletin in a saved game keeps its form.
namespace Wants105 {
using namespace ZGRegion;
constexpr int Ahead=4;                          // departures looked at once the pilot's load is on the shelf
constexpr int Lot[ZGRegion::Count]={4,0,0,1,0,2,1,0};     // what one lot of the port's plant takes from this bin
static int place(int bin){return bin<=HubFood?Hub:bin<=FarmFood?Farm:Mine;}
static int inward(int bin){
    for(int k=0;k<Lanes;++k)if(Roads[k].To==bin)return k;
    return -1;
}
static int use(int bin,int shift){
    return Lot[bin]+(bin==HubFood||bin==MineFood?appetite(place(bin),shift):0);
}
// Production sees storage after inbound delivery, meals and workshop withdrawals.
static bool full(State x,int bin){
    Activity a;
    ++x.Shift;
    land(x,a);
    consume(x,a);
    return space(x,bin)<(bin==MineOre?6:4);
}
static bool heard(const Map& E,const FString& here,State& x){
    const auto book=M(E,"district"),wire=M(book,"wire");
    if(I(book,"rules")!=1||!Has(wire,"asof"))return false;
    const auto now=District::snapshot(E);
    x=State();x.Shift=I(wire,"asof");
    int ship=0;
    for(int i=0;i<ZGRegion::Count;++i){
        const auto item=M(wire,District::Stat[i]);
        x.Qty[i]=I(item,"qty");x.Held[i]=I(item,"due");
        if(!I(item,"in"))continue;
        if(ship==Ships||inward(i)<0)return false;
        x.Moving[ship++]={inward(i),I(item,"in")};
    }
    for(int i=0;i<Ports;++i)x.Short[i]=I(M(wire,"low"),District::Err[i]);
    if(x.Shift<now.Shift){
        Activity a;
        if(!advance(x,now.Shift,a))return false;
        if(Has(E,"charter")){
            // The pilot's own chartered ship moves after the others.
            auto own=Partner::read(E);
            if(own.Source<0||own.Source>=Lanes||!ZGCharter::legible(own.Plan))return false;
            const auto leg=Roads[own.Source];
            if(own.Delivered==now.Shift)x.Qty[leg.To]+=own.Freight;
            ZGCharter::output(x,own,a);
            if(own.Depart==now.Shift)x.Qty[leg.From]-=own.Freight-I(M(E,"charter"),"issued");
        }
    }
    for(int i=0;i<ZGRegion::Count;++i){
        x.Held[i]=now.Held[i];
        if(here==Key(District::Site[i]))x.Qty[i]=now.Qty[i];
    }
    return x.Shift==now.Shift&&sound(x);
}
static bool chartered(const ZGCharter::Book& own,int bin){
    return own.Mode==ZGCharter::InTransit&&ZGCharter::legible(own.Plan)&&Roads[own.Plan.Lane].To==bin;
}
// Whole shifts without a gap, with what is on its way. A chartered ship unloads after the meal.
static int lasts(const State& x,int bin,const ZGCharter::Book& own){
    int have=x.Qty[bin]+inbound(x,bin),n=0;
    for(;n<99;++n){
        const int shift=x.Shift+1+n;
        have-=use(bin,shift);
        if(have<0)break;
        if(chartered(own,bin)&&own.Until==shift)have+=own.Plan.Units;
    }
    return n;
}
// Units less for this bin at the first departure that the pilot's load changes. The same shifts without the load and with it.
// A flight between two of the three ports takes less than a shift: a load from elsewhere counts from the next one.
static int spared(const State& now,int road,int load,int bought,bool away){
    const auto leg=Roads[road];
    State x[2]={now,now};
    auto next=[&](){
        Activity a;
        return advance(x[0],x[0].Shift+1,a)&&advance(x[1],x[1].Shift+1,a);
    };
    if(away){
        x[1].Qty[leg.From]=larger(0,now.Qty[leg.From]-bought);
        if(!next())return 0;
    }
    x[1].Qty[leg.To]+=smaller(load,space(x[1],leg.To));
    for(int i=0;i<Ahead&&next();++i)
        if(const int less=inbound(x[0],leg.To)-inbound(x[1],leg.To))return larger(0,less);
    return 0;
}
// Why the port's plant will stand still next shift. Empty if it runs.
static FString idle(const State& x,int bin){
    const int at=place(bin);
    State y=x;Activity a;
    if(!advance(y,x.Shift+1,a)||a.Made[at])return {};
    if(full(x,bin))return TEXT("仓满停工");
    for(int i=0;i<ZGRegion::Count;++i)
        if(place(i)==at&&Lot[i]&&x.Qty[i]+inbound(x,i)<use(i,x.Shift+1))return GoodName(Key(District::Good[i]))+TEXT("不够开工");
    return TEXT("缺粮减产");
}
}
// One port's word on one good. load: units that would arrive there with the pilot, or are to be unloaded here now.
// bought: how many of them are still on the shelf of the present port.
Map DistrictWord(const Map& E,const FString& here,const FString& port,const FString& good,int load,int bought){
    using namespace Wants105;
    const int bin=District::index(port,good);
    State x;
    if(bin<0||!Has(E,"district")||!heard(E,here,x))return {};
    const int road=inward(bin);
    if(road<0){
        // Made here: goods that wait for a ship, or a plant that waits for goods.
        const auto stop=idle(x,bin);
        return Make({{"store",FString::Printf(TEXT("现货  %d U"),x.Qty[bin])},{"thin",false},{"ship",stop},
            {"line",stop.IsEmpty()?stop:TEXT("本港")+stop}});
    }
    const auto own=Partner::read(E);
    const int coming=inbound(x,bin),shifts=lasts(x,bin,own);
    const bool thin=shifts<2,rests=Lot[bin]&&full(x,ZGCharter::outputBin(place(bin)));
    const int lack=use(bin,x.Shift+1)-(rests?Lot[bin]:0)-x.Qty[bin]-coming;
    const int less=load>0?spared(x,road,load,here==Key(District::Site[Roads[road].From])?bought:0,port!=here):0;
    const FString store=shifts?FString::Printf(TEXT("够用 %d 班"),shifts):lack>0?FString::Printf(TEXT("下班次缺 %d U"),lack):FString();
    FString ship;
    if(coming){
        ship=FString::Printf(TEXT("%d U 下班次到"),coming);
        if(less)ship+=FString::Printf(TEXT("，之后可能少运 %d U"),less);
    }else if(less)ship=(port==here?TEXT("卸货后"):TEXT("送去后"))+FString::Printf(TEXT("货船可能少运 %d U"),less);
    else if(store.IsEmpty())ship=TEXT("仓满停工");
    else if(thin&&!chartered(own,bin)){
        const int source=Roads[road].From;
        if(x.Qty[source]==0)ship=BriefPort(source)+TEXT("暂无现货");
        else if(cargo(x,road)==0&&space(x,bin)>0&&x.Qty[bin]+x.Held[bin]<Target[bin])
            ship=BriefPort(source)+TEXT("余货留用");
        else ship=TEXT("暂无货船");
    }
    FString line=less?ship:FString();
    if(thin)line=TEXT("本港")+store+(store.IsEmpty()||ship.IsEmpty()?TEXT(""):TEXT("，"))+ship;
    return Make({{"store",store},{"thin",thin},{"ship",ship},{"line",line}});
}
