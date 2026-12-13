"""Track on the free side of the crane rail. All lengths are centimetres."""
def install(read,write,unit,patch,version):
    file='WayfarerHangarSigns.cpp'
    s=patch(read(file),'    // Landing-zone protection starts under the toe boards.', '''    // Limit the arm against the inside of the line the bogie sweeps.
    // Neither crew movement nor the freight route sees these camera channels.
    auto sweepStop=[&](double y,double lo,double hi){
        auto* Guard=NewObject<UBoxComponent>(&Owner);
        Owner.AddInstanceComponent(Guard);
        Guard->SetupAttachment(Room);
        Guard->SetMobility(EComponentMobility::Movable);
        Guard->SetRelativeLocation(V3(0,s*(2400.+y)*.5,(lo+hi)*.5));
        Guard->SetBoxExtent(V3(4608.,(2400.-y)*.5,(hi-lo)*.5));
        Guard->SetGenerateOverlapEvents(false);
        Guard->SetCanEverAffectNavigation(false);
        Guard->SetCollisionObjectType(ECC_WorldStatic);
        Guard->SetCollisionResponseToAllChannels(ECR_Ignore);
        Guard->SetCollisionResponseToChannel(ECC_Camera,ECR_Block);
        Guard->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Guard->RegisterComponent();
    };
    sweepStop(1994.,-168.,545.);
    sweepStop(1795.,538.,1553.);
    sweepStop(1497.,1541.,2195.);
    // Landing-zone protection starts under the toe boards.''')
    write(file,s)
    file='WayfarerCharacter.cpp'
    s=read(file)
    # Preserve the lens in open space. At the default zoom frame a width of
    # at least 31.4 m over the beam, continuous even as the camera yaws past
    # the gantry. Zoom-in is still available. This never moves a first person eye.
    s=patch(s, 'Camera->SetFieldOfView(52+BerthFovExtra);','''const double FrameWidth=FMath::Min(3220.,double(Distance));
    const double Fitted=FlightCameraCandidate?FMath::Clamp(
        FMath::RadiansToDegrees(2.*FMath::Atan(.48773259*FrameWidth/FMath::Max(OrbitArm,1200.))),52.,84.):52.;
    Camera->SetFieldOfView(float(FMath::Max(52.+double(BerthFovExtra),Fitted)));''')
    write(file,s)
