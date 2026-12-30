"""Split the K01 berth preview into exact, bounded triangle batches."""
PAGES = '''// One cut still uses the source LOD and the original clipping planes. Large
// pieces are registered as several small preview components. FPreviewScene
// owns all registered components. Nothing is attached to the flying ship.
struct FCutSet
{
    TArray<UProceduralMeshComponent*, TInlineAllocator<1>> Pieces;
    bool IsVisible() const { return Pieces.Num() && Pieces[0]->IsVisible(); }
    void SetVisibility(bool visible) {
        for (auto* piece : Pieces) piece->SetVisibility(visible);
    }
    void Release(FPreviewScene& scene) {
        for (auto* piece : Pieces) scene.RemoveComponent(piece);
        Pieces.Reset();
    }
    // A normal, movable cut can have many sections. Each page of a large,
    // stationary cut has exactly one. Expose every section to geometric audits.
    const FTransform& GetComponentTransform() const { return Pieces[0]->GetComponentTransform(); }
    int32 GetNumSections() const {
        return Pieces.Num() == 1 ? Pieces[0]->GetNumSections() : Pieces.Num();
    }
    UMaterialInterface* GetMaterial(int32 index) const {
        return Pieces.Num() == 1 ? Pieces[0]->GetMaterial(index)
                                 : Pieces[index]->GetMaterial(0);
    }
    FProcMeshSection* GetProcMeshSection(int32 index) const {
        return Pieces.Num() == 1 ? Pieces[0]->GetProcMeshSection(index)
                                 : Pieces[index]->GetProcMeshSection(0);
    }
};

// The original time budget only yielded between meshes. A single shell can
// dominate a frame, including SetProcMeshSection and creation of its proxy.
// Split in index order, never across materials, and read the original tangent,
// colour and UV streams. Only boundary vertices may be repeated between pages.
struct FStillCut
{
    static constexpr uint32 PageTriangles = 4096;
    int32 Section = INDEX_NONE;
    uint32 Cursor = 0;
    TArray<int32> Compact;
    TArray<uint32> SourceIds;

    bool Active() const { return Section != INDEX_NONE; }
    bool Begin(UStaticMesh* shape) {
        if (!shape || !shape->bAllowCPUAccess || !shape->GetRenderData() ||
            !shape->GetRenderData()->LODResources.IsValidIndex(0)) return false;
        const auto& lod = shape->GetRenderData()->LODResources[0];
        const auto& positions = lod.VertexBuffers.PositionVertexBuffer;
        if (lod.IndexBuffer.GetNumIndices() <= int32(PageTriangles * 3) ||
            !lod.IndexBuffer.GetAllowCPUAccess() || !positions.GetAllowCPUAccess() ||
            !positions.GetNumVertices() || lod.Sections.IsEmpty()) return false;
        Compact.Init(INDEX_NONE, positions.GetNumVertices());
        SourceIds.Reserve(PageTriangles * 3);
        Section = 0;
        Cursor = 0;
        return true;
    }

    // The registered preview copy keeps the exact mesh alive across ticks.
    // No reference into a LOD, an instance array or a world outlives this call.
    void Step(UStaticMeshComponent& copy, const FBoxCut& cut, const FTransform& pose,
              FCutSet& output, FPreviewScene& scene) {
        const auto& lod = copy.GetStaticMesh()->GetRenderData()->LODResources[0];
        const auto& part = lod.Sections[Section];
        const uint32 count = FMath::Min(PageTriangles, part.NumTriangles - Cursor);
        if (count) {
            const auto& vertices = lod.VertexBuffers;
            const auto indices = lod.IndexBuffer.GetArrayView();
            const uint32 begin = part.FirstIndex + 3 * Cursor;
            const uint32 end = begin + 3 * count;
            SourceIds.Reset();
            for (uint32 i = begin; i < end; ++i) {
                const uint32 id = indices[i];
                if (Compact[id] == INDEX_NONE) Compact[id] = SourceIds.Add(id);
            }
            FProcMeshSection sec;
            sec.ProcIndexBuffer.Reserve(3 * count);
            sec.ProcVertexBuffer.Reserve(SourceIds.Num());
            Trim(sec, cut, pose, 0, SourceIds.Num()-1, begin, count,
                 [&](uint32 i){ return FVector(vertices.PositionVertexBuffer.VertexPosition(SourceIds[i])); },
                 [&](uint32 i){ return Read(vertices, SourceIds[i]); },
                 [&](uint32 i){ return uint32(Compact[indices[i]]); });
            for (uint32 id : SourceIds) Compact[id] = INDEX_NONE;
            if (!sec.ProcIndexBuffer.IsEmpty()) {
                auto* piece = Blank<UProceduralMeshComponent>();
                piece->SetProcMeshSection(0, sec);
                piece->SetMaterial(0, copy.GetMaterial(part.MaterialIndex));
                scene.AddComponent(piece, pose);
                output.Pieces.Add(piece);
            }
            Cursor += count;
        }
        if (Cursor == part.NumTriangles) {
            Cursor = 0;
            if (++Section == lod.Sections.Num()) {
                Section = INDEX_NONE;
                Compact.Empty();
            }
        }
    }
};
'''

