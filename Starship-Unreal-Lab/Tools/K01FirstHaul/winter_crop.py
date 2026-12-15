"""Range 3 insulated screens. The only in-port change during a job is work
lighting. Removing the insulation requires completion on another market tick.
The screen is attached to the window emitter but never alters its UV atlas."""
def equipment(s,parts,patch):
    start=s.index('struct WFCultivationArc : OrbitPier')
    mark=s.index('    void house(',start)
    s=s[:mark]+parts+'\n'+s[mark:]
    return patch(s,'house(1,.319,.634,15.6,11,Frost);',
                  'house(1,ThirdStart,ThirdEnd,ThirdRadius,ThirdCount,Frost);')

def apply(read,write,unit,patch,version):
    f='WayfarerWorld.h'
    k='    UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> ThirdCurtain;'
    write(f,patch(read(f),k,k+'''
    TWeakObjectPtr<UPrimitiveComponent> RangeInsulation;
    void UpdateBlanket(const FString& Phase);
    void SyncBlanket(){UpdateBlanket(GreenhousePhase);}'''))

    f='WayfarerHangarSigns.cpp'
    s=equipment(read(f),unit('ridge_blinds.inl'),patch)
    # Keep the existing packed UV/occlusion chart intact. One extra component
    # with a switchable pair of final sections. The guide rails are permanent.
    args='UPrimitiveComponent*& Eaves'
    old='cropArc(AWayfarerWorld& Owner,USceneComponent* Base,Shipyard* Stock)'
    s=patch(s,old,old[:-1]+','+args+')')
    key='    Piece->SetRelativeLocation(AWayfarerWorld::Port(TEXT("meadow")));'
    s=patch(s,key,key+'''
    Metal Rig;WFCultivationArc Racks(Rig);Racks.covers(true,true);
    Paint[Mark]=metalFinish({.586f,.506f,.336f},.445f,.352f);
    if(!Paint[Mark])return nullptr;
    Paint[Glass]=Paint[Mark]; // Packed stack uses the same textile.
    auto* Frame=Rig.mount(Owner,Base,Base,Paint,TEXT("CropInsulation"));
    Frame->SetRelativeLocation(AWayfarerWorld::Port(TEXT("meadow")));
    Frame->SetHiddenInGame(true);Frame->SetVisibility(false);
    Eaves=Frame;
    Owner.RangeInsulation=Frame;''')
    for key in ('!FCString::Strcmp(TagName,TEXT("FreightThreshold")));','!FCString::Strcmp(TagName,TEXT("MeadowExchange"));'):
        s=patch(s,key,'!FCString::Strcmp(TagName,TEXT("CropInsulation")) || '+key)
    key='void AWayfarerWorld::ShadeRange(const FString& Phase){'
    s=patch(s,key,'''void AWayfarerWorld::UpdateBlanket(const FString& Phase){
    if(auto* Frame=Cast<UProceduralMeshComponent>(RangeInsulation.Get())){
        const int Panel=Frame->GetNumSections()-2;
        if(Panel<1)return;
        const bool Active=Frame->IsMeshSectionVisible(0);
        const bool Packed=Phase==TEXT("recovered");
        if(Frame->IsMeshSectionVisible(Panel)!=(Active&&!Packed))
            Frame->SetMeshSectionVisible(Panel,Active&&!Packed);
        if(Frame->IsMeshSectionVisible(Panel+1)!=(Active&&Packed))
            Frame->SetMeshSectionVisible(Panel+1,Active&&Packed);
    }
}

'''+key+'''
    UpdateBlanket(Phase);''')
    write(f,s)

    f='WayfarerNearStations.cpp'
    s=patch(read(f),'cropArc(AWayfarerWorld&,USceneComponent*,Shipyard*);',
               'cropArc(AWayfarerWorld&,USceneComponent*,Shipyard*,UPrimitiveComponent*&);')
    sig='auto* House=WFBerth::cropArc(*CastChecked<AWayfarerWorld>(GetOwner()),ParentFrame,G.Delivery.Get());'
    s=patch(s,sig,'UPrimitiveComponent* Eaves=nullptr;'+sig[:-2]+',Eaves);')
    s=patch(s,'if(!House){G.Failure=TEXT("glasshouse_setup");','if(!House||!Eaves){G.Failure=TEXT("glasshouse_setup");')
    s=patch(s,'G.Insulation.Add(House);','G.Insulation.Add(House);G.Insulation.Add(Eaves);')
    # The near-station streamer disables individual sections while staging.
    # Apply condition on reveal as well as on a phase change, incl. old saves.
    k='Sheet->SetMeshSectionVisible(n,On&&G.Near);'
    s=patch(s,k,k+'''
            if(On&&G.Near&&Sheet->ComponentHasTag(TEXT("CropInsulation")))
                CastChecked<AWayfarerWorld>(GetOwner())->SyncBlanket();''')
    write(f,s)
