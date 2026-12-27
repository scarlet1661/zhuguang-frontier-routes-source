// WFLiftOff::Carve normally reads the cooked LOD. FirstHaulPress is a
// legacy cook without CPU access. Reuse the exact FBX corners only while
// the corresponding full shell straddles the pressure door. No GPU stall,
// new materials, new game actors, collisions or second visible case.
struct FCorner307 {
    float X,Y,Z,Nx,Ny,Nz,Tx,Ty,Tz,U,V,Flip;
    FVector Location()const{return FVector(X,Y,Z);}
    Vertex Unpack()const{
        Vertex v;
        v.Position=Location();
        v.Normal=FVector(Nx,Ny,Nz);
        v.Tangent=FProcMeshTangent(FVector(Tx,Ty,Tz),Flip>0.f);
        v.UV0=FVector2D(U,V);
        v.Color=FColor::White;
        return v;
    }
};
static_assert(sizeof(FCorner307)==48);
struct FPress307{
    TArray<FCorner307> V;
    TArray<uint16> I;
    FBox Size=FBox(ForceInit);
};
template<SIZE_T N>
static FPress307 ReadPress307(const TCHAR* const (&Blocks)[N],int32 count,int32 loop){
    FPress307 r;
    FString text;
    for(const auto* piece:Blocks)text+=piece;
    TArray<uint8> packed,stream;
    const int32 size=count*sizeof(FCorner307);
    stream.SetNumUninitialized(size+loop*sizeof(uint16));
    if(!FBase64::Decode(text,packed)||!FCompression::UncompressMemory(NAME_Zlib,
        stream.GetData(),stream.Num(),packed.GetData(),packed.Num()))return {};
    r.V.SetNumUninitialized(count);
    r.I.SetNumUninitialized(loop);
    FMemory::Memcpy(r.V.GetData(),stream.GetData(),size);
    FMemory::Memcpy(r.I.GetData(),stream.GetData()+size,loop*sizeof(uint16));
    for(const auto i:r.I)if(i>=count)return {};
    for(const auto& v:r.V)r.Size+=v.Location();
    return r;
}
__PRESS_ORIGINALS__
static bool Pressing307(UStaticMeshComponent* src,const FBoxCut& cut,
    const FTransform& pose,UProceduralMeshComponent& target){
    const UStaticMesh* sm=src->GetStaticMesh();
    if(!sm||cut.Count!=1||!src->GetMaterial(0))return false;
    const auto id=sm->GetFName();
    static const FName Small(TEXT("SM_Insulated1")),Machinery(TEXT("SM_Insulated4"));
    if(id!=Small&&id!=Machinery)return false;
    const auto& stock=id==Small?Press1():Press4();
    const auto& box=sm->GetBoundingBox();
    if(stock.I.IsEmpty()||!stock.Size.Min.Equals(box.Min,.01)||!stock.Size.Max.Equals(box.Max,.01))return false;
    FProcMeshSection section;
    Trim(section,cut,pose,0u,stock.V.Num()-1,0u,stock.I.Num()/3,
        [&](uint32 i){return stock.V[i].Location();},
        [&](uint32 i){return stock.V[i].Unpack();},
        [&](uint32 i){return uint32(stock.I[i]);});
    if(!section.ProcIndexBuffer.IsEmpty()){
        target.SetProcMeshSection(0,section);
        target.SetMaterial(0,src->GetMaterial(0));
    }
    return true;
}
