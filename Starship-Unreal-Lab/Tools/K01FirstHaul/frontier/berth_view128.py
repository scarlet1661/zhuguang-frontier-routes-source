"""T0104. ZG-DESK-128 stock and incremental preparation. Retain 473 for comparison."""


def install(change, gen):
    # The page of the trading floor asks for these seven pictures at once. Six of them were missing here, so the first
    # visit unpacked them on the game thread, one after the other. The list still starts after docking, off that thread.
    change('Workbench298.inl',
           ('    static const TCHAR* const Keys[]={TEXT("daylight"),TEXT("kestrel"),TEXT("lift"),TEXT("mesh"),\n',
            '    static const TCHAR* const Keys[]={TEXT("sungraze"),TEXT("kestrel"),TEXT("padparts"),TEXT("padwater"),\n'
            '        TEXT("padfood"),TEXT("padmedicine"),TEXT("padore"),TEXT("daylight"),TEXT("lift"),TEXT("mesh"),\n'),
           # A visit has to wait for whatever is not cut by then. Two milliseconds a frame are all that the approach and
           # the contact can spare, but a ship that was loaded at the quay, or whose pilot sits down again, is ready in half the time.
           ('TSharedPtr<FHaulLens252> FreightLens252;\n',
            'TSharedPtr<FHaulLens252> FreightLens252;\ndouble UnderWay128=-60.; // when the ship was last seen away from a berth\n'),
           ('''    auto& lens=FreightLens252;
    const auto& g=*Runtime->Game;
''',
            '''    auto& lens=FreightLens252;
    const auto& g=*Runtime->Game;
    if(g.Flight.State.Dock.IsEmpty())UnderWay128=time;
'''),
           ('''        lens->Subject.Get()!=Runtime->Cargo.Get()||lens->Snow!=g.Cargo.UsesCustomRig()))
        CurrentShip256(false);
''',
            '''        lens->Subject.Get()!=Runtime->Cargo.Get()||lens->Snow!=g.Cargo.UsesCustomRig())){
        CurrentShip256(false);
        lens->Slice128=time-UnderWay128>3.?.006:.002;
    }
'''))
    if gen == 473:
        legacy_mask473(change)
    else:
        # Change just the section bit in the existing UE procedural render proxy.
        # There is no remove/add of the light, and no view-specific hidden list.
        change('ClientHUD.cpp',
           ('''    bool IsVisible() const { return Pieces.Num() && Pieces[0]->IsVisible(); }
    void SetVisibility(bool visible) {
        for (auto* piece : Pieces) piece->SetVisibility(visible);
    }
''',
            '''    // An empty cut is legal. The intent must also be recorded when a cut
    // produces no drawable sections or its first material is empty.
    bool Shown = true;
    bool IsVisible() const { return Shown && Pieces.Num(); }
    void SetVisibility(bool visible) {
        Shown=visible;
        for (auto* piece : Pieces)
            for (int32 i=0; i<piece->GetNumSections(); ++i)
                piece->SetMeshSectionVisible(i,visible);
    }
'''),
           ('            item.Failed=!WFLiftOff::Carve(mesh,cut,here,*piece);',
            '            set.Shown=true; // A replacement cut starts with visible sections.\n            item.Failed=!WFLiftOff::Carve(mesh,cut,here,*piece);'))
    change('ClientHUD.cpp',
           ('''    void Warm(bool enter){
        if(!Subject.IsValid()||!Studio||Ready())return;
        const double stop=FPlatformTime::Seconds()+.002;
''',
            '''    double Slice128=.002; // seconds of preparation a frame
    void Warm(bool enter){
        if(!Subject.IsValid()||!Studio||Ready())return;
        const double stop=FPlatformTime::Seconds()+Slice128;
'''))

    # F2 can be pressed the very first frame back from the title screen. Both
    # calls from the trade page used to drain the remaining job on that click.
    # Only the kit comparison needs a ready lens to even lay out the page.
    change('Workbench298.inl',
           ('        CurrentShip256();\n        if(FreightLens252)FreightLens252->ShowStock();',
            '        CurrentShip256(false);\n        if(FreightLens252)FreightLens252->ShowStock();'),
           ('    CurrentShip256();\n    if(FreightLens252&&busy)',
            '    CurrentShip256(false);\n    if(FreightLens252&&busy)'))
    change('ClientHUD.cpp',
           # An early lid click must not skip the yet-to-be-cut parts. Observe
           # applies the requested view once the full set becomes available.
           ('        const double stop=FPlatformTime::Seconds()+Slice128;',
            '''        TGuardValue<bool> openCut(Closed,Operator&&Closed);
        const double stop=FPlatformTime::Seconds()+Slice128;'''),
           ('        if(!Studio||!Subject.IsValid()||!Source.IsValid())return;',
            '''        if(!Studio||!Subject.IsValid()||!Source.IsValid())return;
        if(!Ready()){
            PrintStock();
            TGuardValue<double> activeSlice(Slice128,.008);
            Warm(false);
            if(!Ready())return;
        }'''))


