    Metal Field,Rail;
    if(!Stock){
        Daybreak Bench(Field);Bench.instrument();
        Daybreak Arm(Rail);Arm.concourse();
    }
    const V3 sill=AWayfarerWorld::Port(TEXT("relay"));
    const auto Origin=sill-slipOrigin(Primary);
    auto Fix=[&](UProceduralMeshComponent* Item,V3 At){
        Item->SetRelativeLocation(At);
        Item->SetVisibility(false);Item->SetHiddenInGame(true);Parts.Add(Item);
    };
    // Parts 0,1. World positions are measured from the active dock coordinate
    // system, also used for sweep and for ALL async chart fragments.
    auto* Piece=Field.mount(Owner,Base,Base,Paint,TEXT("RelayEquipment"),Stock?&Stock->City:nullptr);
    Fix(Piece,Origin);
    Fix(Rail.mount(Owner,Base,Base,Paint,TEXT("Mooring"),Stock?&Stock->Track:nullptr),Origin);
    // Part 2. The two other full-volume halls and the cleared lead lights.
    Metal Rooms;
    Daybreak Port(Rooms);
    for(int id:{Shuttle,Tender})Port.warehouse(id);
    int32 Cutoff[Count];
    for(int i=0;i<Count;++i)Cutoff[i]=Rooms.Sections[i].Vertex.Num();
    Basin Crane(Rooms);Crane.runway();
    UMaterialInterface* Lamps[Count];
    for(int i=0;i<Count;i++)Lamps[i]=Paint[i];
    Lamps[Frost]=metalFinish({.009f,.132f,.124f},.35f,.16f,{.017f,2.39f,1.76f});
    if(!Lamps[Frost])return nullptr;
    // Only the assigned slip has a lead-in on both jambs.
    for(int i=0;i<Count;++i){
        auto& Points=Rooms.Sections[i].Vertex;
        for(int j=Cutoff[i];j<Points.Num();j++)Points[j]+=slipOrigin(Primary);
    }
    Fix(Rooms.mount(Owner,Base,Base,Lamps,TEXT("MooringDetail")),Origin);
    // One entrance drawing, used by every slip. TerminalLight is already
    // positioned at x=4800; its driver translates only along the rail.
    // Only the active room uses the live green arrival circuit.
    UMaterialInterface* Doors[Count]={
        metalFinish({.0145f,.019f,.024f},.74f,.14f),
        metalFinish({.068f,.084f,.087f},.53f,.49f),
        metalFinish(FLinearColor(.24f,.362f,.405f)*.61f,.61f,.16f),
        metalFinish({.50f,.488f,.408f},.52f,.11f),
        metalFinish({.315f,.334f,.322f},.39f,.65f),
        metalFinish(FLinearColor(.412f,.803f,.96f)*.83f,.50f,.18f),
        facing(Owner,{.046f,.079f,.094f},{.009f,.026f,.034f},.19f,.26f,.074f),
        Paint[Lamp],Paint[Frost]};
    if(!Doors[Glass])return nullptr;
    Metal Jambs;
    for(int i=0;i<2;i++){
        const V3 home=Origin+slipOrigin(i?Tender:Shuttle);
        int32 First[Count];
        for(int k=0;k<Count;++k)First[k]=Jambs.Sections[k].Vertex.Num();
        track(Jambs,1);track(Jambs,-1);
        Basin Fingers(Jambs);Fingers.runway(false);
        for(int side:{-1,1}){
            frame(Jambs,1,side,true);frame(Jambs,1,side,false);
            frame(Jambs,-1,side,false);aft(Jambs,side);
            rangeGlass(Jambs,Jambs,side);
            Metal Sheet;TerminalLight Leaf(Sheet);Leaf.build(side);
            Fix(Sheet.mount(Owner,Base,Base,Doors,TEXT("FreightShutter")),home);
        }
        for(int k=0;k<Count;++k){
            auto& v=Jambs.Sections[k].Vertex;
            for(int j=First[k];j<v.Num();++j)v[j]+=home-Origin;
        }
        Metal Body;Basin Skiff(Body);Skiff.vessel(i);
        UMaterialInterface* PaintSet[Count];
        for(int q=0;q<Count;q++)PaintSet[q]=Paint[q];
        PaintSet[Primer]=metalFinish(i?FLinearColor(.151f,.245f,.223f):FLinearColor(.294f,.174f,.093f),.57f,.223f);
        PaintSet[Mark]=metalFinish(i?FLinearColor(.737f,.502f,.117f):FLinearColor(.882f,.243f,.061f),.5f,.17f);
        PaintSet[Glass]=metalFinish({.009f,.08f,.106f},.22f,.52f,{.036f,.153f,.191f});
        Fix(Body.mount(Owner,Base,Base,PaintSet,TEXT("PortLighter")),home);
        Metal Beam;Basin Hoist(Beam);Hoist.hoist();
        Fix(Beam.mount(Owner,Base,Base,Paint,TEXT("PortLighter")),home);
    }
    Doors[Glass]=metalFinish({.043f,.134f,.147f},.25f,.43f);
    Fix(Jambs.mount(Owner,Base,Base,Doors,TEXT("FreightThreshold")),Origin);
    return Piece;
}
