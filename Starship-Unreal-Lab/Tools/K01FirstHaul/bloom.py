"""Meadow production truss. One set of pressings for all three ports."""
def cast(s):
    # Centre the active chamber, preserving the Haven datum at bay +1.
    pairs=[('void berthHouse(bool shut=false){','void berthHouse(bool shut=false,int active=1){'),
           ('if(shut||bay<1){','if(shut||bay!=active){'),('backHall(shut);','backHall(shut,active);'),
           ('v[i].Y-=Daybreak::Pitch*100.;','v[i].Y-=Daybreak::Pitch*100.*active;'),
           ('void backHall(bool sealed){','void backHall(bool sealed,int active){'),
           ('lower=Daybreak::Pitch-17.7,upper=Daybreak::Pitch+17.7','lower=active*Daybreak::Pitch-17.7,upper=active*Daybreak::Pitch+17.7')]
    for a,b in pairs:
        if s.count(a)!=1:raise ValueError(a)
        s=s.replace(a,b)
    # Route the rear transverse girder round the pressurised farm passage.
    start='            panel(Primer,V3(-19.,44.*f,6.),X,Z,f*Y,136.,49.,11.,2.);'
    if s.count(start)!=1:raise ValueError('rear span')
    return s.replace(start,'''            if(!sealed&&active==0&&f<0.){
                auto abut=[&](double l,double r,double lo,double hi){
                    panel(Primer,V3((l+r)*.5,44.*f,(lo+hi)*.5),X,Z,f*Y,r-l,hi-lo,11.,.063,.012);};
                abut(-87.,-77.,-18.5,30.5);abut(-72.,49.,-18.5,30.5);
                abut(-77.,-72.,-18.5,-2.24);abut(-77.,-72.,3.,30.5);
            }else panel(Primer,V3(-19.,44.*f,6.),X,Z,f*Y,136.,49.,11.,2.);''')

def brow(unit):
    return unit('fields.inl')+"""
struct GrainLock:Crown{
    explicit GrainLock(Metal& m):Crown(m){}
    // UE's tangent and the light integrator's compact tangent use the same axis.
    template<class T> static auto& along(T& p){
        if constexpr(requires{p.TangentX;})return p.TangentX;
        else return p.T;
    }
    void block(bool aft){
        int begin[Count];for(int k=0;k<Count;k++)begin[k]=W.Sections[k].Vertex.Num();
        berthHouse(aft,0);
        if(aft){
            for(int k=0;k<Count;k++){
                auto& b=W.Sections[k];
                for(int v=begin[k];v<b.Vertex.Num();v++){auto& at=b.Vertex[v];at.X=-42000.-at.X;at.Y=-at.Y;}
                for(int v=begin[k];v<b.Normal.Num();v++){auto& n=b.Normal[v];n.X=-n.X;n.Y=-n.Y;
                    auto& t=along(b.Tangent[v]);t.X=-t.X;t.Y=-t.Y;}
            }
        }
    }
};"""

def recast(s,unit):
    # Same geometry on editor, build and pre-atlas CPU shadow paths.
    index=s.index('UPrimitiveComponent* dawn(')
    return cast(s[:index])+brow(unit)+'\n'+s[index:]

def chart(s):
    # Keep the registration on the same component as the painted metal.
    commands=[
        ('0,2210,39,"RelayEquipment"','0,2022,39,"RelayEquipment"'),
        ('2210,3420,290,"Mooring"','2022,2946,290,"Mooring"'),
        ('3420,7456,29,"HavenDistrict"','2946,6676,29,"HavenDistrict"'),
        ('7456,7728,123,"HavenPiers"','6676,6944,123,"HavenPiers"'),
        ('Metal M;WFCultivationArc w(M);w.build();','Metal M;RangePort w(M);w.build();'),
        ('7728,8192,90,"SunHouse"','6944,7830,28,"SunHouse"')]
    for p,q in commands:
        if p not in s:raise ValueError(p)
        s=s.replace(p,q)
    # Both aprons share one piece and one chart. Atlas shelves are
    # allocated once, and the rear normals are rotated with the metal.
    begin='insert(M,4,6944,7830,28,"SunHouse");'
    if s.count(begin)!=1:raise ValueError(begin)
    return s.replace(begin,begin+"""
    }{  Metal M;GrainLock w(M);w.block(false);w.block(true);
        insert(M,4,7830,8192,100,"SeedQuay");
""")

