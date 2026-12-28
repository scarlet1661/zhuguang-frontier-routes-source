// T0071. Only the port proposes a different working door. Nothing local
// rotates a vessel already on the flight path. Present the last live sample.
static FString Delay373(const Map& Data){
    if(!Data)return {};
    const int32 A=I(Data,"waitLow"),Z=I(Data,"waitHigh");
    if(A<0||Z<=A||Z>86400)return {};
    return A>0?FString::Printf(TEXT("约 %d–%d 秒"),A,Z):FString::Printf(TEXT("约 %d 秒内"),Z);
}
static bool BeforeClimb373(const FWayfarerGameplay& G){
    const auto& P=G.Flight.State;
    return OnHomeRoute281(G)&&!P.StellarTransfer&&!P.InterstellarTransfer&&
        (P.Dock==TEXT("mine_surface")||(P.Dock.IsEmpty()&&P.SceneContext==TEXT("mine_surface")&&
            P.Position.Y-FWayfarerFlight::Port(TEXT("mine_surface")).Y<119.98f));
}
FString PierBrief373(int32& Other){
    Other=0;
    if(!Link||!Link->Plan373||!Owner.IsValid()||!Owner->Game||!BeforeClimb373(*Owner->Game)||
       !FreshQuay()||FPlatformTime::Seconds()>Link->HomeValid281||!Link->Meter373)return {};
    const auto& A=Link->Meter373;
    const int32 O=I(A,"alternate"),Now=Link->Home297+1;
    if(I(A,"pier")!=Now)return {};
    if(Link->Ask373)return TEXT("启明港 · 核对泊区");
    if(O>=1&&O<=3&&O!=Now)Other=O;
    const FString Wait=Delay373(A);
    if(Wait.IsEmpty()&&!Other&&FPlatformTime::Seconds()>Link->Since373+5.)return {};
    return FString::Printf(TEXT("启明 %02d   %s"),Now,Wait.IsEmpty()?TEXT("畅通"):*Wait);
}
void Divert373(int32 Expected,int32 Alternate){
    int32 Offered=0;
    if(Alternate<1||Alternate>3||PierBrief373(Offered).IsEmpty()||Alternate!=Offered||
       Link->Home297+1!=Expected||Owner->Game->Session.ReadOnly)return;
    Link->Ask373=Alternate;Link->Next=0.;
}
static void PierMeter373(const Map& Data){
    if(!Link->Plan373)return;
    const auto& Meters=M(Data,"havenPlan");
    Link->Meter373=Meters;
    const int32 Pier=I(Data,"homePier");
    if(Pier>0&&Pier<=3&&Pier!=Link->Home297+1&&Owner.IsValid()&&Owner->Game){
        auto& G=*Owner->Game;
        if(!BeforeClimb373(G)&&!(G.Flight.OriginPort==TEXT("mine_surface")&&
            G.Flight.State.SceneContext==TEXT("mine_surface")&&!G.Flight.State.StellarTransfer)){
            Link->Stopped=true;return;
        }
        Link->Home297=Pier-1;
        Link->Since373=FPlatformTime::Seconds();
        G.Message=FString::Printf(TEXT("已改降启明 %02d"),Pier);
    }
    if(Link->Asked373){
        if(Link->Ask373!=Pier&&Owner.IsValid()&&Owner->Game)
            Owner->Game->Message=TEXT("泊区已变化 · 保留原航路");
        Link->Asked373=false;Link->Ask373=0;
    }
}