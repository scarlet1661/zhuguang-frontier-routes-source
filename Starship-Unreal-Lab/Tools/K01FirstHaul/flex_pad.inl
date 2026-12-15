    int32 Cursor=0;
    for(int32 j=0;j<3;++j){
        const int32 Size=MessDeform->GetProcMeshSection(j)->ProcVertexBuffer.Num();
        MessPositions.SetNumUninitialized(Size,EAllowShrinking::No);
        MessNormals.SetNumUninitialized(Size,EAllowShrinking::No);
        MessTangents.SetNum(Size,EAllowShrinking::No);
        for(int32 i=0;i<Size;++i){
            const auto& V=MessCover[Cursor++];
            MessPositions[i]=V.Rest+V.Offset*MessWeight;
            MessNormals[i]=FMath::Lerp(V.Normal,V.LoadNormal,MessWeight).GetSafeNormal();
            MessTangents[i]=FProcMeshTangent(FMath::Lerp(V.Tangent,V.LoadTangent,MessWeight).GetSafeNormal(),V.bFlip);
        }
        MessDeform->UpdateMeshSection(j,MessPositions,MessNormals,TArray<FVector2D>(),TArray<FColor>(),MessTangents);
    }