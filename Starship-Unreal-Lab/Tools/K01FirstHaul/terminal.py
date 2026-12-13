"""The moving work on the left bank is part of the station's reference frame."""
def install(read,write,unit,patch,version):
    from terminal_check import payload
    name='WayfarerHangarSigns.cpp'
    s=read(name)
    slot='UPrimitiveComponent* relayEquipment(AWayfarerWorld& Owner,USceneComponent* Base)'
    s=patch(s,slot,unit('spur.inl')+'\n'+payload()+'\n'+slot[:-1]+',UPrimitiveComponent*& Tram)')
    slot='TransferArc Link(M);Link.crest();'
    s=patch(s,slot,slot+"""
    ShipmentArm Arm(M);Arm.build();
    Metal Car;
    portLighter(Car,true,true);
    Tram=Car.mount(Owner,Base,Base,Paint,TEXT("PortLighter"));
    Tram->SetRelativeLocation(AWayfarerWorld::Port(TEXT("relay"))+FVector(6800.,-9200.,700.));
    Tram->SetVisibility(false);Tram->SetHiddenInGame(true);
""")
    k='!FCString::Strcmp(TagName,TEXT("RelayEquipment")) ||'
    s=patch(s,k,k+'\n                          !FCString::Strcmp(TagName,TEXT("PortLighter")) ||')
    if int(version[8:])>=77:
        from weighbridge import grade
        s=grade(s,patch,unit)
    if int(version[8:])>=78:
        from tower_build import art
        s=art(s,patch,unit)
    write(name,s)
    name='WayfarerNearStations.h'
    s=patch(read(name),'FVector NavigationPositionCm);','FVector NavigationPositionCm,float Seconds=0.f);')
    k='TArray<TWeakObjectPtr<class UPrimitiveComponent>> Insulation;'
    s=patch(s,k,k+"""
        TWeakObjectPtr<class UPrimitiveComponent> Trolley;
        double RailTime=0.,RailX=68.;
        uint64 LastMove=MAX_uint64;""")
    write(name,s)
    name='WayfarerNearStations.cpp'
    s=patch(read(name),'relayEquipment(AWayfarerWorld&,USceneComponent*);','relayEquipment(AWayfarerWorld&,USceneComponent*,UPrimitiveComponent*&);')
    s=patch(s,'auto Panel=WFBerth::relayEquipment(*CastChecked<AWayfarerWorld>(GetOwner()),ParentFrame);','UPrimitiveComponent* Tram=nullptr;\n        auto Panel=WFBerth::relayEquipment(*CastChecked<AWayfarerWorld>(GetOwner()),ParentFrame,Tram);')
    k='if(!Panel){G.Failure=TEXT("relay_setup");return;}'
    s=patch(s,k,k+'\n        G.Insulation.Add(Tram);G.Trolley=Tram;G.RailTime=0.;G.RailX=68.;')
    s=patch(s,'G.Insulation.Reset();','G.Insulation.Reset();G.Trolley.Reset();')
    s=patch(s,'bool Enabled,FVector Position)','bool Enabled,FVector Position,float Seconds)')
    k='Complete(G);Show(G);'
    s=patch(s,k,k+"""
        // Both ends of the shuttle stop for four seconds. Absolute orbital
        // coordinates stay on ParentFrame, including during the berth turn.
        if(Current&&G.Ready&&G.Near&&Seconds>0.f&&G.LastMove!=GFrameCounter){
            if(auto* Coach=G.Trolley.Get()){
                G.LastMove=GFrameCounter;
                const FVector Centre=AWayfarerWorld::Port(Id);
                const FVector P=(Position-Centre)*.01;
                const bool Obstructed=P.X>22.&&P.X<272.&&FMath::Abs(P.Y+92.)<26.&&FMath::Abs(P.Z-7.)<24.;
                if(!Obstructed){
                    G.RailTime=FMath::Fmod(G.RailTime+FMath::Min(Seconds,.1f),42.);
                    const bool Out=G.RailTime<21.;
                    const double a=FMath::Clamp((Out?G.RailTime:G.RailTime-21.)/17.,0.,1.);
                    const double Pos=145.+(Out?-77.:77.)*FMath::Cos(UE_DOUBLE_PI*a);
                    if(FMath::Abs(G.RailX-Pos)>.00001){
                        G.RailX=Pos;Coach->SetRelativeLocation(Centre+FVector(Pos*100.,-9200.,700.));
                    }
                }
            }
        }""")
    s=patch(s,'{"contacts",C}', '{"contacts",C},{"shuttle",G.RailX}')
    if int(version[8:])>=77:
        from weighbridge import routine
        s=routine(s,patch)
    if int(version[8:])>=78:
        s=patch(s,'FRotator(5.45,0.,-6.5)','FRotator(5.15,-13.7,-6.5)')
    write(name,s)
    name='WayfarerWorldStellar.cpp'
    s=patch(read(name),'#include "WayfarerNearStations.h"','#include "WayfarerNearStations.h"\n#include "Engine/World.h"')
    s=patch(s,'Game.NavigationPosition());','Game.NavigationPosition(),Game.Started&&!Game.Paused ? GetWorld()->GetDeltaSeconds():0.f);')
    write(name,s)
    if int(version[8:])>=77:
        name='WayfarerWorldReference.cpp'
        write(name,patch(read(name),'DeepSpaceStarGain*Transmission','DeepSpaceStarGain*Transmission*.57f'))