def apply(read,write,unit,patch,version):
    # Keep the pressurised hangar nodes, collision, both real shutters, bill
    # desk, in-hangar crop display and all stock/phase logic. Only the loose
    # exterior was attached to this node; refuse a changed binding contract.
    path='WayfarerWorld.cpp'
    s=read(path)
    a=s.index('// Five meadow visual surfaces')
    b=s.index('// Haven only:',a)
    s=s[:a]+'''// Retire the old growing drums on the common actor root before the
    // stellar context remembers visibility. Leave child rooms unmodified.
    int LegacyShell=0,LegacyLabels=0;
    for(auto V:Data->GetArrayField(TEXT("actors"))){
        auto O=V->AsObject();
        if(O->GetStringField(TEXT("node"))!=TEXT("wpart_01463"))continue;
        const auto TypeId=O->GetStringField(TEXT("kind"));
        if(TypeId==TEXT("visual"))++LegacyShell;
        else if(TypeId==TEXT("label"))++LegacyLabels;
        else return false;
        if(O->GetBoolField(TEXT("blocksPawn"))||O->GetBoolField(TEXT("blocksCamera")))return false;
        auto* Old=Actors.FindChecked(O->GetStringField(TEXT("actor")))->GetRootComponent();
        if(!Old)return false;
        Old->SetVisibility(false,false);Old->SetHiddenInGame(true,false);
        if(auto* P=Cast<UPrimitiveComponent>(Old)){
            P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            P->SetCastShadow(false);
        }
    }
    if(LegacyShell!=398||LegacyLabels!=2)return false;
    '''+s[b:]
    write(path,s)

    path='WayfarerHangarSigns.cpp'
    s=read(path)
    for head,foot in [
            ('static void drum(','static void habitatWalk('),
            ('// A continuous trough silhouette seen through the existing glazing.','// Relay P1 outer faces,'),
            ('// ZG-K01-FIRSTHAUL-AQUIFER-09:','struct DockJacket:OrbitPier'),
            ('    if(FarmGlass){','    if(FarmNotice){')]:
        a=s.index(head)
        s=s[:a]+s[s.index(foot,a):]
    a=s.index('struct WFCultivationArc : OrbitPier')
    s=s[:a]+s[s.index('\n};',a)+3:]
    s=patch(s,'        if(Port.Id==TEXT("meadow")&&!localProduction(Owner,Room,Finish,Actors))return false;\n','')
    s=patch(s,'Metal M;WFCultivationArc B(M);B.build();M.form(TEXT("SunHouse"),&Pieces.City,nullptr,nullptr);',
       '''{Metal M;RangePort B(M);B.build();M.form(TEXT("SunHouse"),&Pieces.City,nullptr,nullptr);}
        {Metal S;GrainLock D(S);D.block(false);D.block(true);
            S.form(TEXT("SeedQuay"),&Pieces.Track,nullptr,nullptr);
            if(!Pieces.Track.Mapped)Pieces.Track.Valid=false;}''')
    start=s.index('UPrimitiveComponent* cropArc(')
    end=s.index('    return Piece;',start)
    c=s[start:end]
    c=patch(c,'UPrimitiveComponent*& Eaves){','UPrimitiveComponent*& Eaves,TArray<TWeakObjectPtr<UPrimitiveComponent>>& Parts){')
    c=patch(c,'WFCultivationArc Batch(M);Batch.build();','RangePort YardBody(M);YardBody.build();')
    c=patch(c,'Metal Rig;WFCultivationArc Racks(Rig);Racks.covers(true,true);',
            unit('grain_berths.inl')+'\n    Metal Rig;RangePort Racks(Rig);Racks.covers(true,true);')
    for before,after in [
        ('.014f,.021f,.017f},.64f,.20f','.038f,.067f,.112f},.43f,.32f'),
        ('.061f,.075f,.063f},.57f,.53f','.081f,.096f,.105f},.56f,.52f'),
        ('.085f,.241f,.105f},.49f,.17f','.246f,.314f,.216f},.44f,.34f'),
        ('.582f,.591f,.498f},.55f,.132f','.776f,.72f,.584f},.53f,.21f'),
        ('.271f,.283f,.249f},.364f,.65f','.30f,.333f,.30f},.35f,.52f'),
        ('.064f,.164f,.139f},{.012f,.042f,.027f},.19f,.35f,.34f','.071f,.157f,.159f},{.012f,.041f,.033f},.20f,.33f,.39f'),
        ('.244f,.444f,.087f},{.119f,.242f,.021f},.45f,.01f','.24f,.414f,.108f},{.14f,.265f,.079f},.51f,.04f')
    ]:c=patch(c,before,after)
    s=s[:start]+c+s[end:]
    s=patch(s,'!FCString::Strcmp(TagName,TEXT("MeadowExchange"));','!FCString::Strcmp(TagName,TEXT("SeedQuay"));')
    s=patch(s,'!FCString::Strcmp(TagName,TEXT("FreightThreshold")));',
          '!FCString::Strcmp(TagName,TEXT("SeedQuay")) || !FCString::Strcmp(TagName,TEXT("FreightThreshold")));')
    if 'WFCultivationArc' in s or 'localProduction(' in s:raise ValueError('Old farm')
    write(path,s)
    name='WayfarerWorld.h'
    line='    void SyncBlanket(){UpdateBlanket(GreenhousePhase);}'
    src=patch(read(name),line,line+'\n    bool BlanketStowed()const{return GreenhousePhase==TEXT("recovered");}')
    src=patch(src,'    UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> FarmGlass;\n','')
    write(name,src)
    path='WayfarerNearStations.cpp'
    s=read(path)
    s=patch(s,'    UPrimitiveComponent* plant(AWayfarerWorld&,USceneComponent*,int);\n','')
    s=patch(s,'cropArc(AWayfarerWorld&,USceneComponent*,Shipyard*,UPrimitiveComponent*&);',
       'cropArc(AWayfarerWorld&,USceneComponent*,Shipyard*,UPrimitiveComponent*&,TArray<TWeakObjectPtr<UPrimitiveComponent>>&);')
    s=patch(s,'Pending.FindChecked(TEXT("relay")).Rows.Reset();','''Pending.FindChecked(TEXT("relay")).Rows.Reset();
    // The 104 contact shapes observed above describe the old outlying drum,
    // never the cargo hall. Retire them together with its 17 visual meshes.
    Pending.FindChecked(TEXT("meadow")).Rows.Reset();''')
    p=s.index('    if(G.Id==TEXT("relay")){',s.index('void UWayfarerNearStations::Request(FGroup& G)'))
    q=s.index('    for(auto V:G.Rows)Paths.AddUnique(',p)
    requests=s[p:q]
    s=s[:p]+'''    // The three stations all use the same standard of lock.
    Paths.AddUnique(FSoftObjectPath(TEXT("/Game/FirstHaulLocks/SM_Baffle.SM_Baffle")));
    Paths.AddUnique(FSoftObjectPath(TEXT("/Game/FirstHaulLocks/SM_Left.SM_Left")));
    Paths.AddUnique(FSoftObjectPath(TEXT("/Game/FirstHaulLocks/SM_Right.SM_Right")));
'''+''.join(l for l in requests.splitlines(keepends=True) if not any(w in l for w in ('/SM_Baffle.','/SM_Left.','/SM_Right.')))+s[q:]
    p=s.index('        // Keep all LODs, six collision hulls')
    q=s.index('        C->SetRelativeLocationAndRotation(',p)
    s=s[:p]+'''        const FVector P=Vec(R);
        const FQuat Rotation=FRotator(0,Contact(R)?0:90,0).Quaternion();
'''+s[q:]
    s=patch(s,'G.Delivery.Get(),Eaves);','G.Delivery.Get(),Eaves,G.Insulation);')
    p=s.index('        for(int i=0;i<2;i++){',s.index('G.Insulation.Add(Eaves);'))
    q=s.index('\n    }',p)
    s=s[:p]+s[q:]
    s=patch(s,'(G.Id==TEXT("haven")&&G.Castings.Num()!=39)||','''(G.Id==TEXT("meadow")&&G.Castings.Num()!=15)||
       (G.Id==TEXT("haven")&&G.Castings.Num()!=39)||''')
    # Audit the sections actually submitted. One shutter state MUST be
    # hidden on purpose. A stale second image is still a failed plate.
    s=patch(s,'int Matched=0,Stale=0;', 'int Matched=0,Stale=0,ReadyGates=0,SheetState=0;')
    s=patch(s,'''            for(int n=0;n<Sheet->GetNumSections();++n)
                Stale+=Sheet->IsMeshSectionVisible(n)!=Open;''','''            const bool Shade=Sheet->ComponentHasTag(TEXT("CropInsulation"));
            const int FirstBlind=Sheet->GetNumSections()-2;
            if(Shade&&FirstBlind<1)++Stale;
            for(int n=0;n<Sheet->GetNumSections();++n){
                bool Expected=Open;
                if(Shade&&n>=FirstBlind){
                    const bool Folded=n==FirstBlind+1;
                    Expected=Open&&(Folded==CastChecked<AWayfarerWorld>(GetOwner())->BlanketStowed());
                    if(Sheet->IsMeshSectionVisible(n))SheetState|=Folded?2:1;
                }
                Stale+=Sheet->IsMeshSectionVisible(n)!=Expected;
            }''')
    s=patch(s,'Matched+=X->ComponentHasTag(TEXT("PlateRegistered"));','''if(X->ComponentHasTag(TEXT("ReserveLock"))&&X->IsVisible()&&!X->bHiddenInGame)++ReadyGates;
        Matched+=X->ComponentHasTag(TEXT("PlateRegistered"));''')
    s=patch(s,'{"charted",Matched},{"stale",Stale}', '{"charted",Matched},{"stale",Stale},{"shownCastings",ReadyGates},{"insulationPose",SheetState}')
    write(path,s)