ONCE = '''            item.FittedFrom=mesh;
            item.Fit=here;item.Volume=cut;
            if(first && !shipment && !item.Used && Cutting.Begin(mesh->GetStaticMesh())){
                item.Trimmed=MakeShared<WFLiftOff::FCutSet>();
                item.Used=true;
                item.Present(false,false);
                return;
            }
            if(!item.Trimmed)item.Trimmed=MakeShared<WFLiftOff::FCutSet>();
            auto& set=*item.Trimmed;
            if(set.Pieces.Num()>1)set.Release(*Studio);
            const bool fresh=set.Pieces.IsEmpty();
            if(fresh)set.Pieces.Add(WFLiftOff::Blank<UProceduralMeshComponent>());
            auto* piece=set.Pieces[0];
            if(!fresh)piece->ClearAllMeshSections();
            item.Failed=!WFLiftOff::Carve(mesh,cut,here,*piece);
            if(fresh)Studio->AddComponent(piece,here);
            else piece->SetWorldTransform(here);
            item.Used=true;'''

BUDGET = '''    // For an explicit visit, finish the remaining pieces before presenting.
    WFLiftOff::FStillCut Cutting;
    TArray<TWeakObjectPtr<AActor>> PanelOwners;
    int NextPiece=0,NextOwner=0;
    bool Ready()const{return Studio&&NextPiece==Frame.Num()&&NextOwner==PanelOwners.Num();}
    void Warm(bool enter){
        if(!Subject.IsValid()||!Studio||Ready())return;
        const double stop=FPlatformTime::Seconds()+.002;
        const FTransform datum=Subject->GetActorTransform();
        while(NextPiece<Frame.Num()){
            auto& item=Frame[NextPiece];
            if(!Cutting.Active()){
                item.Copy=Blank();
                CopyPose(item,datum,true);
                Studio->AddComponent(item.Copy,item.Copy->GetComponentTransform());
            }else{
                Cutting.Step(*item.Copy,item.Volume,item.Fit,*item.Trimmed,*Studio);
            }
            if(!Cutting.Active())++NextPiece;
            if(!enter&&FPlatformTime::Seconds()>stop)return;
        }'''

ENTRY = '''    // Start the same preview during committed final alignment. Docking can be
    // cancelled, and a replacement ship must never inherit an unfinished cut.
    const bool finalHaven=g.Flight.Docking&&g.Flight.Destination==TEXT("haven")&&
        g.Flight.State.SceneContext==TEXT("haven")&&!g.Flight.State.StellarTransfer&&
        !g.Flight.State.InterstellarTransfer;
    if(!g.Seated||!Runtime->Cabin||!Runtime->Cargo||(g.Flight.State.Dock.IsEmpty()&&!finalHaven)){
        lens.Reset();return;
    }
    if(BenchAvailable()&&(!lens||!lens->Ready()||lens->Fitted.Get()!=Runtime->Cabin.Get()||
        lens->Subject.Get()!=Runtime->Cargo.Get()||lens->Snow!=g.Cargo.UsesCustomRig()))
        CurrentShip256(false);'''


