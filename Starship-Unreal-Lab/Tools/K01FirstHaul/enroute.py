"""Keep construction of the destination skyline out of the braking frame.
The game thread remains the only thread allowed to access UObjects or admit a
port. A streamed or interrupted journey can drop the CPU-only construction.
"""
def install(read,write,unit,patch,version):
    name='WayfarerHangarSigns.cpp'
    s=read(name)
    s='#include "Async/Async.h"\n'+s
    s=patch(s,'struct Metal{',unit('prefab.inl')+'\nstruct Metal{')
    start=s.index('    UProceduralMeshComponent* mount(')
    a=s.index('// A chart must be checked',start)
    b=s.index('Hull->ComponentTags.Add(TagName)',a)
    sub=s[a:b]
    sub=patch(sub,'Hull->ComponentTags.Add(TEXT("PlateRejected"));',
              'if(Pack)Pack->Valid=false;else Hull->ComponentTags.Add(TEXT("PlateRejected"));')
    sub=patch(sub,'}else Hull->ComponentTags.Add(TEXT("PlateRegistered"));',
              '}else if(Pack)Pack->Mapped=true;else Hull->ComponentTags.Add(TEXT("PlateRegistered"));')
    sub=patch(sub,'Hull->bUseAsOccluder=false;','')
    sub=patch(sub,'Hull->SetMaterial(Index,Palette[i]);','if(!Pack)Hull->SetMaterial(Index,Palette[i]);')
    sub=patch(sub,'Hull->CreateMeshSection(Index++,S0.Vertex,',
              'if(Pack)Pack->copy(S0,i,Returns,Registers[i]);else Hull->CreateMeshSection(Index++,S0.Vertex,')
    sub='    void form(const TCHAR* TagName,FlatPack* Pack,UProceduralMeshComponent* Hull,UMaterialInterface** Palette){\n        '+sub+'}\n'
    begin=patch(s[start:a],'const TCHAR* TagName){','const TCHAR* TagName,FlatPack* Pack=nullptr){')
    body='''Hull->bUseAsOccluder=false;
        if(Pack)Pack->attach(Hull,Palette);
        else form(TagName,nullptr,Hull,Palette);
        '''
    s=s[:start]+sub+begin+body+s[b:]
    start=s.index('UPrimitiveComponent* dawn(')
    s=s[:start]+unit('voyage_yard.inl')+'\n'+s[start:]
    s=patch(s,'USceneComponent* Base,int Row){','USceneComponent* Base,int Row,Shipyard* Stock){')
    s=patch(s,'if(Exterior){Crown H(M);H.customs();H.station();H.commonDecks();}',
              '''FlatPack* Pack=nullptr;
    if(Stock&&Row<=1){Pack=Row==0?&Stock->City:&Stock->Track;}
    else if(Exterior){Crown H(M);H.customs();H.station();H.commonDecks();}''')
    s=patch(s,'TEXT("CivicLine"):TEXT("PassengerCar"));','TEXT("CivicLine"):TEXT("PassengerCar"),Pack);')
    s=patch(s,'cropArc(AWayfarerWorld& Owner,USceneComponent* Base){',
              'cropArc(AWayfarerWorld& Owner,USceneComponent* Base,Shipyard* Stock){')
    s=patch(s,'Metal M;WFCultivationArc Batch(M);Batch.build();',
              'Metal M;if(!Stock){WFCultivationArc Batch(M);Batch.build();}')
    s=patch(s,'Base,Paint,TEXT("SunHouse"));','Base,Paint,TEXT("SunHouse"),Stock?&Stock->City:nullptr);')
    s=patch(s,'UPrimitiveComponent*& Overpass){','UPrimitiveComponent*& Overpass,Shipyard* Stock){')
    s=patch(s,'ObserverCity City(M);City.build();','if(!Stock){ObserverCity City(M);City.build();}')
    s=patch(s,'Metal Rail;ShipmentArm Arm(Rail);Arm.build();',
              'Metal Rail;if(!Stock){ShipmentArm Arm(Rail);Arm.build();}')
    for k,field in [('Mooring','Track'),('RelayEquipment','City')]:
        s=patch(s,f'Base,Paint,TEXT("{k}"));',f'Base,Paint,TEXT("{k}"),Stock?&Stock->{field}:nullptr);')
    write(name,s)

    name='WayfarerNearStations.h'
    s=patch(read(name),'class UStaticMeshComponent;', '''namespace WFBerth { struct Shipyard; }
class UStaticMeshComponent;''')
    s=patch(s,'    void Update(const FString& Id,','''    void ScheduleArrival(const FString& Id);
    void Update(const FString& Id,''')
    s=patch(s,'TSharedPtr<FStreamableHandle> Handle;','''TSharedPtr<FStreamableHandle> Handle;
        TSharedPtr<WFBerth::Shipyard,ESPMode::ThreadSafe> Delivery;
        bool Stowed=false;''')
    write(name,s)
    name='WayfarerNearStations.cpp'
    s=patch(read(name),'namespace WFBerth {','''namespace WFBerth {
using Yard=TSharedPtr<Shipyard,ESPMode::ThreadSafe>;
void shipAhead(Yard&,const FString&);
bool underway(const Yard&);
bool usable(const Yard&);''')
    for fn in ('cropArc','relayEquipment','dawn'):
        k=s.index('UPrimitiveComponent* '+fn+'(')
        k=s.index(');',k)
        s=s[:k]+',Shipyard*'+s[k:]
    s=patch(s,'void UWayfarerNearStations::Request(FGroup& G)', '''void UWayfarerNearStations::ScheduleArrival(const FString& Id)
{
    auto* G=Groups.Find(Id);
    if(!G||!G->Failure.IsEmpty()||G->Id==ActiveId)return;
    Request(*G);
    if(G->Handle&&!G->Ready&&!G->Delivery)WFBerth::shipAhead(G->Delivery,Id);
}
void UWayfarerNearStations::Request(FGroup& G)''')
    s=patch(s,'auto Font=Cast<UFont>(FSoftObjectPath(FontPath).ResolveObject());',
              '''if(WFBerth::underway(G.Delivery))return;
    if(!WFBerth::usable(G.Delivery)){G.Failure=TEXT("invalid_approach_kit");return;}
    auto Font=Cast<UFont>(FSoftObjectPath(FontPath).ResolveObject());''')
    for old in ('ParentFrame,layer);','ParentFrame,Tram,Track,Link);',
                'auto* House=WFBerth::cropArc(*CastChecked<AWayfarerWorld>(GetOwner()),ParentFrame);'):
        s=patch(s,old,old[:-2]+',G.Delivery.Get());')
    s=patch(s,'G.Ready=true;', '''G.Stowed=G.Delivery.IsValid(); G.Delivery.Reset();
    G.Ready=true;''')
    s=patch(s,'G.Ready=false;G.Near=false;Show(G);','G.Delivery.Reset();G.Stowed=false;G.Ready=false;G.Near=false;Show(G);')
    s=patch(s,'{"charted",Matched}', '{"prebuilt",G.Stowed},{"charted",Matched}')
    write(name,s)

    name='WayfarerWorldStellar.cpp'
    s=patch(read(name),'if(NearStations)NearStations->Update(SpacePresentation.LocalContext,','''if(NearStations && SpacePresentation.Valid && Game.Started && !Game.Paused){
        const auto& Travel=SpacePresentation.Transit;
        if((Travel.QuantumPhase==TEXT("cruise") && Travel.PhaseSeconds>1.5)||Travel.Phase==TEXT("exit"))
            NearStations->ScheduleArrival(Travel.Destination);
    }
    if(NearStations)NearStations->Update(SpacePresentation.LocalContext,''')
    write(name,s)
