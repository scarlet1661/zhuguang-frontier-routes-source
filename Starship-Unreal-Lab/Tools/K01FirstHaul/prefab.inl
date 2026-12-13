// Ready for GPU submission. No object, material or world pointer enters this
// record. Every section keeps its original palette index and collision triangles.
struct FlatPack {
    FProcMeshSection Sections[Count];
    bool Mapped=false;
    bool Valid=true;
    void copy(const Batch& From,int Finish,const TArray<V2>& Irradiance,const TArray<FColor>& Atlas){
        const int32 N=From.Vertex.Num();
        FProcMeshSection& To=Sections[Finish];
        auto& Vert=To.ProcVertexBuffer;
        if(From.Face.Num()%3!=0 || N<=0 || From.Normal.Num()!=N ||
           From.Tangent.Num()!=N || From.MidCm.Num()!=N ||
           From.SpanCm.Num()!=N || From.UV.Num()!=N || Irradiance.Num()!=N ||
           (Atlas.Num()>0&&Atlas.Num()!=N)){Valid=false;return;}
        Vert.SetNumUninitialized(N);
        for(int k=0;k<N;k++){
            FProcMeshVertex& V=Vert[k];
            V.Position=From.Vertex[k]; V.Normal=From.Normal[k]; V.Tangent=From.Tangent[k];
            V.UV0=From.UV[k]; V.UV1=From.MidCm[k]; V.UV2=From.SpanCm[k];
            V.UV3=Irradiance[k];
            V.Color=Atlas.IsEmpty()?FColor::White:Atlas[k];
            To.SectionLocalBox+=V.Position;
        }
        auto& F=To.ProcIndexBuffer;
        F.Reserve(From.Face.Num());
        for(int k=0;k<From.Face.Num();k+=3){
            const uint32 a=From.Face[k],b=From.Face[k+1],c=From.Face[k+2];
            if(a>=uint32(N)||b>=uint32(N)||c>=uint32(N)){Valid=false;return;}
            if(a!=b&&a!=c&&b!=c){F.Add(a);F.Add(b);F.Add(c);}
        }
    }
    void attach(UProceduralMeshComponent* Part,UMaterialInterface** Palette){
        check(IsInGameThread());
        check(Valid);
        // Allocate on the component before registering. Move large arrays in
        // place. The last Set refreshes actual bounds and physics once.
        int32 Total=0,Small=-1;
        for(int i=0;i<Count;i++)if(Sections[i].ProcIndexBuffer.Num()){
            if(Small<0 || Sections[i].ProcVertexBuffer.Num()<Sections[Small].ProcVertexBuffer.Num())Small=i;
            Total++;
        }
        check(Total>0);
        Part->SetProcMeshSection(Total-1,FProcMeshSection());
        int32 Wait=-1,Index=0;
        for(int i=0;i<Count;i++)if(Sections[i].ProcIndexBuffer.Num()){
            Part->SetMaterial(Index,Palette[i]);
            if(i==Small)Wait=Index;
            else *Part->GetProcMeshSection(Index)=MoveTemp(Sections[i]);
            ++Index;
        }
        Part->SetProcMeshSection(Wait,Sections[Small]);
        if(Mapped)Part->ComponentTags.Add(TEXT("PlateRegistered"));
        Part->ComponentTags.Add(TEXT("Preassembled"));
    }
};
