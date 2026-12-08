"""Bind existing diagnostic/pump/storage actions to the C03 cabin surfaces."""
from pathlib import Path

def compose(data, bindings, lab, read):
    def edit(name, old, new):
        if name not in data:data[name]=(lab/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'/name).read_text('utf-8-sig')
        assert data[name].count(old)==1,(name,old)
        data[name]=data[name].replace(old,new,1)
    h='Public/WayfarerGameplay.h'
    edit(h,'    bool Aboard() const {return FMath::Abs(Feet.X)<3&&Feet.Y>-.8f&&FMath::Abs(Feet.Z)<11;}',
         '''    // Physical ship configuration only; these anchors are never persisted.
    TMap<FString,FVector3f> VesselStations;
    TOptional<FBox> VesselAboardArea;
    const TMap<FString,FVector3f>& StationPoints() const {return VesselAboardArea.IsSet()?VesselStations:Stations();}
    bool Aboard() const {return VesselAboardArea.IsSet()?VesselAboardArea->IsInsideOrOn(FVector(Feet)):FMath::Abs(Feet.X)<3&&Feet.Y>-.8f&&FMath::Abs(Feet.Z)<11;}''')
    g='Private/WayfarerGameplay.cpp'
    edit(g,'const auto* Point=Stations().Find(Id);','const auto* Point=StationPoints().Find(Id);')
    edit(g,'for(const auto& Station:Stations()){','for(const auto& Station:StationPoints()){')
    c='Private/WayfarerCabinPresentation.cpp'
    edit(c,'Normal=Vec(A(P->Data,"normal"));return true;}',
         'Normal=Vec(A(P->Data,"normal"));if(VesselInstruments){Point=GetActorTransform().TransformPosition(Point);Normal=GetActorTransform().TransformVectorNoScale(Normal);}return true;}')
    edit(c,'Point=Vec(A(P->Data,"position"));return true;}',
         'Point=Vec(A(P->Data,"position"));if(VesselInstruments)Point=GetActorTransform().TransformPosition(Point);return true;}')
    edit(c,'if(VesselInstruments){ApplyInstruments(Game,Delta,BoardingExtension);return;}',
         '''if(VesselInstruments){
        const auto Projection=ApplyInstruments(Game,Delta,BoardingExtension);
        for(const auto& Device:WFUI226::Devices(Game,Projection))
            if(Texts.Contains(TEXT("terminal_")+Device.Id))PresentDevice(Device);
        return;
    }''')
    edit(c,'||A(Bindings,"screens").Num()!=3','||(A(Bindings,"screens").Num()!=3&&A(Bindings,"screens").Num()!=6)')
    edit(c,'!In(Key,{"instrument0","instrument1","instrument2"})',
         '!In(Key,{"instrument0","instrument1","instrument2","terminal_engineering","terminal_pump","terminal_equipment"})')
    edit(c,'        Keys.Add(Key);\n    }\n    Font=LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/FreightArt132/HarmonyOSSans.HarmonyOSSans"));if(!Font)return false;',
         '''        Keys.Add(Key);
    }
    for(const auto Key:{TEXT("instrument0"),TEXT("instrument1"),TEXT("instrument2")})if(!Keys.Contains(Key))return false;
    Font=LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/FreightArt132/HarmonyOSSans.HarmonyOSSans"));if(!Font)return false;''')
    i='Private/WayfarerInteraction.cpp'
    edit(i,'// C03 has no bound wall terminals yet. Never expose ghost K01 stations.\n        return false;',
         '// Only the currently mounted ship surfaces can be interacted with.\n        return Cabin&&Cabin->ScreenSurface(Id,Point,Normal);')
    edit(i,'        if(Player->InVesselSeatRange())Consider(TEXT("seat"));',
         '''        if(Player->InVesselSeatRange())Consider(TEXT("seat"));
        for(const auto& Station:Game->StationPoints())if(Game->StationInRange(Station.Key))Consider(Station.Key);''')
    b='Private/WayfarerVesselBinding.h'
    edit(b,'    void ConfigureEngineer(AWayfarerEngineerPawn& Worker) const;',
         '''    void ConfigureEngineer(AWayfarerEngineerPawn& Worker) const;
    bool ServiceStation(const FString& Id,FVector& Feet,FVector& Contact,double& Yaw) const;''')
    edit(b,'    void Activate(FPrepared& Prepared);','    void Activate(FPrepared& Prepared);\n    void UpdateServiceAnchors();')
    b='Private/WayfarerVesselBinding.cpp'
    edit(b,'    Previous.Reset();PlacePlayer();','    UpdateServiceAnchors();Previous.Reset();PlacePlayer();')
    edit(b,'    R.Game->Feet.Y+=float(DeltaZ*.01);','    R.Game->Feet.Y+=float(DeltaZ*.01);\n    UpdateServiceAnchors();')
    data[b]+='''
bool FWayfarerVesselBinding::ServiceStation(const FString& Id,FVector& Feet,FVector& Contact,double& Yaw) const
{
    if(!IsC03())return false;const auto D=M(M(Bindings,"services"),TCHAR_TO_UTF8(*Id));if(!D)return false;
    const auto Frame=Scene->Actor()->GetActorTransform();
    Feet=Frame.TransformPosition(Vec(A(D,"feet")));Contact=Frame.TransformPosition(Vec(A(D,"contact")));
    Yaw=N(D,"yaw")+Frame.Rotator().Yaw;return true;
}
void FWayfarerVesselBinding::UpdateServiceAnchors()
{
    auto& G=*R.Game;G.VesselStations.Empty();G.VesselAboardArea.Reset();if(!IsC03())return;
    for(const auto Id:{TEXT("engineering"),TEXT("pump"),TEXT("equipment")}){
        FVector Feet,Contact;double Yaw;if(ServiceStation(Id,Feet,Contact,Yaw))G.VesselStations.Add(Id,FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f);
    }
    const auto Frame=Scene->Actor()->GetActorTransform();
    const auto Lo=Frame.TransformPosition(FVector(-1500,-430,-40)),Hi=Frame.TransformPosition(FVector(1020,430,330));
    G.VesselAboardArea=FBox(FVector(Lo.Y,Lo.Z,Lo.X)*.01,FVector(Hi.Y,Hi.Z,Hi.X)*.01);
}
'''
    p='Private/WayfarerEngineerPawn.cpp'
    edit(p,'#include "WayfarerEngineerPawn.h"','#include "WayfarerEngineerPawn.h"\n#include "WayfarerVesselBinding.h"')
    edit(p,'auto F=FWayfarerGameplay::Stations().Find(Id);if(!F)return false;',
         'if(!Runtime||!Runtime->Game)return false;auto F=Runtime->Game->StationPoints().Find(Id);if(!F)return false;')
    edit(p,'auto Desired=AWayfarerMechanisms::Unity(F->X,0,F->Z);',
         'auto Desired=AWayfarerMechanisms::Unity(F->X,F->Y,F->Z);')
    edit(p,'    return AdvanceAtService(Dt,FVector(-813.482,141.669,1.730),FVector(-839.500,189.549,125.730),95.625,Returning,Authorized);',
         '''    if(Runtime&&Runtime->VesselBinding&&Runtime->VesselBinding->IsC03()){
        FVector Feet,Contact;double Yaw;
        if(!Runtime->VesselBinding->ServiceStation(TEXT("engineering"),Feet,Contact,Yaw)){FreezePresentation();return false;}
        return AdvanceAtService(Dt,Feet,Contact,Yaw,Returning,Authorized);
    }
    return AdvanceAtService(Dt,FVector(-813.482,141.669,1.730),FVector(-839.500,189.549,125.730),95.625,Returning,Authorized);''')
    edit('Private/WayfarerInterface226.cpp','if(WFPumpStock::Active(D)){const auto E=M(D,"economy");',
         'if(WFPumpStock::Owned(D)){const auto E=M(D,"economy");')
    edit('Private/WayfarerInterface231.cpp','if(D.Id==TEXT("equipment")&&!WFPumpStock::Active(Data))',
         'if(D.Id==TEXT("equipment")&&!WFPumpStock::Owned(Data))')
    author=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p3-cockpit-r1/data/surface-bindings.json'
    surfaces=read(author)['coolingServiceScreens']
    sites=read(lab/'Automation/Evidence/Vessel458/sites.json')['sites']
    services={}
    for name,id in [('cooling_a','engineering'),('cooling_b','pump')]:
        d=surfaces[name] if isinstance(surfaces,dict) else next(x for x in surfaces if x['id']==name)
        bindings['instruments']['screens'].append(dict(key='terminal_'+id,position=d['nativeSuggestion']['locationCm'],normal=d['normal'],up=d['up'],width=54,height=27))
        s=sites[name];services[id]=dict(feet=s['stand']['positionUECm'],contact=s['contact']['pointUECm'],yaw=s['stand']['yawDeg'])
    # Existing closed parts shelf, front-mounted UI. No imaginary open locker or new mesh.
    bindings['instruments']['screens'].append(dict(key='terminal_equipment',position=[60,-339.8,95],normal=[0,1,0],up=[0,0,1],width=60,height=30))
    services['equipment']=dict(feet=[60,-290,-30],contact=[60,-340,95],yaw=-90)
    bindings['services']=services