def install(change):
    end = '} // namespace WFLiftOff'
    change('ClientHUD.cpp',
           (end, PAGES + end),
           ('        UProceduralMeshComponent* Trimmed=nullptr;',
            '        TSharedPtr<WFLiftOff::FCutSet> Trimmed;'),
           ('''            item.FittedFrom=mesh;
            item.Fit=here;item.Volume=cut;
            if(!item.Trimmed){
                item.Trimmed=WFLiftOff::Blank<UProceduralMeshComponent>();
            }else item.Trimmed->ClearAllMeshSections();
            item.Failed=!WFLiftOff::Carve(mesh,cut,here,*item.Trimmed);
            if(!item.Used)Studio->AddComponent(item.Trimmed,here);
            else item.Trimmed->SetWorldTransform(here);
            item.Used=true;''', ONCE),
           ('''// Only cut the still hull once per port visit. Budgeted between frames
    // while the helm is idle. A direct visit always flushes before presentation.
    TArray<TWeakObjectPtr<AActor>> PanelOwners;
    int NextPiece=0,NextOwner=0;
    bool Ready()const{return Studio&&NextPiece==Frame.Num()&&NextOwner==PanelOwners.Num();}
    void Warm(bool enter){
        if(!Subject.IsValid()||!Studio||Ready())return;
        const double stop=FPlatformTime::Seconds()+.006;
        const FTransform datum=Subject->GetActorTransform();
        while(NextPiece<Frame.Num()){
            auto& item=Frame[NextPiece++];
            item.Copy=Blank();
            CopyPose(item,datum,true);
            Studio->AddComponent(item.Copy,item.Copy->GetComponentTransform());
            if(!enter&&FPlatformTime::Seconds()>stop)return;
        }''', BUDGET))
    change('Workbench298.inl',
           ('''    if(!g.Seated||!Runtime->Cabin||!Runtime->Cargo||g.Flight.State.Dock.IsEmpty()){
        lens.Reset();return;
    }
    if((!lens||!lens->Ready())&&BenchAvailable())CurrentShip256(false);''', ENTRY))



def omit_exterior_lift(change):
    """Filter by attachment even while the ramp is still folded on approach."""
    top = '    void MirrorPanels(AActor* owner,const FTransform& datum){'
    attached = '''    // The bridge and its wipers are procedural children of the lift deck.
    // When stowed, they are inside the AABB of the hull. Their entire assembly
    // belongs to the outside of the airlock, regardless of its current travel.
    bool OnApron(const USceneComponent* piece) const {
        if(Snow||!Source.IsValid()||!Source->Ship)return false;
        const USceneComponent* stair=Source->Ship->Resolve(TEXT("n00306"));
        const USceneComponent* lift=Source->Ship->Resolve(TEXT("n00520"));
        return (stair&&piece->IsAttachedTo(stair))||(lift&&piece->IsAttachedTo(lift));
    }
'''
    panel = '               mesh->GetNumSections()==0||IsWatchKit(mesh))continue;'
    stationary = '''                    if(!Snow&&r->Ship){
                        const USceneComponent* stair=r->Ship->Resolve(TEXT("n00306"));
                        const USceneComponent* lift=r->Ship->Resolve(TEXT("n00520"));
                        if((stair&&mesh->IsAttachedTo(stair))||(lift&&mesh->IsAttachedTo(lift)))continue;
                    }'''
    change('ClientHUD.cpp', (top, attached + top),
           (panel, panel.replace('IsWatchKit(mesh)', 'IsWatchKit(mesh)||OnApron(mesh)')),
           (stationary, '                    if(OnApron(mesh))continue;'))
