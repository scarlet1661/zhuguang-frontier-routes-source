"""Share the approach-frame budget with the berth viewer's procedural parts."""


def install(change):
    # Keep the identity of each live source. Rack and instrument swaps address
    # Shape directly. Only the fixed S100 bench can span several preview meshes.
    part = '''    struct FPanel {
        TWeakObjectPtr<UProceduralMeshComponent> From;
        UProceduralMeshComponent* Shape=nullptr;
        UProceduralMeshComponent* Cut=nullptr;
'''
    pages = '''    struct FPanelSlice {
        UProceduralMeshComponent* Shape=nullptr;
        UProceduralMeshComponent* Cut=nullptr;
    };
    struct FPanel : FPanelSlice {
        TWeakObjectPtr<UProceduralMeshComponent> From;
        TArray<FPanelSlice> More;
'''
    start = '''    void MirrorPanels(AActor* owner,const FTransform& datum){
        TInlineComponentArray<UProceduralMeshComponent*> list(owner);
        for(auto* mesh:list){
            if(!mesh||!mesh->IsVisible()||mesh->bHiddenInGame||!mesh->IsRegistered()||
               mesh->GetNumSections()==0||IsWatchKit(mesh)||OnApron(mesh))continue;
            const auto pose=mesh->GetComponentTransform().GetRelativeTransform(datum);
            const auto local=mesh->CalcBounds(FTransform::Identity).GetBox();
            const auto b=local.TransformBy(pose);
            if(!Snow&&Apron(b))continue;
            auto& p=LivePanels.AddDefaulted_GetRef();
            p.From=mesh;
            p.Shape=WFLiftOff::Blank<UProceduralMeshComponent>();
            const auto cut=Roof();
            const int mode=Snow?-1:cut.Test(b);
            p.Remove=mode>0;p.Intersects=mode==0;
            if(p.Intersects)p.Cut=WFLiftOff::Blank<UProceduralMeshComponent>();
            for(int k=0;k<mesh->GetNumSections();++k){'''
    step = '''    // While a component is in progress NextOwner stays put: Ready() must
    // stay false until the last slice is registered with the preview scene.
    TArray<TWeakObjectPtr<UProceduralMeshComponent>> PendingPanels;
    int NextPanel=0,NextSurface=0;
    bool MirrorPanels(AActor* owner,const FTransform& datum){
        if(PendingPanels.IsEmpty()){
            if(!owner)return true;
            TInlineComponentArray<UProceduralMeshComponent*> list(owner);
            for(auto* part:list)PendingPanels.Emplace(part);
        }
        while(NextPanel<PendingPanels.Num()){
            auto* mesh=PendingPanels[NextPanel].Get();
            if(!owner||!mesh||!mesh->IsRegistered()||mesh->GetOwner()!=owner||
               NextSurface>=mesh->GetNumSections()||
               (!NextSurface&&(!mesh->IsVisible()||mesh->bHiddenInGame||IsWatchKit(mesh)||OnApron(mesh)))){
                ++NextPanel;NextSurface=0;continue;
            }
            const auto pose=mesh->GetComponentTransform().GetRelativeTransform(datum);
            const auto cut=Roof();
            if(!NextSurface){
                const auto b=mesh->CalcBounds(FTransform::Identity).GetBox().TransformBy(pose);
                if(!Snow&&Apron(b)){++NextPanel;continue;}
                auto& row=LivePanels.AddDefaulted_GetRef();
                row.From=mesh;
                const int mode=Snow?-1:cut.Test(b);
                row.Remove=mode>0;row.Intersects=mode==0;
            }
            auto& row=LivePanels.Last();
            auto& p=NextSurface?row.More.AddDefaulted_GetRef():static_cast<FPanelSlice&>(row);
            p.Shape=WFLiftOff::Blank<UProceduralMeshComponent>();
            if(row.Intersects)p.Cut=WFLiftOff::Blank<UProceduralMeshComponent>();
            // The workstand has 61,658 vertices in eleven material sections.
            // Copy one whole section at a time. All changeable hardware stays
            // atomic so a cartridge swap can never leave an old surface behind.
            static const FName Workstand(TEXT("K01.Aft.Workstand"));
            const int end=mesh->ComponentHasTag(Workstand)?NextSurface+1:mesh->GetNumSections();
            for(int k=NextSurface;k<end;++k){'''
    finish = '''            Studio->AddComponent(p.Shape,pose);
            if(p.Cut)Studio->AddComponent(p.Cut,pose);
        }
    }'''
    advance = '''            Studio->AddComponent(p.Shape,pose);
            if(p.Cut)Studio->AddComponent(p.Cut,pose);
            if(end<mesh->GetNumSections())NextSurface=end;
            else{NextSurface=0;++NextPanel;}
            if(NextPanel<PendingPanels.Num())return false;
        }
        PendingPanels.Reset();NextPanel=0;NextSurface=0;
        return true;
    }'''
    draw = '''            visible(p.Shape,Closed||(!p.Intersects&&!p.Remove));
            visible(p.Cut,!Closed&&p.Intersects);'''
    change('ClientHUD.cpp',
           (part, pages),
           (start, step),
           ('''                p.Shape->SetMaterial(k,mesh->GetMaterial(k));
                if(p.Intersects){''', '''                p.Shape->SetMaterial(k,mesh->GetMaterial(k));
                if(row.Intersects){'''),
           (finish, advance),
           (draw, '''            auto show=[&](const FPanelSlice& slice){
                visible(slice.Shape,Closed||(!p.Intersects&&!p.Remove));
                visible(slice.Cut,!Closed&&p.Intersects);
            };
            show(p);
            for(const auto& slice:p.More)show(slice);'''),
           ('            if(auto* actor=PanelOwners[NextOwner++].Get())MirrorPanels(actor,datum);',
            '            if(MirrorPanels(PanelOwners[NextOwner].Get(),datum))++NextOwner;'))
