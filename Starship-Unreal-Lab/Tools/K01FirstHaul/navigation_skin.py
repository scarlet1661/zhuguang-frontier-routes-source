"""The approaching ship can leave the flight path. Keep the rail, cargo
and accessible openings physical for hand flight as well as autopilot."""
from isolate import LAB,digest

def install(read,write,unit,patch,version):
    file=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-firsthaul-aquifer-09/glasshouse.inl'
    assert digest(file)=='9577d74bca21a3620debb53e40e0e14c86537fa4229bffada5ca4e1aab1482b4'
    name='WayfarerHangarSigns.cpp'
    s=read(name)
    a='UPrimitiveComponent* plant(AWayfarerWorld& Owner,USceneComponent* Base,int First){'
    s=patch(s,a,'static void aquifer(Metal& M);\n'+a)
    b='auto C=Frame.mount(Owner,Base,Base,Fin,TEXT("CollectorLouvre"));'
    s=patch(s,b,'if(!First)aquifer(Frame);\n    '+b)
    s=patch(s,'struct TransferArc : OrbitPier{',file.read_text('utf-8-sig')+'\nstruct TransferArc : OrbitPier{')
    write(name,s)
    name='WayfarerNearStations.h'
    a='    void Reset();'
    s=patch(read(name),a,"""    struct FSurfaceStrip {
        TWeakObjectPtr<class UPrimitiveComponent> Ref;
        int32 Section=0,Count=0;
        TArray<FBox> Range,Group;
    };
    bool PierClear(const FString& Id,const FVector Start,const FVector End,const FQuat Rotation,const FVector Half) const;
"""+a)
    s=patch(s,'TArray<TWeakObjectPtr<class UPrimitiveComponent>> Insulation;',"""TArray<TWeakObjectPtr<class UPrimitiveComponent>> Insulation;
        TArray<FSurfaceStrip> Skin;""")
    write(name,s)
    name='WayfarerNearStations.cpp'
    cb=patch(unit('pier_surface.inl'),'// K01_INTERVAL',unit('traffic_interval.inl'))
    s=patch(read(name),'using namespace WFData;','#include "ProceduralMeshComponent.h"\nusing namespace WFData;\n'+cb+'\n')
    s=patch(s,'    G.Ready=true;','''    for(auto& Node:G.Insulation)K01PortTraffic::cache(Node.Get(),G.Skin);
    G.Ready=true;''')
    s=patch(s,'G.Insulation.Reset();','G.Insulation.Reset();G.Skin.Reset();')
    s=patch(s,'{"charted",Matched}', '{"skin",G.Skin.Num()},{"charted",Matched}')
    write(name,s)
    name='WayfarerSurfacePort.cpp'
    a='FHitResult Hit;FCollisionObjectQueryParams Objects(ECC_WorldStatic);'
    s=patch(read(name),a,'''if(NearStations&&!NearStations->PierClear(To.SceneContext,Start,End,Frame.GetRotation()*A,Half+FVector(Inflation)))return false;
    '''+a)
    write(name,s)
