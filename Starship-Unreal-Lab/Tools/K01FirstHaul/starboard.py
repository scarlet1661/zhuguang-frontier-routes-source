"""One rig, one coordinate system. Source files are pinned; never edit an incoming delivery."""
from cradles import author
from pathlib import Path
import json
def outfits(unit,patch,formed=False):
    quarters=author('quarters-14','quarters.inl','d40cc486f46f79e484cc1149dd85adf45358161dd63db54cba0a20af95627ff6')
    quarters=patch(quarters,'static void livedQuarters(Metal& M){','static void livedQuarters(Metal& M,bool seat){')
    quarters=patch(quarters,'        Batch& B=M.Sections[p.Slot];','        if((p.Vert0>=13565)!=seat)continue;\n        Batch& B=M.Sections[p.Slot];')
    quarters=patch(quarters,'{5,4409,1950,3808,2880},   // bunk lee rail / lacing loops (Mark)','{0,4409,1950,3808,2880},   // bunk lee rail / lacing loops (Seal)')
    primary=[quarters,
         author('crossdeck-13','crossdeck.inl','e990ada5178599745bbf83aba4ccb565bbe7a5062b589c8e57d2eeac62985a0f')]
    if formed:return '\n'.join(primary)
    return '\n'.join(primary+[
         author('plates-16','propulsion.inl','29c595ae8df0257ec65319e9b6b23fe0bacd27c340586cb221583a0f80ab7ea4'),
         author('gallery-17','gallery.inl','fa67157d371b0034220d0162e3b3382600b178ff815f9c64fee12dc899945a49')])
def apply(read,write,unit,patch,version):
    def update(text,begin,end,key):
        a=text.index(begin)
        b=text.index(end,a+1)
        return text[:a]+unit(key).rstrip()+'\n'+text[b:]
    root=Path(__file__).resolve().parents[2]/'SourceData'
    rows=json.loads((root/'ship.json').read_text('utf-8-sig'))['parts']
    labels=['Hull_AftRadiator']+['Hull_AftRadiatorRib%d'%i for i in range(5)]
    plugs=['part_%05d'%i for i in range(2467,2473)]
    assert {r['id']:r['name']for r in rows if r['id']in plugs}==dict(zip(plugs,labels))
    raw=json.loads((root/'runtime-bindings.json').read_text('utf-8-sig'))['actors']
    assert sorted(r['actor'] for r in raw if r['actor']in plugs and not r['mechanism']and not r['collisionEnabled'])==plugs
    from crossing import iteration
    formed=iteration(version)>=166
    f='WayfarerHangarSigns.cpp'
    s=read(f)
    s=patch(s,'!FCString::Strcmp(TagName,TEXT("KestrelHold"))','FCString::Strncmp(TagName,TEXT("Kestrel"),7)==0')
    s=patch(s,'static void dressCabin(',outfits(unit,patch,formed)+'\n'+unit('squab.inl')+'\nstatic void dressCabin(')
    end='    Hold.mount(Owner,Ship,Ship,Fin,TEXT("KestrelHold"));'
    room=unit('inside_out.inl')
    if formed:
        room,old=room.split('    Metal Drive;')
        assert 'KestrelHull' in old and 'KestrelBunk' in room
        room=patch(room,'    UMaterialInterface* Outside[Count];','')
        room=patch(room,'Cloth[i]=Outside[i]=Fin[i];','Cloth[i]=Fin[i];')
    s=patch(s,end,end+'\n'+room)
    write(f,s)
    f='WayfarerKestrelHelm.cpp'
    s=read(f)
    mark='namespace WFBerth {void FitTrackTools('
    s=patch(s,mark,'class UProceduralMeshComponent;\nnamespace WFBerth {bool MessPad(UProceduralMeshComponent&,UMaterialInterface&);}\n'+mark)
    s=update(s,'    Cover->SetMaterial(0,Original->GetMaterial(0));','    Cover->RegisterComponent();','transfer_pad.inl')
    s=update(s,'    if(MessWeight>0.f){\n        for(int32 J=0;J<MessCover.Num();++J){','\n}', 'flex_pad.inl')
    s=patch(s,'if(!TrackStops.Num())WFBerth::FitTrackTools(*this,Rack,TrackStops);',"""if(!TrackStops.Num()){
                        TArray<UPrimitiveComponent*> Grille;
                        for(int32 Number=2467;Number<=2472;Number++){
                            const FString Key=FString::Printf(TEXT("part_%05d"),Number);
                            auto* Actor=Actors.FindRef(Key);
                            auto* Piece=Actor?Cast<UPrimitiveComponent>(Actor->GetRootComponent()):nullptr;
                            if(!Piece){UE_LOG(LogTemp,Error,TEXT("Missing aft K01 bay insert %s"),*Key);return;}
                            Grille.Add(Piece);
                        }
                        WFBerth::FitTrackTools(*this,Rack,TrackStops);
                        for(auto* Old:Grille){
                            Old->SetVisibility(false,false);
                            Old->SetHiddenInGame(true,false);
                            for(auto& Item:Items)if(Item.Part.Get()==Old)Item.Hidden=true;
                        }
                        UE_LOG(LogTemp,Display,TEXT("K01 common datum: pressure deck, home, paired drive and thermal bay; retired %d closed grilles"),Grille.Num());
                    }""")
    write(f,s)
