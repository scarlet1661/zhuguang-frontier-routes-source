"""Follow the physical gate and rail. Keep stair and load states independent."""
def fit(read,write,unit,patch,version,warm_aisle):
    name='WayfarerKestrelHelm.cpp'
    old='using namespace WFData;'
    s=patch(read(name),old,unit('threshold.inl')+'\n'+old)
    a='        Rack->RegisterComponent();\n\n        for(int32 I=0;I<Modules.Num();++I){'
    s=patch(s,a,a.replace('Rack->RegisterComponent();','''Rack->RegisterComponent();
        if(bInsetLeaves)K01WalkOff::Install(*this,Rack,Actors);'''))
    write(name,s)
    # A pallet that has been paid out still occupies the rack until lifted.
    # Retain reservation and economy guards even when nothing is on the rack.
    f='WayfarerCabinPresentation.cpp'
    s=patch(read(f),'Free=FMath::Max(0,Cap-WFEconomy::Units(E)-WFEconomy::Reserved(D))',
        'Free=FMath::Max(0,Cap-FMath::Max(Used,WFEconomy::Units(E)+WFEconomy::Reserved(D)))')
    write(f,s)
    if warm_aisle:
        # Point the actual camera into the receiving aisle while the opaque
        # star map is present. Empty cargo models are parked at (0,0,0).
        hud='WayfarerClientHUD.cpp'
        s=patch(read(hud),'const double Row=double(Model.RoverPosition.X)*100.;','const double Row=Prime?2750.:double(Model.RoverPosition.X)*100.;')
        s=patch(s,'const double Cross=Model.Carrier.Index%2==0?1.:-1.;','const double Cross=(Prime||Model.Carrier.Index%2==0)?1.:-1.;')
        write(hud,s)
    if version=='silent58':
        hud='WayfarerClientHUD.cpp'
        s=read(hud)
        s=patch(s,'double LastBayImage=-1.;','double LastBayImage=-1.;\nint32 PrimePass=0;')
        s=patch(s,'const bool Prime=!BayPixels &&','const bool Prime=PrimePass<2 &&')
        s=patch(s,'const bool Side=Prime || (Model.Busy()', 'const bool Side=Prime?(PrimePass==1):(Model.Busy()')
        s=patch(s,'const bool Receiving=Prime || (Side &&', 'const bool Receiving=Prime?Side:(Side &&')
        s=patch(s,'    Feed->CaptureSceneDeferred();','    Feed->CaptureSceneDeferred();\n    if(Prime)++PrimePass;')
        write(hud,s)
    if version=='gate59':
        # Diagnostic only. Separate first actual dispatch geometry and labels
        # from the first feed draw without disabling the feature in player builds.
        hud='WayfarerClientHUD.cpp'
        s=patch(read(hud),'double LastBayImage=-1.;','double LastBayImage=-1.,TestFeedAfter=-1.;')
        s=patch(s,'    const bool Side=Prime || (Model.Busy()', '''    if(!Prime && Model.Busy()){
        if(TestFeedAfter<0.)TestFeedAfter=Now+1.21;
        if(Now<TestFeedAfter)return;
    }
    const bool Side=Prime || (Model.Busy()''')
        write(hud,s)
