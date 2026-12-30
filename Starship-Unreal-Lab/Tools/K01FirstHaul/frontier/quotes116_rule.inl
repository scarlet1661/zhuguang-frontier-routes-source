#include "WayfarerCatalog.h"
#include "WayfarerFleet.h"
namespace WFLane { bool Passenger420(); }
// The voyage screen over the mess table: what the next port pays, and whether there is time to walk over and look.
// One press takes in this shift's report. Nothing here steers the ship, costs money or asks for the visit.
namespace WFQuotes116 {
using namespace WFData;
struct FRow { FString Name,Price; bool Warn=false; };
struct FPage { FString Title,Age; TArray<FRow> Rows; };

// Seconds to closed clamps or loaded legs, -1 when nobody can say. The time on the glass ends at the approach point.
// What follows is the autopilot's own last stretch, the same on every visit while the drives give full power.
int32 Berth(const WFUI225::FSnapshot& V,const FString& To)
{
    if(V.Docked||!V.Auto||!V.DynamicVisible||V.Interstellar||V.EncounterOwnsHelm||V.Eta<0.||V.Limit<179.5)return -1;
    const double Rest=WFCatalog::IsSurface(To)?32.5:V.FreightStrip?23.5:In(To,{"haven","relay","meadow"})?29.:26.;
    return 5*FMath::RoundToInt((V.Eta+Rest)/5.);
}
FString Arrival(const FWayfarerGameplay& G,const WFUI225::FSnapshot& V)
{
    const FString Act=WFCatalog::IsSurface(G.Flight.Destination)?TEXT("着陆"):TEXT("靠泊");
    const int32 Left=Berth(V,G.Flight.Destination);
    if(Left>=0)return FString::Printf(TEXT("约 %d 秒后%s"),Left,*Act);
    const bool Last=V.Auto&&!V.Docked&&V.DynamicVisible&&!V.EncounterOwnsHelm&&V.Eta<0.&&V.Limit>=179.5&&
        V.Segment==TEXT("approach")&&V.PortSignal287.IsEmpty()&&!In(V.ModeId,{"slot_hold","radio_hold"});
    return Last?TEXT("即将")+Act:FString();
}
static bool Ahead(const FWayfarerGameplay& G)
{
    return WFCatalog::FindPlace(G.Flight.Destination)&&G.Flight.Destination!=G.Flight.State.Dock;
}
static bool Trades(const Map& E,const FString& Port)
{
    for(const auto& Good:WFEconomy::Goods(E))
        if(WFEconomy::CanTrade(E,Port,Good,true)||WFEconomy::CanTrade(E,Port,Good,false))return true;
    return false;
}
// A docked pilot or a crew guest retains the original voyage / hold switch.
// A visitor must not see the owner's trade book or cause a broadcast.
bool Available(const FWayfarerGameplay& G)
{
    if(!G.Flight.State.Dock.IsEmpty()||WFLane::Passenger420()||!Ahead(G))return false;
    const auto D=G.Session.Data();
    return !Has(D,"lane_order")&&!Has(D,"lane_pending")&&!B(M(D,"voyage"),"legacy")&&Has(M(D,"economy"),"district");
}
// This shift's report is out, nobody aboard has it yet or is fetching it, and the page has a figure that it could change.
bool Newer(const FWayfarerGameplay& G)
{
    const auto D=G.Session.Data(),E=M(D,"economy");
    return Available(G)&&!G.Session.ReadOnly&&WFFleet::Model(E)==TEXT("kestrel_k01")&&
        !WFEconomy::WatchCurrent(E,1)&&WFEconomy::DutyPost(E)!=TEXT("engineering")&&
        (WFEconomy::Units(E)>0||Trades(E,G.Flight.Destination));
}
// Taken in, or given to the engineer, since the last arrival. Once a flight is enough: the turn of a shift calls nobody back.
static bool Heard(const Map& E)
{
    const auto Book=Get(E,"ledger");
    if(!Book.IsValid()||Book->Type!=EJson::Array)return false;
    const auto& Rows=Book->AsArray();
    for(int32 K=Rows.Num()-1;K>=0;--K){
        const auto Row=Rows[K]->AsObject();
        const FString Kind=S(Row,"kind");
        if(Kind==TEXT("market_tick"))return false;
        if(Kind==TEXT("watch_action")&&I(Row,"task")==1)return true;
    }
    return false;
}
// Offered only while there is time. The walk there and back is short of the last stretch alone.
bool Open(const FWayfarerGameplay& G,const WFUI225::FSnapshot& V)
{
    if(Berth(V,G.Flight.Destination)<0||!Newer(G))return false;
    const auto E=M(G.Session.Data(),"economy");
    return !Heard(E)&&Trades(E,G.Flight.Destination);
}
FString Walk(const FWayfarerGameplay& G,const WFUI225::FSnapshot& V)
{
    const FString Due=Arrival(G,V);
    return Open(G,V)?TEXT("餐桌有新行情 · ")+Due:Due;
}
// The key names what the next press brings.
FString KeyHint(const FWayfarerGameplay& G,int32 Page)
{
    if(Page==0)return Available(G)?TEXT("E 看")+WFEconomy::PortName(G.Flight.Destination)+TEXT("行情"):FString(TEXT("E 看货舱"));
    return Page==1?(Newer(G)?TEXT("E 更新行情"):TEXT("E 看货舱")):TEXT("E 看航程");
}
// The crew page's own entry. A refused or failed write leaves the last report on the screen and the key as it was.
void Receive(FWayfarerGameplay& G)
{
    if(Newer(G)&&G.CheckpointNavigation())
        G.Session.Shipwatch(1,I(M(M(G.Session.Data(),"economy"),"watch"),"rev"));
}
// The best published bid at the other regional ports.
static int32 Elsewhere(const Map& E,const FString& To,const FString& Good,FString& Buyer)
{
    int32 High=0;
    for(const char* Port:{"haven","agri_surface","mine_surface"}){
        if(To==Key(Port))continue;
        const auto Bid=WFEconomy::DistrictBid(E,Key(Port),Good);
        if(Bid&&B(Bid,"accepts")&&I(Bid,"free")>0&&I(Bid,"bid")>High){High=I(Bid,"bid");Buyer=S(Bid,"name");}
    }
    return High;
}
// The same two sources as the trade page: a regional port's published bid, the projected counter elsewhere.
FPage Read(const FWayfarerGameplay& G)
{
    FPage Out;Out.Title=TEXT("行情");
    // Aboard another pilot's ship the parked ship's hold is nobody's business.
    if(WFLane::Passenger420()){Out.Rows.Add({TEXT("行情由船主查看")});return Out;}
    if(!Ahead(G)){Out.Rows.Add({TEXT("还没选目的地")});return Out;}
    const auto E=M(G.Session.Data(),"economy"),Book=M(E,"district");
    const FString To=G.Flight.Destination;
    Out.Title=WFEconomy::PortName(To)+Out.Title;
    const auto Counter=WFEconomy::ProjectedMarket(E,To);
    TArray<TPair<int32,FRow>> Own,Back;
    for(const auto& Good:WFEconomy::Goods(E)){
        const auto Lot=M(M(E,"hold"),TCHAR_TO_UTF8(*Good));
        const int32 Have=I(Lot,"units");
        FString Buyer;const int32 High=Elsewhere(E,To,Good,Buyer);
        if(Have>0){
            const auto Bid=WFEconomy::DistrictBid(E,To,Good);
            const int32 Room=Bid?(B(Bid,"accepts")?I(Bid,"free"):-1):WFEconomy::CanTrade(Counter,To,Good,false)?WFEconomy::DistrictRoom(Counter,To,Good):-1;
            const int32 Price=Room<1?0:Bid?I(Bid,"bid"):WFEconomy::TradeTotal(Counter,To,Good,1,false,Good==TEXT("medicine")?N(Lot,"quality"):100.);
            FRow Row;Row.Name=WFEconomy::GoodName(Good)+FString::Printf(TEXT(" %d U"),Have);
            Row.Warn=Room<Have;
            Row.Price=Room>0?FString::Printf(TEXT("收价 %d"),Price):FString(Room?TEXT("不收"):TEXT("仓满"));
            // Two facts a row. How much of it this port takes comes before a better price elsewhere.
            if(Room>0&&Row.Warn)Row.Price+=FString::Printf(TEXT("，只收 %d U"),Room);
            else if(High>Price)Row.Price+=FString::Printf(TEXT("，%s收 %d"),*Buyer,High);
            Own.Emplace(I(Lot,"cost"),Row);
        }else if(High&&WFEconomy::CanTrade(Counter,To,Good,true)&&WFEconomy::Stock(Counter,To,Good)>0){
            const int32 Cost=WFEconomy::TradeTotal(Counter,To,Good,1,true);
            if(High>Cost)Back.Emplace(High-Cost,FRow{WFEconomy::GoodName(Good),FString::Printf(TEXT("买价 %d，%s收 %d"),Cost,*Buyer,High)});
        }
    }
    for(auto* List:{&Own,&Back}){
        List->Sort([](const TPair<int32,FRow>& X,const TPair<int32,FRow>& Y){return X.Key>Y.Key;});
        for(const auto& Row:*List)if(Out.Rows.Num()<3)Out.Rows.Add(Row.Value);
    }
    if(!Out.Rows.Num())Out.Rows.Add({Trades(E,To)?TEXT("暂无回程差价"):TEXT("这里不做买卖")});
    else if(Has(Book,"wire")){
        const int32 Old=I(Book,"shift")-I(M(Book,"wire"),"asof");
        Out.Age=Old>0?FString::Printf(TEXT("%d 班前"),Old):FString(TEXT("刚更新"));
    }
    return Out;
}
}