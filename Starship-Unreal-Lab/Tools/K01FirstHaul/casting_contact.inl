// The reserve portals, glazed bridges and external carriage are installed
// as shared meshes. Chart each local triangle set once. Test each placement
// using the same swept hull and the same SAT as the active procedural slip.
namespace K01PortTraffic {
    using FTileIndex=UWayfarerNearStations::FCastingIndex;
    static const FStaticMeshLODResources* flightLOD(const UStaticMesh* Asset){
        auto* Render=Asset?Asset->GetRenderData():nullptr;
        if(!Render||Render->LODResources.Num()!=1)return nullptr;
        const auto& LOD=Render->LODResources[0];
        const auto& VB=LOD.VertexBuffers.PositionVertexBuffer;
        if(!VB.GetVertexData()||!VB.GetNumVertices()||!LOD.IndexBuffer.GetAllowCPUAccess()
            ||LOD.IndexBuffer.GetNumIndices()<=0||LOD.IndexBuffer.GetNumIndices()%3)return nullptr;
        return &LOD;
    }
    static bool layOut(const UStaticMesh* Asset,FTileIndex& Map0){
        const auto* LOD=flightLOD(Asset);
        if(!LOD)return false;
        const auto Id=LOD->IndexBuffer.GetArrayView();
        const auto& Vert=LOD->VertexBuffers.PositionVertexBuffer;
        if(Id.Num()!=LOD->IndexBuffer.GetNumIndices())return false;
        Map0.Count=Id.Num();
        Map0.Range.Reserve((Id.Num()+Scope-1)/Scope);
        for(int first=0;first<Id.Num();first+=Scope){
            FBox b(ForceInit);
            const int end=FMath::Min(first+Scope,Id.Num());
            for(int i=first;i<end;i++){
                if(uint32(Id[i])>=Vert.GetNumVertices())return false;
                b+=FVector(Vert.VertexPosition(Id[i]));
            }
            Map0.Range.Add(b);
            Map0.Bounds+=b;
        }
        for(int first=0;first<Map0.Range.Num();first+=Bundle){
            FBox b(ForceInit);
            for(int k=first;k<FMath::Min(first+Bundle,Map0.Range.Num());k++)b+=Map0.Range[k];
            Map0.Group.Add(b);
        }
        return !!Map0.Bounds.IsValid;
    }
    static bool chartCastings(const TArray<TWeakObjectPtr<UPrimitiveComponent>>& Pieces,
            TArray<UWayfarerNearStations::FCastingUse>& Out){
        TMap<const UStaticMesh*,TSharedPtr<FTileIndex>> Templates;
        for(auto Weak:Pieces){
            auto* Part=Cast<UStaticMeshComponent>(Weak.Get());
            if(!Part||!Part->ComponentHasTag(TEXT("ReserveLock")))continue;
            const UStaticMesh* Asset=Part->GetStaticMesh();
            auto& Tiles=Templates.FindOrAdd(Asset);
            if(!Tiles){
                Tiles=MakeShared<FTileIndex>();
                if(!layOut(Asset,*Tiles))return false;
            }
            auto& Use=Out.AddDefaulted_GetRef();
            Use.Part=Part;Use.Tiles=Tiles;
        }
        return true;
    }
    static bool freeOfCastings(const TArray<UWayfarerNearStations::FCastingUse>& Parts,
           FVector Start,FVector End,FQuat Rotation,FVector Half,FVector Delta,double Radius){
        for(const auto& Use:Parts){
            auto* Part=Cast<UStaticMeshComponent>(Use.Part.Get());
            if(!Part||!Use.Tiles)return false;
            const auto& Idx=*Use.Tiles;
            const FTransform T=Part->GetComponentTransform();
            const FVector A=T.InverseTransformPosition(Start),B=T.InverseTransformPosition(End);
            const FBox Query=FBox(A.ComponentMin(B),A.ComponentMax(B)).ExpandBy(Radius);
            if(!Query.Intersect(Idx.Bounds))continue;
            const auto* LOD=flightLOD(Part->GetStaticMesh());
            if(!LOD||LOD->IndexBuffer.GetNumIndices()!=Idx.Count)return false;
            const auto Ix=LOD->IndexBuffer.GetArrayView();
            const auto& VB=LOD->VertexBuffers.PositionVertexBuffer;
            auto p=[&](int j){
                return Rotation.UnrotateVector(T.TransformPosition(FVector(VB.VertexPosition(Ix[j])))-Start);
            };
            for(int n=0;n<Idx.Group.Num();n++){
                if(!Query.Intersect(Idx.Group[n]))continue;
                const int end=FMath::Min((n+1)*Bundle,Idx.Range.Num());
                for(int k=n*Bundle;k<end;k++){
                    if(!Query.Intersect(Idx.Range[k]))continue;
                    const int high=FMath::Min((k+1)*Scope,Idx.Count);
                    for(int i=k*Scope;i<high;i+=3){
                        if(crossesPanel(p(i),p(i+1),p(i+2),Half,Delta))return false;
                    }
                }
            }
        }
        return true;
    }
}
