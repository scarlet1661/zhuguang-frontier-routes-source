namespace K01PortTraffic {
    constexpr int32 Scope=96;
    constexpr int32 Bundle=24;
    // The construction order follows the physical ribs and joins. Keep a
    // two-level set of bounds, no new world actors or cooked collision meshes.
    template<class FSection> static void index(FSection& Dest,const FProcMeshSection& Src){
        const auto& Vert=Src.ProcVertexBuffer;
        const auto& Id=Src.ProcIndexBuffer;
        Dest.Count=Id.Num();
        Dest.Range.Reserve((Id.Num()+Scope-1)/Scope);
        for(int first=0; first<Id.Num();first+=Scope){
            FBox b(ForceInit);
            int end=FMath::Min(first+Scope,Id.Num());
            for(int i=first;i<end;++i)b+=Vert[Id[i]].Position;
            Dest.Range.Add(b);
        }
        for(int first=0;first<Dest.Range.Num();first+=Bundle){
            FBox b(ForceInit);
            for(int i=first;i<FMath::Min(first+Bundle,Dest.Range.Num());i++)b+=Dest.Range[i];
            Dest.Group.Add(b);
        }
    }
    static void cache(UPrimitiveComponent* Source,TArray<typename UWayfarerNearStations::FSurfaceStrip>& Out){
        if(auto* Hull=Cast<UProceduralMeshComponent>(Source)){
            for(int index=0;index<Hull->GetNumSections();++index){
                const auto* Section=Hull->GetProcMeshSection(index);
                if(Section&&!Section->ProcIndexBuffer.IsEmpty()){
                    auto& Strip=Out.AddDefaulted_GetRef();
                    Strip.Ref=Hull;Strip.Section=index;
                    K01PortTraffic::index(Strip,*Section);
                }
            }
        }
    }
    // K01_INTERVAL
}
bool UWayfarerNearStations::PierClear(const FString& Id,const FVector Start,const FVector End,
        const FQuat Rotation,const FVector Half) const{
    using namespace K01PortTraffic;
    const auto* G=Groups.Find(Id);
    if(!G||!G->Ready||G->Skin.IsEmpty()||!ActiveEnabled||Id!=ActiveId)return true;
    const FVector Delta=Rotation.UnrotateVector(End-Start);
    const double Radius=Half.Size()+.1;
    for(const auto& S:G->Skin){
        auto* Hull=Cast<UProceduralMeshComponent>(S.Ref.Get());
        if(!Hull)continue;
        const FTransform T=Hull->GetComponentTransform();
        const FVector A=T.InverseTransformPosition(Start),B=T.InverseTransformPosition(End);
        const FBox Query=FBox(A.ComponentMin(B),A.ComponentMax(B)).ExpandBy(Radius);
        auto* Sec=Hull->GetProcMeshSection(S.Section);
        if(!Sec||S.Count!=Sec->ProcIndexBuffer.Num())return false;
        if(!Query.Intersect(Sec->SectionLocalBox))continue;
        const auto& Vert=Sec->ProcVertexBuffer;
        const auto& Ix=Sec->ProcIndexBuffer;
        auto corner=[&](int ix){
            return Rotation.UnrotateVector(T.TransformPosition(Vert[Ix[ix]].Position)-Start);
        };
        for(int k=0;k<S.Group.Num();k++){
            if(!Query.Intersect(S.Group[k]))continue;
            const int end=FMath::Min((k+1)*Bundle,S.Range.Num());
            for(int t=k*Bundle;t<end;t++){
                if(!Query.Intersect(S.Range[t]))continue;
                const int high=FMath::Min((t+1)*Scope,S.Count);
                for(int j=t*Scope;j<high;j+=3){
                    if(crossesPanel(corner(j),corner(j+1),corner(j+2),Half,Delta))return false;
                }
            }
        }
    }
    return true;
}
