"""Time high-level simulation stages in the crossing116 and 117 tests only."""
def monitor(read,write,hud,patch):
    fn='WayfarerGameRuntime.cpp'
    c=read(fn)
    c=patch(c,'bool NavigationReady=true;', '''double PhaseNow=FPlatformTime::Seconds();
    auto PhaseStop=[&PhaseNow](int32 I2){const double T2=FPlatformTime::Seconds();
        FirstHaulObserver::Costs[I2]=(T2-PhaseNow)*1000.;PhaseNow=T2;};
    bool NavigationReady=true;''')
    t,h=c.split('bool NavigationReady=true;')
    for j,x in enumerate(('if(NavigationReady)FixedClock+=Delta;', 'if(VesselBinding)VesselBinding->UpdateBerthReference();',
                'Stations->SetStellarContext(RestingOrigin?', '}Stations->SetFlightPose(Game->NavigationPosition(),',
                'const auto& HelmMotion=', 'UpdateFlightVisuals(Delta);UpdateInterceptor();')):
        h=patch(h,x,'PhaseStop('+str(j)+');'+x)
    x='UpdateFlightVisuals(Delta);UpdateInterceptor();'
    h=patch(h,x,x+'PhaseStop(6);')
    write(fn,'namespace FirstHaulObserver {double Costs[7]={};}\n'+t+'bool NavigationReady=true;'+h)
    m='    Map Packet=Make({'
    hud=patch(hud,m,m+'\n        '+','.join('{"cost'+k+'",O::Costs['+str(n)+']}' for n,k in enumerate(('Front','Nav','Other','Context','Pose','World','Visuals')))+',')
    hud=patch(hud,'if(!In && Now<HaulNext)return;', '''static double PreviousTick=0.,Through=0.;
    if(PreviousTick>0.&&Now-PreviousTick>.046)Through=Now+.075;
    PreviousTick=Now;
    if(!In && Now<HaulNext && Now>=Through)return;''')
    spot='const bool Ok=Save->Persist(Payload);'
    w=patch(read(fn),spot,'double SaveAt=FPlatformTime::Seconds(); '+spot+
            'FirstHaulObserver::Written=1000.*(FPlatformTime::Seconds()-SaveAt);++FirstHaulObserver::Commits;')
    w=patch(w,'return Save->StageRoute(D);','++FirstHaulObserver::Prepared;return Save->StageRoute(D);')
    write(fn,'namespace FirstHaulObserver {int Prepared=0,Commits=0;double Written=0.;}\n'+w)
    hud=patch(hud,m,m+'{"prepared",O::Prepared},{"commits",O::Commits},{"persist",O::Written},')
    return 'namespace FirstHaulObserver {extern double Costs[7];extern int Prepared,Commits;extern double Written;}\n'+hud

def admission(read,write,hud,patch):
    """In the matched-eye build only: measure the loaded arrival between two
    real HUD frames, including work outside simulation (render/asset handoff)."""
    f='WayfarerGameRuntime.cpp'
    s=read(f)
    write(f,'namespace FirstHaulObserver {double PilotT[4]={};}\n'+patch(s,
        'Simulate(Delta,Manual,Input.Y,Input.X,RollKey);WFInteriorSound::Tick(*this,Delta);if(PursuitPractice.IsSet())return;if(Cabin)Cabin->Apply(*Game,FMath::Min(Delta,.1f),VesselBoardingExtension());RefreshInput();',
        '''auto* PilotTiming=FirstHaulObserver::PilotT;
    PilotTiming[0]=FPlatformTime::Seconds();
    Simulate(Delta,Manual,Input.Y,Input.X,RollKey);
    PilotTiming[1]=FPlatformTime::Seconds();
    WFInteriorSound::Tick(*this,Delta);
    PilotTiming[2]=FPlatformTime::Seconds();
    if(PursuitPractice.IsSet())return;
    if(Cabin)Cabin->Apply(*Game,FMath::Min(Delta,.1f),VesselBoardingExtension());
    RefreshInput();PilotTiming[3]=FPlatformTime::Seconds();'''))
    s=patch(hud,'PreviousTick=Now;','const double LastHUD=PreviousTick;PreviousTick=Now;')
    m='    Map Packet=Make({'
    return 'namespace FirstHaulObserver {extern double PilotT[4];}\n'+patch(s,m,m+'''
        {"timeToSimulation",1000.*(O::PilotT[0]-LastHUD)},{"timeInSimulation",1000.*(O::PilotT[1]-O::PilotT[0])},
        {"timeInSound",1000.*(O::PilotT[2]-O::PilotT[1])},{"timeInCabin",1000.*(O::PilotT[3]-O::PilotT[2])},
        {"timeToHUD",1000.*(Now-O::PilotT[3])},''')