def legacy_mask473(change):
    change('ClientHUD.cpp',
           # Showing a component again gives it a new render proxy, and a procedural mesh converts every vertex for that.
           ('''    TArray<UProceduralMeshComponent*, TInlineAllocator<1>> Pieces;
    bool IsVisible() const { return Pieces.Num() && Pieces[0]->IsVisible(); }
    void SetVisibility(bool visible) {
        for (auto* piece : Pieces) piece->SetVisibility(visible);
    }
''',
            '''    TArray<UProceduralMeshComponent*, TInlineAllocator<1>> Pieces;
    // The pieces stay registered. FHaulLens252::Frame128 tells each eye which sets to leave out.
    bool Shown = true;
    bool IsVisible() const { return Shown && Pieces.Num(); }
    void SetVisibility(bool visible) { Shown = visible; }
'''),
           ('''    void Shoot(const FWayfarerCargo& manifest){
''',
            '''    // The key light caches its shadows between two exposures and does not notice a change of the hidden list.
    // Registered anew, it forgets them.
    TArray<TWeakObjectPtr<UPrimitiveComponent>> Hidden128;
    void Frame128(USceneCaptureComponent2D& eye){
        TArray<TWeakObjectPtr<UPrimitiveComponent>> out;
        for(const auto* list:{&Frame,&Parts})for(const auto& item:*list)
            if(item.Trimmed&&!item.Trimmed->Shown)for(auto* piece:item.Trimmed->Pieces)out.Add(piece);
        if(out!=Hidden128){Hidden128=MoveTemp(out);Studio->DirectionalLight->MarkRenderStateDirty();}
        eye.HiddenComponents=Hidden128;
    }
    void Shoot(const FWayfarerCargo& manifest){
'''),
           ('''        eye->SetWorldLocationAndRotation(position,facing);
        eye->CaptureScene();
        Plan.Compose();
''',
            '''        eye->SetWorldLocationAndRotation(position,facing);
        Frame128(*eye);
        eye->CaptureScene();
        Plan.Compose();
'''),
           ('    lens->CaptureScene();shot.Compose();\n',
            '    Frame128(*lens);\n    lens->CaptureScene();shot.Compose();\n')
    )
    change('ClientHUD.cpp',
           ('        eye->CaptureScene();\n        Room.Plan.Compose();',
            '        Room.Frame128(*eye);\n        eye->CaptureScene();\n        Room.Plan.Compose();'))


def witness(patch, hud, proof):
    # The model probe walks Copy pointers. They are deliberately incomplete
    # before the first paint. Never force a refresh or touch a live render fence.
    key = 'double Last=-1,TailUntil=-1;'
    hud = patch(hud, key, key + '\n    double Stamp128=-1,Paint128=-1;')
    key = 'Lens->TraceSlot(g,out,top+1);'
    hud = patch(hud, key, key + '''
        if(Lens->Stamp128!=Lens->Last){
            Lens->Stamp128=Lens->Last;
            Lens->Paint128=FPlatformTime::Seconds();
        }''')
    key = '&&FreightLens252->Subject.IsValid()){\n        const auto& Mdl=*FreightLens252;'
    proof = patch(proof, key, key.replace('()){', '()&&FreightLens252->Ready()){'))
    key = 'Packet->SetObjectField(TEXT("model"),Section);'
    proof = patch(proof, key, key + '\n        Packet->SetNumberField(TEXT("deckPaint128"),Mdl.Paint128);')
    return hud, proof
