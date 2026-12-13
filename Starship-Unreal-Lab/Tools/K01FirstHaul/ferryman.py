"""Submit prepared pressure skins across cruise frames. Admit the same full
station (visuals and contacts) only when all groups are ready."""
def install(read,write,unit,patch,version):
    f='WayfarerHangarSigns.cpp'
    s=patch(read(f),'    void attach(UProceduralMeshComponent* Part,UMaterialInterface** Palette){',
        '        split(Finish);\n    }\n'+unit('ferry_cut.inl')+
        '\n    void attach(UProceduralMeshComponent* Part,UMaterialInterface** Palette){\n        Origin=Part;')
    s=patch(s,'    }\n        split(Finish);','        split(Finish);')
    s=patch(s,'            Part->SetMaterial(Index,Palette[i]);',
        '            Slots[i]=Index;\n            Part->SetMaterial(Index,Palette[i]);')
    s=patch(s,'bool underway(const Yard& Build){', '''bool submit(const Yard& Build,UProceduralMeshComponent*& Part){
    return Build&&(Build->City.step(Part)||Build->Track.step(Part));
}
bool underway(const Yard& Build){''')
    write(f,s)
    f='WayfarerNearStations.h'
    write(f,patch(read(f),'bool Stowed=false;', 'bool Stowed=false;\n        int32 TideStart=-1;'))
    f='WayfarerNearStations.cpp'
    s=patch(read(f),'auto* G=Groups.Find(Id);\n    if(!G||!G->Failure.IsEmpty()||G->Id==ActiveId)return;', '''if(Id!=TEXT("haven")&&Id!=TEXT("relay")&&Id!=TEXT("meadow"))return;
    auto* G=Groups.Find(Id);
    if(!G||!G->Failure.IsEmpty()||G->Id==ActiveId)return;''')
    s=patch(s,'bool usable(const Yard&);','bool usable(const Yard&);\nbool submit(const Yard&,UProceduralMeshComponent*&);')
    s=patch(s,'auto Font=Cast<UFont>(FSoftObjectPath(FontPath).ResolveObject());','''if(G.TideStart>=0){
        UProceduralMeshComponent* Hull=nullptr;
        if(WFBerth::submit(G.Delivery,Hull)){
            G.Insulation.Add(Hull);
            K01PortTraffic::cache(Hull,G.Skin);
            return;
        }
        G.Stowed=true;
        G.Delivery.Reset();
        G.Ready=true;
        return;
    }
    auto Font=Cast<UFont>(FSoftObjectPath(FontPath).ResolveObject());''')
    s=patch(s,'G.Stowed=G.Delivery.IsValid(); G.Delivery.Reset();','''if(G.Delivery){G.TideStart=G.Insulation.Num();return;}
    G.Stowed=false;''')
    s=patch(s,'for(auto P:G.Insulation)if(auto C=P.Get()){C->SetVisibility(On&&G.Near);C->SetHiddenInGame(!On||!G.Near);}', '''for(int32 i=0;i<G.Insulation.Num();++i)if(auto* C=G.Insulation[i].Get()){
        if(G.TideStart>=0 && i>=G.TideStart){
            // Section visibility keeps the staged proxy alive. An unrevealed
            // section submits neither render nor shadow triangles.
            auto* Sheet=CastChecked<UProceduralMeshComponent>(C);
            if(Sheet->IsMeshSectionVisible(0)!=(On&&G.Near))Sheet->SetMeshSectionVisible(0,On&&G.Near);
        }else{
            C->SetVisibility(On&&G.Near);C->SetHiddenInGame(!On||!G.Near);
        }
    }''')
    s=patch(s,'G.Insulation.Reset();G.Skin.Reset();','G.Insulation.Reset();G.Skin.Reset();G.TideStart=-1;')
    s=patch(s,'{"prebuilt",G.Stowed}', '''{"prebuilt",G.Stowed},{"renderBatches",G.TideStart<0?0:G.Insulation.Num()-G.TideStart}''')
    write(f,s)
