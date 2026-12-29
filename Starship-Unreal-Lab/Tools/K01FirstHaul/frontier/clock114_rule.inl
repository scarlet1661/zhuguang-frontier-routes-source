// ZG-DESK-114. What can still be missed while the ship stands. Each part is read where it is kept: the moment from the port that
// gave it or from the company's own book, speed and autopilot from the flight's read-out, and whether time goes on from the kind
// of world. The shared one waits for nobody. A local one stops with its menu, and its readout freezes too.
namespace WFDue114 {
constexpr int32 Near114=180;
struct FClock {
    FString Name;
    int32 Left=0;
    bool Shown=false,Frozen=false;
    double Moved=0.;
    bool Soon()const{return Left<=Near114;}
    FString Figure()const{return FString::Printf(TEXT("%d:%02d"),Left/60,Left%60);}
};
static void Read(FClock& Out,const FWayfarerGameplay& G,const WFUI225::FSnapshot& UI){
    const double Now=FPlatformTime::Seconds();
    FString Port;
    Out.Left=0;Out.Frozen=false;
    if(WFLane::HoldLeft114(Port,Out.Left))Out.Name=Port==TEXT("haven")?TEXT("启明留位"):TEXT("石脊留位");
    else{
        Out.Left=0;
        const auto D=G.Session.Data(),E=M(D,"economy");
        if(!WFLane::SharedFreightEnabled()&&G.Started&&Has(D,"district_elapsed")&&Has(E,"charter")){
            const auto Own=WFEconomy::Company(E);
            const double Last=double(WFEconomy::ShiftDuration())*(Own.Expiry-I(M(E,"district"),"shift"))-N(D,"district_elapsed");
            // Only a run that would not leave by itself. The rest of the agreement needs nobody.
            if(Own.Pledged>0&&Last>0.&&Last<=Near114){
                const int32 Why=WFEconomy::FreightOffer(E,Own.Plan,Own.Own!=0).ReasonCode;
                if(Why!=ZGCharter::Clear&&Why!=ZGCharter::Busy)Out.Left=FMath::CeilToInt(Last);
            }
            Out.Frozen=G.Blocked();Out.Name=TEXT("保量末班");
        }
    }
    // A ship under way says nothing until the end is near. The autopilot stops for some seconds of its own, between two legs or to turn.
    if(UI.Docked||UI.Speed>=1.)Out.Moved=Now;
    Out.Shown=Out.Left>0&&!UI.Docked&&(Now-Out.Moved>(UI.Auto?6.:2.)||Out.Soon()||WFLane::Silent114());
}
}
