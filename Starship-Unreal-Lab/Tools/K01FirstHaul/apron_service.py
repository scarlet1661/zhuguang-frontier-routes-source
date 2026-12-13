"""Sealed store lift, through transfer trolley and bonded goods. Same door logic."""
def forming(src,unit,patch):
    k='    void build(){\n        rail();'
    src=patch(src,k,unit('rail_carrier.inl')+'\n'+k)
    src=patch(src,'if(Hand<0.)registerDesk();else warehouse();','if(Hand<0.){registerDesk();bonded();}else warehouse();')
    k='            skin(Frost,0,s*.737,1.569,.065,.252,.283,.018,.015);\n        }\n'
    src=patch(src,k,k+'        transitBin();\n')
    return src
def install(read,write,unit,patch,version):
    f='WayfarerHangarSigns.cpp'
    s=forming(read(f),unit,patch)
    def swap(a,b):
        nonlocal s
        s=patch(s,a,b)
    swap('WFEconomy::PortName(Port.Id),{-4729,688,631}', 'TEXT("内侧闸"),{-4729,688,631}')
    swap('WFEconomy::PortName(Port.Id),{4744,-680,24}', 'WFEconomy::PortName(Port.Id)+TEXT("  ·  出港"),{4744,-680,24}')
    swap('444,462,478,496,512})retire(part);','444,462,478,496,512,625,628,631,634,637,640,689,692,695})retire(part);')
    # The front of a working, moving lift. Same rig as the original.
    mark='for(double s:{-1.,1.}){\n    Metal Rib;'
    swap(mark,'''{
    auto* Slat=CastPart(stationOffset+686);
    if(!Slat||!Slat->GetAttachParent())return false;
    auto Matrix=Slat->GetComponentTransform().GetRelativeTransform(Room->GetComponentTransform());
    if(!Slat->CalcBounds(Matrix).Origin.Equals({0,2435.,81.},1.))return false;
    Metal GateFront;
    SlipHouse lift(GateFront,1.,zone);lift.shutter();
    auto* Guard=GateFront.mount(Owner,Slat->GetAttachParent(),Room,Pal,TEXT("StoreLift"));
    Guard->SetCastShadow(true);
    Slat->SetMaterial(0,Pal[HardSteel]);
}
'''+mark)
    # Translate with the track, below the two amber work lamps.
    mark='    Owner.DockTransit.Add(Travel);'
    swap(mark,mark+'''
    auto* Sweep=NewObject<USpotLightComponent>(&Owner);
    Owner.AddInstanceComponent(Sweep);
    Sweep->SetMobility(EComponentMobility::Movable);
    Sweep->SetupAttachment(Travel);
    Sweep->SetRelativeLocationAndRotation({0.,s*1880.,406.},V3(0.,-.285*s,-1.).Rotation());
    Sweep->SetUseInverseSquaredFalloff(true);Sweep->SetIntensityUnits(ELightUnits::Candelas);
    Sweep->SetSourceRadius(13.f);Sweep->SetSoftSourceRadius(20.f);Sweep->SetSourceLength(85.f);
    Sweep->SetLightColor(heat?FLinearColor(1.f,.521f,.19f):bay?FLinearColor(.416f,.795f,1.f):FLinearColor(.91f,1.f,.53f));
    Sweep->SetIntensity(467.f); Sweep->SetAttenuationRadius(815.f);
    Sweep->SetInnerConeAngle(8.f); Sweep->SetOuterConeAngle(33.f);
    Sweep->SetCastShadows(false);
    Sweep->RegisterComponent();
    // The main inspection pools are tied to the two illuminated heads
    // over the service walk. Cut across the flanks, never through the deck.
    auto* Work=NewObject<USpotLightComponent>(&Owner);
    Owner.AddInstanceComponent(Work);
    Work->SetMobility(EComponentMobility::Movable);
    Work->SetupAttachment(Room);
    V3 Origin(s<0.?533.:-1599.,1872.*s,1015.);
    V3 Hit(s<0.?-220.:124.,s*431.,56.);
    Work->SetRelativeLocationAndRotation(Origin,(Hit-Origin).Rotation());
    Work->SetUseInverseSquaredFalloff(true);
    Work->SetIntensityUnits(ELightUnits::Candelas);
    Work->SetSourceRadius(32.f);Work->SetSoftSourceRadius(56.f);Work->SetSourceLength(207.f);
    Work->SetLightColor(s<0.?FLinearColor(.58f,.805f,1.f):heat?FLinearColor(1.f,.704f,.396f):bay?FLinearColor(.788f,.89f,1.f):FLinearColor(1.f,.895f,.51f));
    Work->SetIntensity(s<0.?1391.f:2475.f); Work->SetAttenuationRadius(s<0.?2371.f:3067.f);
    Work->SetInnerConeAngle(8.f); Work->SetOuterConeAngle(s<0.?35.f:28.f);
    Work->SetCastShadows(true);
    Work->RegisterComponent();''')
    swap('    sweepStop(1795.,538.,1553.);','    sweepStop(1795.,410.,1553.);')
    write(f,s)
