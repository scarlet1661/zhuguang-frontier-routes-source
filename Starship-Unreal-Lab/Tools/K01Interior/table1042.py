"""Round H23: retain exact factory table surfaces, including normal and UV splits."""
def stage(patch):
    audit='HelmInstallAudit.inl'
    host='WayfarerKestrelHelm.cpp'
    patch(audit,'List VertsOut, IndicesOut;', 'List VertsOut, IndicesOut, TableAttrs, TableSections;')
    anchor='for(int32 IIdx=0;IIdx<IdxView.Num();++IIdx)IndicesOut.Add(V(int32(IdxView[IIdx])).Data);'
    patch(audit,anchor,anchor+"""
                    if(MeshPath.Contains(TEXT("batch_001_part_00180")) && Lod0Tris==261646){
                        for(const auto& Sec:LOD0.Sections){
                            TableSections.Add(V(int32(Sec.MaterialIndex)).Data);
                            TableSections.Add(V(int32(Sec.FirstIndex)).Data);
                            TableSections.Add(V(int32(Sec.NumTriangles)).Data);
                        }
                        const auto& Buf=LOD0.VertexBuffers.StaticMeshVertexBuffer;
                        if(Buf.GetAllowCPUAccess() && Buf.GetTangentData() && Buf.GetTexCoordData() &&
                           Buf.GetNumTexCoords() && int32(Buf.GetNumVertices())==Lod0Verts){
                            TSet<uint32> Exported;
                            for(int32 TriCorner=0;TriCorner<9874*3;++TriCorner){
                                const uint32 Id=IdxView[TriCorner];
                                if(Exported.Contains(Id) || Id>=Buf.GetNumVertices())continue;
                                Exported.Add(Id);
                                const auto Normal=Buf.VertexTangentZ(Id);
                                const auto Tex=Buf.GetVertexUV(Id,0);
                                TableAttrs.Add(V(int32(Id)).Data);
                                TableAttrs.Add(V(double(Normal.X)).Data);TableAttrs.Add(V(double(Normal.Y)).Data);
                                TableAttrs.Add(V(double(Normal.Z)).Data);
                                TableAttrs.Add(V(double(Tex.X)).Data);TableAttrs.Add(V(double(Tex.Y)).Data);
                            }
                        }
                    }""")
    patch(audit,'{"lod0Indices",IndicesOut}', '{"lod0Indices",IndicesOut},{"tableAttrs",TableAttrs},{"tableSections",TableSections}')
    anchor='        TMap<FString,FAirlockLeafBinding> ReadyLeaves;'
    patch(host,anchor,anchor+"""
        AActor* TableActor=Actors.FindRef(TEXT("part_00180"));
        auto* TableStock=TableActor?Cast<UStaticMeshComponent>(TableActor->GetRootComponent()):nullptr;
        auto OriginalTableSlot=[](const FString& Key)->int32{
            for(int32 J=0;J<10;++J)if(Key==FString::Printf(TEXT("DiningFactory%d"),J))return J;
            return INDEX_NONE;
        };""")
    anchor='            const auto Follow=S(D,"movesWith");'
    patch(host,anchor,"""            const int32 FactorySlot=OriginalTableSlot(S(D,"name"));
            if(FactorySlot!=INDEX_NONE &&
               (!TableStock || !TableStock->GetMaterial(FactorySlot) || !Mesh || Mesh->GetStaticMaterials().Num()!=1)){
                Status.MissingAssets.Add(AssetPath+TEXT(":table_source_surface"));
            }
"""+anchor)
    anchor='                C->SetStaticMesh(Mesh);'
    patch(host,anchor,anchor+"""
                const int32 OriginalSlot=OriginalTableSlot(S(D,"name"));
                if(OriginalSlot!=INDEX_NONE){
                    C->SetMaterial(0,TableStock->GetMaterial(OriginalSlot));
                    UE_LOG(LogTemp,Display,TEXT("Habitat table slot %d restored %s"),OriginalSlot,*C->GetMaterial(0)->GetName());
                }""")

