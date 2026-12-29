// ZG-DESK-114. The port keeps the place of a promised load until the end of a shift that it has already fixed. Braking, a page,
// the menu or a lost line never move that moment, so the moment is what we keep. A later board names the same one again:
// nothing is taken off twice, and nothing has to be counted while nobody is connected. Never stored, never sent.
static void Hold114(const Map& Board){
    const auto Own=M(M(Board,"relief"),"freight");
    const int32 Left=S(Own,"phase")==TEXT("due")?I(Own,"left"):0;
    if(Left<1){Link->HoldJob114.Empty();return;}
    const double End=Link->TurnEnd+120.*(Left-1);
    // The port counts whole seconds. The same moment read once more must not make the clock jump.
    if(Link->HoldJob114!=S(Own,"job")||FMath::Abs(End-Link->HoldEnd114)>2.)Link->HoldEnd114=End;
    Link->HoldJob114=S(Own,"job");Link->HoldPort114=S(Own,"port");
}
// An in-flight rejoin has no board. Only the port can restore a deadline.
// Keep an existing estimate within one clock tick instead of charging elapsed time twice.
static void Restore114(const Map& Due){
    const FString Job=S(Due,"job"),Port=S(Due,"port");
    const int32 Seconds=I(Due,"seconds");
    if(Job.IsEmpty()||Seconds<1||!In(Port,{"haven","mine_surface"})){
        Link->HoldJob114.Empty();
        return;
    }
    const double End=FPlatformTime::Seconds()+Seconds;
    if(Link->HoldJob114!=Job||FMath::Abs(End-Link->HoldEnd114)>2.)Link->HoldEnd114=End;
    Link->HoldJob114=Job;Link->HoldPort114=Port;
}
// Ours to lose: signed, and not handed over yet.
static bool Carried114(){
    if(!Link||Link->Stopped||Link->HoldJob114.IsEmpty()||!Owner.IsValid()||!Owner->Game)return false;
    const auto& Own=Owner->Game->Session;
    return S(Own.Data(),"lane_order")==Link->HoldJob114&&Own.ContractId()==Link->HoldJob114&&!In(Own.Stage(),{"available","settled"});
}
bool HoldLeft114(FString& Port,int32& Seconds){
    if(!Carried114())return false;
    Port=Link->HoldPort114;
    Seconds=FMath::CeilToInt(Link->HoldEnd114-FPlatformTime::Seconds());
    return Seconds>0;
}
bool Silent114(){return Link&&Link->Sector&&!Link->Stopped&&!FreshQuay();}
// Told once the pilot is back at the controls: what ran out or was given up in the meantime.
static void Return114(FWayfarerGameplay& G){
    if(!Link)return;
    const bool Late=Carried114()&&FreshQuay()&&FPlatformTime::Seconds()>Link->HoldEnd114+2.;
    if(Late){
        G.Message=(Link->HoldPort114==TEXT("haven")?TEXT("启明"):TEXT("石脊"))+FString(TEXT("留位已过，运费不变"));
        Link->HoldJob114.Empty();
    }else if(Link->ExitLost114)G.Message=TEXT("已取消离港");
    Link->ExitLost114=false;
}
