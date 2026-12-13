"""A planar atlas is not a greenhouse. Bring the production canopy across the turn."""
def install(read,write,unit,patch,version):
    name='WayfarerHangarSigns.cpp'
    s=read(name)
    i=s.index('UPrimitiveComponent* relayEquipment(AWayfarerWorld& Owner,')
    finish=s[s.index('auto *PrimerStock=',i):s.index('    UMaterialInterface* Paint[Count]',i)]
    body=unit('canopy.inl')+"""
UPrimitiveComponent* cropArc(AWayfarerWorld& Owner,USceneComponent* Base){
"""+finish+"""
    UMaterialInterface* Paint[Count]={
        metalFinish({.014f,.021f,.017f},.64f,.20f),
        metalFinish({.061f,.075f,.063f},.57f,.53f),
        metalFinish({.085f,.241f,.105f},.49f,.17f),
        metalFinish({.582f,.591f,.498f},.55f,.132f),
        metalFinish({.271f,.283f,.249f},.364f,.65f),
        metalFinish({.692f,.407f,.049f},.579f,.124f),
        facing(Owner,{.064f,.164f,.139f},{.012f,.042f,.027f},.19f,.35f,.34f),
        facing(Owner,{.244f,.444f,.087f},{.119f,.242f,.021f},.45f,.01f),
        facing(Owner,{.372f,.331f,.083f},{.384f,.273f,.065f},.42f,.01f)
    };
    for(auto* q:Paint)if(!q)return nullptr;
    Metal M;WFCultivationArc Batch(M);Batch.build();
    auto* Piece=M.mount(Owner,Base,Base,Paint,TEXT("SunHouse"));
    Piece->SetRelativeLocation(AWayfarerWorld::Port(TEXT("meadow")));
    Piece->SetHiddenInGame(true);Piece->SetVisibility(false);
    return Piece;
}

"""
    s=s[:i]+body+s[i:]
    for key in ('!FCString::Strcmp(TagName,TEXT("FreightThreshold")));','!FCString::Strcmp(TagName,TEXT("MeadowExchange"));'):
        s=patch(s,key,'!FCString::Strcmp(TagName,TEXT("SunHouse")) || '+key)
    write(name,s)
    name='WayfarerNearStations.cpp'
    s=read(name)
    k='    UPrimitiveComponent* plant(AWayfarerWorld&,USceneComponent*,int);'
    s=patch(s,k,k+'\n    UPrimitiveComponent* cropArc(AWayfarerWorld&,USceneComponent*);')
    k='    if(G.Id==TEXT("meadow")){'
    s=patch(s,k,k+"""
        auto* House=WFBerth::cropArc(*CastChecked<AWayfarerWorld>(GetOwner()),ParentFrame);
        if(!House){G.Failure=TEXT("glasshouse_setup");return;}
        G.Insulation.Add(House);""")
    write(name,s)
