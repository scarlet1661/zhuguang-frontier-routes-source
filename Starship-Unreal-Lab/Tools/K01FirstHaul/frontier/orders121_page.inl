// The one buyer of a face, as the page needs it.
struct FBuyer121 {
    ZGAssay::Want Ask;
    FString Port,Brief;     // dock id, and the name for a table
    int Trip=0;             // 0 when the ship is there, or when the way cannot be reckoned
    int Work=0;             // seconds of work that lie between now and the way there
    int Left(int now)const{return Ask.Until-now-Trip;}
    bool Near(int now)const{return Left(now)>Work;}
    FString Goods()const{return WFEconomy::PortName(Port)+(Ask.Refined?TEXT("收精矿"):TEXT("收原矿"));}
    FString Clock(int now)const{
        if(!Near(now))return TEXT("已赶不上");
        return Trip?FString::Printf(TEXT("%d 秒内启航"),Left(now)):FString::Printf(TEXT("余 %d 秒"),Left(now));
    }
};
int Late121=MAX_int32;      // the second at which the notice on the page gets out of reach
FBuyer121 Buyer121(int rock,int face,int work=0,bool refined=false){
    auto& G=*Runtime->Game;
    const auto E=M(G.Session.Data(),"economy");
    FBuyer121 b;
    b.Ask=ZGAssay::want(rock,face);
    const bool haven=b.Ask.Port==ZGAssay::Foundry,north=b.Ask.Port==ZGAssay::North;
    b.Port=haven?TEXT("haven"):north?TEXT("outer_hub"):TEXT("belt_mine");
    b.Brief=haven?TEXT("启明港"):north?TEXT("北辰"):TEXT("砾环");
    b.Work=work+(b.Ask.Refined&&!refined?15:0);     // fifteen seconds for the mill
    if(b.Port!=G.Session.Dock()){
        // The autopilot's own dry run with the ore on board. Ten seconds more to dock and sell.
        ZGChill355::Drive112=WFDrive112::Grade(E,FMath::Max(WFEconomy::Units(E),b.Ask.Units));
        const int way=ZGChill355::Schedule(G.Session.Dock(),b.Port,G.Flight.PropulsionLimit,G.Session.RapidQuantumCandidate).Seconds();
        if(way)b.Trip=way+10;
    }
    const int now=WFEconomy::ProspectTime(G.Session.Data());
    Late121=b.Near(now)?now+b.Left(now)-b.Work:MAX_int32;
    return b;
}
enum{Cart121=18};           // seconds for a cart to bring a lot of up to eight units aboard and return
// Seconds until the whole cut of a hole is aboard: what is left of the probe, the cut as the rule times it, the cart.
static int Aboard121(int rock,int face,int line,int probe,int at){
    ZGAssay::Lot core;
    core.Phase=ZGAssay::Sample;core.Rock=rock;core.Lease=face;core.Line=line;core.Clock=core.Ready=at;
    return probe+FDrillBid347::Quote(core,ZGAssay::Share,rock,ZGAssay::Belt,at,0,0,false,false).Seconds+Cart121;
}
// What a lot leaves at the buyer's port, refined first where the notice asks for it. 0: it is not taken, or not there in time.
static int Filled121(const ZGAssay::Lot& lot,const FBuyer121& b,int at){
    const auto& w=b.Ask;
    at=FMath::Max(at,lot.Clock);
    if(lot.Phase!=ZGAssay::Ore||!w.Refined)return ZGAssay::meets(lot,w,w.Port,at+b.Trip)?ZGAssay::net(lot,w.Port,at)-lot.Cost:0;
    int best=0;
    for(bool toll:{false,true}){
        const auto q=FRefine349::Preview(lot,toll,lot.Rock,w.Port,at,lot.Units);
        if(q.Wait&&ZGAssay::meets(q.Packed,w,w.Port,at+q.Wait+b.Trip))best=FMath::Max(best,q.Profit(at));
    }
    return best;
}
// What a cut lacks for the notice, in its own words. Empty: it is taken.
static FString Gap121(const ZGAssay::Lot& lot,const ZGAssay::Want& w){
    if(lot.Units<w.Units)return FString::Printf(TEXT("还差 %d U"),w.Units-lot.Units);
    const int lack=w.Grade-ZGAssay::cut(ZGAssay::face(lot.Rock,lot.Lease,lot.Line),lot.Units);
    return lack>0?FString::Printf(TEXT("金属低 %.1f%%"),FMath::DivideAndRoundUp(lack,10)*.1):FString();
}
// Before the core: who takes ore from this face, what he adds, and how long it can still get there.
void Notice121(TSharedRef<SVerticalBox> Right,const FBuyer121& b,bool reach){
    Row298(Right,b.Goods(),TEXT("加价 ")+CR298(b.Ask.Pay),reach?WFBenchColor::Good:WFBenchColor::Secondary);
    auto terms=SNew(SHorizontalBox);
    terms->AddSlot().FillWidth(1)[WatchLabel(FString::Printf(TEXT("%d U 起，金属 %d%% 以上"),b.Ask.Units,b.Ask.Grade/100),17,WFBenchColor::Text)];
    terms->AddSlot().AutoWidth()[Dynamic([this,b](){return b.Clock(WFEconomy::ProspectTime(Runtime->Game->Session.Data()));},17)];
    Right->AddSlot().AutoHeight().Padding(0,0,0,7)[terms];
}
// After the core one line: what the chosen cut lacks, or how long it can still get there.
void Taken121(TSharedRef<SVerticalBox> Right,const FBuyer121& b,const FString& gap){
    if(!gap.IsEmpty()){Row298(Right,b.Goods(),gap,WFBenchColor::Amber);return;}
    const auto clock=Dynamic([this,b](){return TEXT("达标，")+b.Clock(WFEconomy::ProspectTime(Runtime->Game->Session.Data()));},22);
    clock->SetColorAndOpacity(WFBenchColor::Good);
    auto row=SNew(SHorizontalBox);
    row->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(b.Goods(),18,WFBenchColor::Secondary)];
    row->AddSlot().AutoWidth().VAlign(VAlign_Center)[clock];
    Right->AddSlot().AutoHeight().Padding(0,7)[row];
}
// The lot on board against its notice: what it brings there and until when. Names the port that is worth the trip.
FString Due121(TSharedRef<SVerticalBox> Right,const ZGAssay::Lot& l,int at){
    const bool first=l.Phase==ZGAssay::Ore;
    const auto b=Buyer121(l.Rock,l.Lease,0,!first);
    const int money=Filled121(l,b,at);
    if(money<=0||!b.Near(at))return FString();
    const bool here=b.Port==Runtime->Game->Session.Dock(),mill=first&&b.Ask.Refined;
    if(!here)Row298(Right,(mill?TEXT("精炼后送"):TEXT("送"))+WFEconomy::PortName(b.Port)+TEXT("净得"),CR298(money),WFBenchColor::Good,true);
    Right->AddSlot().AutoHeight().Padding(0,0,0,7)[Dynamic([this,b,here,mill](){
        const int now=WFEconomy::ProspectTime(Runtime->Game->Session.Data()),left=FMath::Max(0,b.Left(now));
        return !here?b.Clock(now):mill?FString::Printf(TEXT("精矿加价还有 %d 秒"),left):FString::Printf(TEXT("此价还有 %d 秒"),left);
    },17)];
    return here?FString():b.Port;
}
// The notice on the open page has just got out of reach. True once: the page is laid out again without it.
bool Passed121(){
    if(Late121==MAX_int32||WFEconomy::ProspectTime(Runtime->Game->Session.Data())<Late121)return false;
    Late121=MAX_int32;
    return DockSection==TEXT("prospect");
}
