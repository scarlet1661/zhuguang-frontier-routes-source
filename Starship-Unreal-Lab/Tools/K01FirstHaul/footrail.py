"""Use the same structural surface on the core and its windows.
A return carriage runs on its own clock. It cannot pass through a hull."""
DAWN_FINISH="""UMaterialInterface* Finish[Count]={
        metalFinish({.008f,.012f,.014f},.63f,.27f),
        metalFinish({.066f,.074f,.072f},.46f,.51f,{.002f,.0029f,.0036f}),
        metalFinish({.273f,.297f,.26f},.55f,.18f,{.0063f,.0067f,.0074f}),
        metalFinish({.672f,.603f,.456f},.48f,.11f,{.012f,.0116f,.0112f}),
        metalFinish({.295f,.31f,.321f},.371f,.62f,{.006f,.0062f,.0065f}),
        metalFinish({.885f,.283f,.032f},.472f,.14f,{.016f,.005f,.001f}),
        metalFinish({.021f,.082f,.158f},.281f,.38f,{.006f,.015f,.021f}),
        metalFinish({.716f,.57f,.318f},.37f,.12f,{1.767f,1.133f,.452f}),
        metalFinish({.451f,.67f,.718f},.41f,.13f,{.551f,.878f,.923f})
    };
"""

def install(read,write,unit,patch,version):
    file='WayfarerHangarSigns.cpp'
    s=read(file)
    i=s.index('UMaterialInterface* Finish[Count]={',s.index('UPrimitiveComponent* dawn('))
    j=s.index('    for(auto* q:Finish)',i)
    s=s[:i]+DAWN_FINISH+s[j:]
    s=patch(s,'UPrimitiveComponent*& Tram, UPrimitiveComponent*& Track){',
              'UPrimitiveComponent*& Tram, UPrimitiveComponent*& Track,UPrimitiveComponent*& Overpass){')
    s=patch(s,'    auto* Piece=M.mount(Owner,Base,Base,Paint,TEXT("RelayEquipment"));',
            """    Metal Cab;
    ObserverCity Carriage(Cab);
    Carriage.customsCab();
    Overpass=Cab.mount(Owner,Base,Base,Coach,TEXT("PassengerCar"));
    Overpass->SetRelativeLocation(AWayfarerWorld::Port(TEXT("relay"))+FVector(22200.,-4540.,2638.36));
    Overpass->SetHiddenInGame(true);Overpass->SetVisibility(false);
    auto* Piece=M.mount(Owner,Base,Base,Paint,TEXT("RelayEquipment"));""")
    write(file,s)
    hdr='WayfarerNearStations.h'
    s=read(hdr)
    s=patch(s,'TWeakObjectPtr<class UPrimitiveComponent> Trolley;',
                """TWeakObjectPtr<class UPrimitiveComponent> Trolley,Chain;
        double ChainTime=0.,ChainY=-45.4;""")
    write(hdr,s)
    src='WayfarerNearStations.cpp'
    s=read(src)
    s=patch(s,'relayEquipment(AWayfarerWorld&,USceneComponent*,UPrimitiveComponent*&,UPrimitiveComponent*&);',
              'relayEquipment(AWayfarerWorld&,USceneComponent*,UPrimitiveComponent*&,UPrimitiveComponent*&,UPrimitiveComponent*&);')
    s=patch(s,'*Tram=nullptr,*Track=nullptr;','*Tram=nullptr,*Track=nullptr,*Link=nullptr;')
    s=patch(s,'ParentFrame,Tram,Track);','ParentFrame,Tram,Track,Link);')
    s=patch(s,'G.Insulation.Add(Tram);','''G.Insulation.Add(Link);G.Chain=Link;G.ChainTime=0.;G.ChainY=-45.4;
        G.Insulation.Add(Tram);''')
    s=patch(s,'G.Trolley.Reset();','G.Trolley.Reset();G.Chain.Reset();')
    a='                const FQuat Tilt=FRotator(5.15,-13.7,-6.5).Quaternion();'
    s=patch(s,a,"""                if(auto* Bus=G.Chain.Get()){
                    auto pivot=[](double v){return FVector(222.,v,29.38+v*.066);};
                    if(FMath::PointDistToSegment((Position-Centre)*.01,pivot(-57.)-FVector(0,0,5.),pivot(57.)-FVector(0,0,5.))>17.5){
                        G.ChainTime=FMath::Fmod(G.ChainTime+FMath::Min(Seconds,.1f),34.);
                        const bool West=G.ChainTime<17.;
                        const double Trip=FMath::Clamp((G.ChainTime-(West?0.:17.))/13.,0.,1.);
                        const double D=(West?-45.4:45.4)*FMath::Cos(UE_DOUBLE_PI*Trip);
                        if(FMath::Abs(D-G.ChainY)>.00001){
                            G.ChainY=D;
                            Bus->SetRelativeLocation(Centre+pivot(D)*100.);
                        }
                    }
                }
"""+a)
    s=patch(s,'{"shuttle",G.RailX}', '{"shuttle",G.RailX},{"passenger",G.ChainY}')
    write(src,s)
