"""T0096. Keep the port's arrival pilot working while its owner reads a page."""


def install(change, read, unit):
    change("Gameplay.h", ("    void TickNavigation(",
        "    bool MenuArrival458() const;\n    FString ArrivalStatus458() const;\n    void TickNavigation("))
    guards = """namespace WFLane {bool FiledHome281();int32 Permit104(FString&);}
bool FWayfarerGameplay::MenuArrival458() const
{
    // Never engage the pilot here. A lost grant, the sill and a return to
    // the waiting row are still decided by Flight.Tick on every fixed step.
    return Started && !ReportOpen && (Paused || Panel==TEXT("map") || Panel==TEXT("journal")) &&
        !Session.ReadOnly && !ExitSaveFailed && !Flight.ReadOnly && !Flight.SaveFailed &&
        Flight.State.Dock.IsEmpty() && !Flight.State.StellarTransfer && !Flight.State.InterstellarTransfer &&
        Flight.Destination==TEXT("haven") && Flight.State.SceneContext==Flight.Destination &&
        (Flight.Cruise || Flight.Docking) && !WFLane::Guard420() && WFLane::FiledHome281();
}
FString FWayfarerGameplay::ArrivalStatus458() const
{
    if(!Flight.State.Dock.IsEmpty())return WFEconomy::PortName(Flight.State.Dock);
    if(!MenuArrival458())return (Blocked()||!Panel.IsEmpty())?TEXT("航行已暂停"):TEXT("航行中");
    FString Label;
    const int32 Right=WFLane::Permit104(Label);
    if(Right!=2 && !Label.IsEmpty())return Label;
    return Flight.Docking?TEXT("自动靠泊中"):TEXT("自动进港中");
}
"""
    old = ('BoardingStowedForNavigation=BoardingStowed;if(Blocked())return;'
           'if(Started&&!Flight.SaveFailed&&!ExitSaveFailed)Session.WorkQuay(Delta);AgePresentationCue(Delta);'
           'if(!Panel.IsEmpty()){Flight.SuspendManual();return;}RefreshFlight();')
    change("Gameplay.cpp", ("void FWayfarerGameplay::TickNavigation(", guards+"void FWayfarerGameplay::TickNavigation("),
           (old, """BoardingStowedForNavigation=BoardingStowed;
    const bool Page458=MenuArrival458();
    if(Blocked()&&!Page458)return;
    if(!Blocked()){
        if(Started&&!Flight.SaveFailed&&!ExitSaveFailed)Session.WorkQuay(Delta);
        AgePresentationCue(Delta);
    }
    if(Page458){
        Manual=FVector3f::ZeroVector;Vertical=Lateral=RollKey=0.f;BodyControl=false;
    }else if(!Panel.IsEmpty()){Flight.SuspendManual();return;}
    RefreshFlight();"""))
    # Keep local systems frozen. No second clock and no extra network tick.
    change("GameRuntime.cpp",
           ("if(!Game||Game->Blocked()){FixedClock=0;if(Engineer)Engineer->FreezePresentation();",
            "if(!Game||(Game->Blocked()&&!Game->MenuArrival458())){FixedClock=0;if(Engineer)Engineer->FreezePresentation();"),
           ("    Game->TickDrivePatch(Delta);", """    if(Game->Blocked()){
        if(Engineer)Engineer->FreezePresentation();
        if(Stations)Stations->UpdateFlightSpace(*Game);
        UpdateFlightVisuals(0);
        return;
    }
    Game->TickDrivePatch(Delta);"""))
    change("Interface225.cpp",
           ('if(G.Blocked())R.ModeId=TEXT("paused");else if(!G.Panel.IsEmpty())R.ModeId=TEXT("terminal_hold");',
            'if(!G.MenuArrival458()){if(G.Blocked())R.ModeId=TEXT("paused");else if(!G.Panel.IsEmpty())R.ModeId=TEXT("terminal_hold");}'))
    old = """                const bool InFlight=G.Flight.State.Dock.IsEmpty();
                auto Heading=InFlight?FString(TEXT("航行中")):WFEconomy::PortName(G.Flight.State.Dock);
                Body->AddSlot().AutoHeight()[WatchLabel(Heading,18,WFBenchColor::Secondary)];"""
    change("ClientHUD.cpp", (old, """                Body->AddSlot().AutoHeight()[Dynamic([this](){
                    return Runtime.IsValid()&&Runtime->Game?Runtime->Game->ArrivalStatus458():FString();
                },18)];"""),
           ('[WatchLabel(Shore?TEXT("泊位导览"):TEXT("舱内导览"),19,WFBenchColor::Secondary)];',
            '''[Dynamic([this,Shore](){
                    if(Runtime.IsValid()&&Runtime->Game&&Runtime->Game->MenuArrival458())
                        return Runtime->Game->ArrivalStatus458();
                    return FString(Shore?TEXT("泊位导览"):TEXT("舱内导览"));
                },19)];'''))


def instruments459(change):
    # Keep noninteractive gauges live when the ship continues approaching.
    # DynamicVisible is presentation only. Input still checks Blocked / Panel.
    change("Interface225.cpp", ('R.DynamicVisible=!G.Blocked()&&G.Panel.IsEmpty()&&!F.SaveFailed',
                                'R.DynamicVisible=((!G.Blocked()&&G.Panel.IsEmpty())||G.MenuArrival458())&&!F.SaveFailed'))
