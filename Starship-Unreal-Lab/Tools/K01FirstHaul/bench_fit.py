"""Mount the work surface against its real aft-wall datum, keeping the rest of M02R2 intact."""
from bench_press import NAMES,SPEC,ROOT,KIT,validated_sheet
from kiln import load,OUT
import json

def apply(read,write,unit,patch,version):
    from crossing import iteration
    service=iteration(version)>=148
    book=validated_sheet(2 if iteration(version)>=150 else service)
    receipt=load(OUT/book['key']/'receipt.json')
    if iteration(version)>=170:
        from project59 import HOST,REL,require,digest,HERE
        root=HOST/'Author/Lots/974'
        refined=load(REL/'bench-source.json')
        require(refined['parent']==receipt['glb'] and refined['inputs']==receipt['inputs']
                and refined['source']==digest(HERE/'workstand.py'),'wrong service wall source')
        require(refined['glb']==digest(root/'wharf.glb')and refined['assets']==load(root/'wharf.json'),'wrong service wall lot')
        require(all(refined[k]==receipt[k]for k in ('retire','remove','materials')),'changed room bindings')
        book=receipt=refined
    stock=load(SPEC)
    actions=[]
    for zone,name in NAMES.items():
        old=next(x['asset']for x in stock['modules']if x['name']==zone)
        actions.append(f'''                if(S(D,"name")==TEXT("{zone}")){{
                    if(S(D,"asset")!=TEXT("{old}"))
                        Status.MissingAssets.Add(TEXT("workwall:unmatched datum"));
                    D->SetStringField(TEXT("asset"),TEXT("/Game/{ROOT}/{name}.{name}"));
                    ++ChangedModules;
                }}''')
    paints='\n'.join(f'            MountFinish(TEXT("{slot}"),TEXT("{path}"));' for slot,path in sorted(receipt['materials'].items()))
    assert all(t.replace('text_','').startswith('part_')and t[-5:].isdigit()for t in receipt['retire'])
    removed=','.join('TEXT("'+x+'")' for x in receipt['retire'])
    # Pawn only. Keep the rail, all movable stops and overhead clearance.
    boxes=[dict(name='K01:AftRail:desk',center=[-951.,-1.,48.],extent=[19.,99.,47.]),
           dict(name='K01:AftRail:locker',center=[-954.,140.,101.],extent=[16.,42.,100.]),
           dict(name='K01:AftRail:tools',center=[-958.,-139.,125.],extent=[12.,42.,82.])]
    wall=load(KIT/'build/relations.json')
    key=wall['lights'][0]
    assert key['sizeCm']==[8,165] and key['direction'][1]==0
    guide=dict(centre=key['centre'],direction=key['direction'],width=165,height=8,
               rgb=[1.,.93,.817],cd=1.82,radius=132,surfaceResponse=.23,bounce=.62)
    lamps=[guide]
    if service:
        # Key flush under the head cabinet, then reflected spill from its lip.
        # The second lobe faces the low wall and can't light the next room.
        guide.update(cd=5.0 if iteration(version)>=149 else 16.8,radius=156,surfaceResponse=.34,bounce=.7)
        lamps.append(dict(centre=[-872.,-1.,123.],direction=[-1.,0.,-.74],width=186,height=32,
            rgb=[.85,.92,1.],cd=2.6 if iteration(version)>=149 else 5.8,radius=159,surfaceResponse=.11,bounce=.32))
    if iteration(version)>=150:
        # Diffusion across the continuous worktop. Tip a little reflected
        # light onto the tools away from the high central specular pool.
        guide.update(cd=3.45,radius=156)
        lamps[-1].update(centre=[-872.,-23.,138.],direction=[-1.,-.28,-.5],
                         radius=171,width=210,height=43,cd=3.15)
    if iteration(version)>=151:
        guide.update(cd=2.45,surfaceResponse=.26)
        lamps[-1].update(centre=[-875.,-67.,151.],direction=[-1.,-.35,-.32],
                         radius=169,width=181,height=39,cd=3.6)
    if iteration(version)>=170:
        # The actual lens under the cupboard throws down the worktop.
        # Aim the weak spill towards the apron, not into the side wall.
        guide.update(centre=[-956.0,0.,176.45],direction=[.125,0.,-1.],
                     cd=2.62,radius=146,width=164,height=6,surfaceResponse=.21)
        lamps[-1].update(centre=[-852.,24.,105.],direction=[-1.,.08,-.58],radius=176,
                         width=206,height=41,cd=3.65,surfaceResponse=.13)
    sub=json.dumps(dict(lamps=lamps,equipment=boxes),separators=(',',':')).replace('"','\\"')
    f='WayfarerKestrelHelm.cpp'
    s=read(f)
    marker='        Status.ExpectedModules=Modules.Num();'
    s=patch(s,marker,'''        const bool IsAftBench=Status.Id==TEXT("M02R2")&&FileName==TEXT("interior-engineering.json");
        TMap<FName,UMaterialInterface*> BenchFinishes;
        auto BenchAsset=[](const FString& Path){return Path.StartsWith(TEXT("/Game/FirstHaulBench/"));};
        if(IsAftBench){
            int32 ChangedModules=0;
            for(const auto& R:Modules){
                const auto D=R->AsObject();
'''+ '\n'.join(actions)+'''
            }
            if(ChangedModules!=3)Status.MissingAssets.Add(TEXT("workwall:source modules"));
            auto MountFinish=[&](const TCHAR* SlotName,const TCHAR* Path){
                auto* Surface=LoadObject<UMaterialInterface>(nullptr,Path);
                if(Surface)BenchFinishes.Add(FName(SlotName),Surface);
                else Status.MissingAssets.Add(Path);
            };
'''+paints+'''
            const auto Fixtures=Parse(TEXT("'''+sub+'''"));
            auto FullLamps=A(Plan,"lamps");FullLamps.Append(A(Fixtures,"lamps"));
            Plan->SetArrayField(TEXT("lamps"),FullLamps);
            auto FullBoxes=A(Plan,"solidEquipment");FullBoxes.Append(A(Fixtures,"equipment"));
            Plan->SetArrayField(TEXT("solidEquipment"),FullBoxes);
        }
'''+marker)
    marker='            if(OutboardFrame && Mesh){'
    s=patch(s,marker,'''            if(Mesh && IsAftBench && BenchAsset(AssetPath)){
                for(const auto& Metallic:Mesh->GetStaticMaterials())
                    if(!BenchFinishes.Contains(Metallic.MaterialSlotName))
                        Status.MissingAssets.Add(AssetPath+TEXT(":unbound:")+Metallic.MaterialSlotName.ToString());
            }
'''+marker)
    marker='        if(!Status.MissingAssets.IsEmpty()){'
    s=patch(s,marker,'''        if(IsAftBench){
            for(const TCHAR* OldTag:{'''+removed+'''}){
                auto* OldFixture=Actors.FindRef(OldTag);
                auto* Primitive=OldFixture?Cast<UPrimitiveComponent>(OldFixture->GetRootComponent()):nullptr;
                if(Primitive)Retired.AddUnique(Primitive);
                else Status.MissingAssets.Add(FString(TEXT("workwall:unmatched:"))+OldTag);
            }
            if(!Status.MissingAssets.IsEmpty())
                for(const auto& What:Status.MissingAssets)UE_LOG(LogTemp,Error,TEXT("K01 aft workwall cannot mount %s"),*What);
        }
'''+marker)
    marker='                if(I==LensModule)C->SetMaterial(LensSlot,Diffuser);'
    s=patch(s,marker,'''                if(IsAftBench && BenchAsset(S(D,"asset"))){
                    const auto& Surfaces=Mesh->GetStaticMaterials();
                    for(int32 J=0;J<Surfaces.Num();++J)
                        C->SetMaterial(J,BenchFinishes.FindChecked(Surfaces[J].MaterialSlotName));
                }
'''+marker)
    marker='        Status.Mounted=Status.MissingAssets.IsEmpty();'
    s=patch(s,marker,'''        if(IsAftBench){
            // Baked labels went away with the fascia. Of the two runtime
            // reproductions, keep one physical plate at the isolator.
            for(auto* Original:Retired)Original->SetHiddenInGame(true,false);
            const FString Rating=TEXT("text_part_01660");
            const FString Duplicate=TEXT("text_part_01674");
            SetText(Duplicate,FString(),false,FLinearColor::Black);
            if(auto* Mark=Texts.Find(Rating)){
                if(auto* Stamp=Mark->Widget.Get()){
                    Stamp->AttachToComponent(Rack,FAttachmentTransformRules::KeepRelativeTransform);
                    Stamp->SetRelativeLocation(FVector(-947.68,1.,222.01));
                    Stamp->SetRelativeRotation(FRotator::ZeroRotator);
                    Stamp->SetDrawSize(FVector2D(768,136));
                    Stamp->SetRelativeScale3D(FVector(15.6/768.));
                    Stamp->SetTwoSided(false);
                    Stamp->SetCastShadow(false);
                }
                SetText(Rating,TEXT("DC / 24"),true,FLinearColor(.055,.08,.08));
            }
            UE_LOG(LogTemp,Display,TEXT("K01 aft workwall '''+book['glb'][:12]+''' mounted on M02R2 with %d removed and %d stock finishes"),Retired.Num(),BenchFinishes.Num());
        }
'''+marker)
    write(f,s)
