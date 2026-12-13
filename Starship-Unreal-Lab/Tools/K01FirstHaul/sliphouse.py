"""Retire the bare slab/slat assembly. Keep all port, floor and moving datums."""
def install(read,write,unit,patch,version):
    name='WayfarerHangarSigns.cpp'
    src=read(name)
    idx=src.index('static bool outfit(')
    src=src[:idx]+unit('sliphouse.inl')+'\n'+src[idx:]
    src=patch(src, '    auto CastPart=[&](int32 Number){',
        '''    auto* ApronStock=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulApron/M_Apron.M_Apron"));
    auto CastPart=[&](int32 Number){''')
    # The loading shutter still has full travel. Remove the second written
    # warehouse label; the sign on the original jamb now has a new folded seat.
    begin=src.index('            W(Primer,427,61,149,228,')
    stop=src.index('            Fixed.place({0,3049,0}',begin)
    src=src[:begin]+src[stop:]
    begin=src.index('        // Boxed guide sock on the fixed wall')
    stop=src.index('        // Destination on the continuous lintel.',begin)
    src=src[:begin]+'    }\n'+unit('lock_fit.inl')+'\n'+src[stop:]
    # The old label coordinates stay as hard references for all three loaded
    # world pieces. Move only the on-screen component to its new seat.
    for before,after in [('620,124,{900,0,0}', '620,124,{0,352.,-279.9}'),
                       ('{0,-1,0},340,85}', '{0,-1,0},340,85,{0,-281.52,33.1}}')]:
        assert src.count(before)==3
        src=src.replace(before,after)
    write(name,src)
    name='WayfarerWorld.h'
    s=patch(read(name),'    TSet<FName> InnerGateNodes;', '''    TArray<TWeakObjectPtr<USceneComponent>> DockTransit;
    double TransitClock=0.;
    TSet<FName> InnerGateNodes;''')
    write(name,s)
    name='WayfarerWorld.cpp'
    s=read(name)
    s=s[:s.index('    auto* GalleryAsset=')]+s[s.index('    Hangars=Data->GetArrayField'):]
    mark='    if(!Ready)return;\n    for(auto V:Hangars)'
    s=patch(s,mark,'''    if(!Ready)return;
    TransitClock=FMath::Fmod(TransitClock+FMath::Max(0.,double(Delta)),32768.);
    for(int32 I=0;I<DockTransit.Num();++I)if(auto* Car=DockTransit[I].Get()){
        if(!Car->IsVisible()||Car->bHiddenInGame)continue;
        double x=FMath::Fmod(TransitClock*(I%2?.032:.029)+.319*I+.21,2.);
        double t=FMath::Clamp(((x>1.?2.-x:x)-.10)*1.25,0.,1.);
        double travel=FMath::Cos(UE_PI*t);
        Car->SetRelativeLocation({travel*3989.,0.,0.});
    }
    for(auto V:Hangars)''')
    write(name,s)
    name='WayfarerClientHUD.cpp'
    s=read(name)
    # The old y=2437 was behind the hinge but 2 cm INSIDE the travelling
    # shutter's 2429..2441 cm envelope. The side mounts are 15 cm behind it.
    s=patch(s,'FVector(-237.*Cross,2437.,173.)','FVector(-176.*Cross,2458.,218.)')
    s=patch(s,'    const double CentreX=InRack*(33.*Cross+Extension*.33);',
        '''    const double CentreX=InRack*(69.*Cross+Extension*.145);''')
    s=patch(s,'const double CentreZ=-89.;','const double CentreZ=-66.;')
    s=patch(s,'Feed->FOVAngle=Receiving?76.f:', 'Feed->FOVAngle=Receiving?74.f:')
    write(name,s)
