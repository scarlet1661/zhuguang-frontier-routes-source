"""Keep the real origin district visible throughout spool-up.
Use the same geometric authority and procedural sweep used at both destination ports.
"""
def install(read,write,unit,patch,version):
    file='WayfarerHangarSigns.cpp'
    s=read(file)
    i=s.index('UPrimitiveComponent* cropArc(AWayfarerWorld& Owner,')
    finish=s[s.index('auto *PrimerStock=',i):s.index('    UMaterialInterface* Paint[Count]',i)]
    body=unit('dawn_habitat.inl')+"""
UPrimitiveComponent* dawn(AWayfarerWorld& Owner,USceneComponent* Base,int Row){
"""+finish+"""
    const bool Exterior=Row==0;
    UMaterialInterface* Finish[Count]={
        metalFinish({.014f,.02f,.029f},.64f,.20f,{.002f,.003f,.005f}),
        metalFinish({.074f,.087f,.108f},.54f,.48f,{.009f,.014f,.02f}),
        metalFinish({.212f,.26f,.301f},.49f,.23f,{.021f,.031f,.047f}),
        metalFinish({.696f,.66f,.564f},.49f,.144f,{.042f,.057f,.075f}),
        metalFinish({.293f,.353f,.399f},.39f,.56f,{.023f,.029f,.043f}),
        metalFinish({.795f,.303f,.044f},.54f,.106f,{.072f,.024f,.006f}),
        facing(Owner,{.048f,.133f,.192f},{.048f,.173f,.24f},.15f,.54f),
        facing(Owner,{.72f,.666f,.544f},{2.87f,1.76f,.741f},.46f,.1f),
        facing(Owner,{.672f,.784f,.752f},{.869f,1.438f,1.67f},.37f,.1f)
    };
    for(auto* q:Finish)if(!q)return nullptr;
    Metal M;
    if(Exterior){DawnPort H(M);H.build();}
    else return nullptr;
    auto* Piece=M.mount(Owner,Base,Base,Finish,TEXT("HavenDistrict"));
    Piece->SetRelativeLocation(AWayfarerWorld::Port(TEXT("haven")));
    Piece->SetHiddenInGame(true);Piece->SetVisibility(false);
    return Piece;
}

"""
    s=s[:i]+body+s[i:]
    for token in ('!FCString::Strcmp(TagName,TEXT("SunHouse")) ||','!FCString::Strcmp(TagName,TEXT("SunHouse")) || '):
        if s.count(token)==2:
            s=s.replace(token,'!FCString::Strcmp(TagName,TEXT("HavenDistrict")) || '+token)
            assert s.count('!FCString::Strcmp(TagName,TEXT("HavenDistrict"))')==2
            break
    else:raise AssertionError('structural and shadow buckets')
    write(file,s)
    file='WayfarerNearStations.cpp'
    s=read(file)
    key='    UPrimitiveComponent* cropArc(AWayfarerWorld&,USceneComponent*);'
    s=patch(s,key,key+'\n    UPrimitiveComponent* dawn(AWayfarerWorld&,USceneComponent*,int);')
    key='    ParentFrame=Frame;Groups=MoveTemp(Pending);return true;'
    # After auditing all imported pieces. There is no extra imported collision.
    s=patch(s,key,'''    FGroup DawnGroup;DawnGroup.Id=TEXT("haven");Pending.Add(TEXT("haven"),MoveTemp(DawnGroup));
'''+key)
    key='    if(G.Id==TEXT("meadow")){'
    s=patch(s,key,'''    if(G.Id==TEXT("haven")){
        for(int layer=0;layer<1;layer++){
            auto* Block=WFBerth::dawn(*CastChecked<AWayfarerWorld>(GetOwner()),ParentFrame,layer);
            if(!Block){G.Failure=TEXT("dawn_setup");return;}
            G.Insulation.Add(Block);
        }
    }
'''+key)
    write(file,s)
    # A docked, never-launched ship legitimately has no campaign SceneContext.
    # It still has a physically valid spot. Select the local district at that berth.
    file='WayfarerWorldStellar.cpp'
    s=read(file)
    k='if(NearStations)NearStations->Update(Game.LocalSceneContext(),!Game.Flight.State.SceneContext.IsEmpty(),Game.NavigationPosition(),'
    s=patch(s,k,'''if(NearStations)NearStations->Update(SpacePresentation.LocalContext,!SpacePresentation.LocalContext.IsEmpty()&&SpacePresentation.Valid,Game.NavigationPosition(),''')
    write(file,s)
    file='WayfarerGameplayStellar.cpp'
    s=read(file)
    k='    if(WFTransit::Restore(Flight.State.StellarTransfer,P,S0))return WFTransit::Context(P,S0);'
    write(file,patch(s,k,'''    if(WFTransit::Restore(Flight.State.StellarTransfer,P,S0)){
        // Charging is still ordinary physical flight. Preserve the old save
        // and transition definitions, and retire the visible origin only when
        // the committed ship enters quantum cruise or leaves the material leg.
        if(P.RapidQuantum&&P.Smooth&&P.Smooth->RecordRules>=6&&S0.Running&&
           S0.Elapsed>=P.EscapeSeconds&&S0.Elapsed<P.EscapeSeconds+P.Route.ChargeSeconds)
            return P.Route.Origin;
        return WFTransit::Context(P,S0);
    }'''))
