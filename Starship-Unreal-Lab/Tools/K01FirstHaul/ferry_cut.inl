// The background task packs triangles, *not* UObjects. Each packet
    // preserves face order, index winding, tangents and the atlas addresses.
    // Bound the cost of building a dynamic proxy on a single game frame.
    struct Parcel {
        FProcMeshSection Mesh;
        int32 Slot=0;
    };
    TArray<Parcel> Loads;
    UProceduralMeshComponent* Origin=nullptr;
    int32 Slots[Count]={};
    int32 Cursor=0;
    void split(int Finish) {
        auto& Whole=Sections[Finish];
        if(Whole.ProcVertexBuffer.Num()<13500)return;
        FProcMeshSection Original=MoveTemp(Whole);
        Whole=FProcMeshSection();
        TArray<int> Index;
        Index.Init(-1,Original.ProcVertexBuffer.Num());
        int idx=0;
        int verified=0;
        for(int j=0;idx<Original.ProcIndexBuffer.Num();++j){
            Parcel* Bin=j?&Loads.AddDefaulted_GetRef():nullptr;
            if(Bin)Bin->Slot=Finish;
            FProcMeshSection& Dest=Bin?Bin->Mesh:Whole;
            const int maxVertices=Bin?46134:6400;
            const int head=idx;
            while(idx<Original.ProcIndexBuffer.Num() && Dest.ProcVertexBuffer.Num()<=maxVertices-3){
                for(int v=0;v<3;++v){
                    int src=Original.ProcIndexBuffer[idx++];
                    if(Index[src]<0){
                        const auto& V=Original.ProcVertexBuffer[src];
                        Index[src]=Dest.ProcVertexBuffer.Add(V);
                        Dest.SectionLocalBox+=V.Position;
                    }
                    Dest.ProcIndexBuffer.Add(Index[src]);
                }
            }
            verified+=Dest.ProcIndexBuffer.Num();
            for(int i=head;i<idx;i++)Index[Original.ProcIndexBuffer[i]]=-1;
        }
        Valid&=verified==Original.ProcIndexBuffer.Num();
    }
    bool step(UProceduralMeshComponent*& Out){
        if(Cursor>=Loads.Num())return false;
        auto& Part=Loads[Cursor++];
        auto* Host=Origin->GetOwner();
        auto* Skin=NewObject<UProceduralMeshComponent>(Host);
        Host->AddInstanceComponent(Skin);
        Skin->SetupAttachment(Origin->GetAttachParent());
        Skin->SetMobility(EComponentMobility::Movable);
        Skin->SetRelativeTransform(Origin->GetRelativeTransform());
        Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Skin->SetGenerateOverlapEvents(false);
        Skin->SetCanEverAffectNavigation(false);
        Skin->SetCastShadow(Origin->CastShadow);
        Skin->bUseAsOccluder=false;
        Skin->SetMaterial(0,Origin->GetMaterial(Slots[Part.Slot]));
        Part.Mesh.bSectionVisible=false;
        Skin->SetProcMeshSection(0,Part.Mesh);
        Part.Mesh=FProcMeshSection();
        Skin->ComponentTags.Add(TEXT("TransitBay"));
        Skin->RegisterComponent();
        Out=Skin;return true;
    }
