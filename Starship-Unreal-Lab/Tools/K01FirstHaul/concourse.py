"""Reveal the neighbouring locks while the player is still inside.
The gate is a visual replacement on the driven leaves. The frame, stowage,
pressure state, collisions and warehouse animation remain authoritative.
"""
def portlight(s,unit,patch):
    a=s.index('static void leaf(Metal&')
    b=s.index('// The machined aperture',a)
    s=s[:a]+unit('portlight.inl')+'\n'+s[b:]
    a=s.index('            Metal Carriage;')
    b=s.index('            auto* TailSheet=',a)
    s=s[:a]+'''            // Retire the opaque models with the former leaf, never
            // the actual moving origin or its collision envelope.
            TArray<USceneComponent*> RetiredSheet;
            Valve->GetChildrenComponents(true,RetiredSheet);
            for(auto* Old:RetiredSheet)if(auto* Shape=Cast<UPrimitiveComponent>(Old)){
                Shape->SetCastShadow(false);
                Shape->SetVisibility(false,false);Shape->SetHiddenInGame(true,false);
            }
            Metal Carriage;
            const bool FarmBay=Port.Id==TEXT("meadow")&&Side==1;
            TerminalLight Assembly(Carriage);
            Assembly.build(Side,FarmBay);
            if(FarmBay)
                Owner.FarmNotice=plate(Owner,Valve,Room,Font,TEXT("三号温室"),{4744,680,24},{-1,0,0},916,160,{1.f,.83f,.42f,1});
'''+s[b:]
    s=patch(s,'    for(auto& Port:Stations){','''    auto* Laminate=facing(Owner,{.046f,.079f,.094f},{.009f,.026f,.034f},.19f,.26f,.074f);
    if(!Laminate)return false;
    for(auto& Port:Stations){''')
    s=patch(s,'Carriage.mount(Owner,Valve,Room,Finish,', '''UMaterialInterface* DoorSet[Count];
            for(int k=0;k<Count;++k)DoorSet[k]=k==Glass?Laminate:Finish[k];
            Carriage.mount(Owner,Valve,Room,DoorSet,''')
    return patch(s,'{4742,-688,640},{-1,0,0},670,205','{4744,-680,24},{-1,0,0},916,160')

def install(read,write,unit,patch,version):
    name='WayfarerHangarSigns.cpp'
    s=portlight(read(name),unit,patch)
    needle='UPrimitiveComponent* dawn(AWayfarerWorld& Owner,USceneComponent* Base,int Row){'
    s=patch(s,needle,unit('tramway.inl')+'''
void lineProfile(FVector& Start,FVector& Direction){
    Metal empty;HighLine transit(empty);
    Start=transit.at(151.,0.,-31.47);Direction=transit.run;
}
'''+needle)
    s=patch(s,'else if(Row==1){Crown H(M);H.berthHouse();H.headstock(false);}', '''else if(Row==1){Crown H(M);H.berthHouse();H.headstock(false);}
    else if(Row==2){HighLine road(M);road.viaduct();}
    else if(Row==3){HighLine train(M);train.coach();}''')
    s=patch(s,'Exterior?TEXT("HavenDistrict"):TEXT("HavenPiers")',
             'Exterior?TEXT("HavenDistrict"):Row==1?TEXT("HavenPiers"):Row==2?TEXT("CivicLine"):TEXT("PassengerCar")')
    match='|| !FCString::Strcmp(TagName,TEXT("SunHouse"))'
    assert s.count(match)==2
    s=s.replace(match,'|| !FCString::Strcmp(TagName,TEXT("CivicLine")) || !FCString::Strcmp(TagName,TEXT("PassengerCar")) '+match)
    write(name,s)
    name='WayfarerNearStations.h'
    s=patch(read(name),'double RailTime=0.,RailX=68.;','''double RailTime=0.,RailX=68.;
        FVector TramStart=FVector::ZeroVector,TramAxis=FVector::ZeroVector;''')
    write(name,s)
    name='WayfarerNearStations.cpp'
    s=patch(read(name),'UPrimitiveComponent* dawn(AWayfarerWorld&,USceneComponent*,int);','''UPrimitiveComponent* dawn(AWayfarerWorld&,USceneComponent*,int);
    void lineProfile(FVector&,FVector&);''')
    s=patch(s,'for(int layer=0;layer<2;layer++){','for(int layer=0;layer<4;layer++){')
    s=patch(s,'G.Insulation.Add(Block);','''G.Insulation.Add(Block);
            if(layer==3){
                WFBerth::lineProfile(G.TramStart,G.TramAxis);
                G.Trolley=Block;
                G.RailTime=5.25;G.RailX=85.-85.*FMath::Cos(UE_DOUBLE_PI*G.RailTime/15.);
                Block->SetRelativeLocation(AWayfarerWorld::Port(G.Id)+(G.TramStart+G.TramAxis*G.RailX)*100.);
            }''')
    s=patch(s,'                const FQuat Tilt=FRotator(5.15,-13.7,-6.5).Quaternion();','''                if(Id==TEXT("haven")){
                    const auto Here=(Position-Centre)*.01;
                    // Clear the whole crossing, not just the next time step.
                    // The clearance includes the swept car ends and a K01 hull.
                    if(FMath::PointDistToSegment(Here,G.TramStart-G.TramAxis*26.,G.TramStart+G.TramAxis*196.)>36.){
                        G.RailTime=FMath::Fmod(G.RailTime+FMath::Min(Seconds,.1f),39.);
                        bool Leaving=G.RailTime<19.5;
                        const double Phase=FMath::Clamp((G.RailTime-(Leaving?0.:19.5))/15.,0.,1.);
                        const double Offset=85.+(Leaving?-85.:85.)*FMath::Cos(UE_DOUBLE_PI*Phase);
                        if(FMath::Abs(G.RailX-Offset)>.00001){
                            G.RailX=Offset;
                            Coach->SetRelativeLocation(Centre+(G.TramStart+G.TramAxis*G.RailX)*100.);
                        }
                    }
                    continue;
                }
                const FQuat Tilt=FRotator(5.15,-13.7,-6.5).Quaternion();''')
    write(name,s)
