// The original dining seat asset supplies a measured displacement cloud.
// Transfer it once at assembly to the new cushion, welt and lock stitch.
// All three use a single continuous field; no per-frame proximity searches.
    const auto Source=MoveTemp(MessCover);
    if(!WFBerth::MessPad(*Cover,*Original->GetMaterial(0)))return false;
    MessPositions.Reset();MessNormals.Reset();MessTangents.Reset();
    constexpr double Range=4.15;
    constexpr int32 NX=17,NY=15,NZ=6;
    auto address=[](const FVector& X){
        const auto I=FMath::FloorToInt((X.X-195.)/Range);
        const auto J=FMath::FloorToInt((X.Y-145.)/Range);
        const auto K=FMath::FloorToInt((X.Z-39.)/Range);
        return (K*NY+J)*NX+I;
    };
    TArray<TArray<int32>> Grid;
    Grid.SetNum(NX*NY*NZ);
    for(int32 J=0;J<Source.Num();++J){
        const int32 Cell=address(Source[J].Rest);
        if(!Grid.IsValidIndex(Cell))return false;
        Grid[Cell].Add(J);
    }
    double MaxDepth=0.;
    const FVector Basis[]={FVector::XAxisVector,FVector::YAxisVector,FVector::ZAxisVector};
    for(int32 Cloth=0;Cloth<3;++Cloth){
        const auto* S=Cover->GetProcMeshSection(Cloth);
        if(!S||S->ProcVertexBuffer.Num()==0)return false;
        for(const auto& Corner:S->ProcVertexBuffer){
            FMessCushionVertex P;
            P.Rest=Corner.Position;
            P.Normal=Corner.Normal;
            P.Tangent=Corner.Tangent.TangentX;
            P.bFlip=Corner.Tangent.bFlipTangentY;
            FVector Datum=P.Rest;
            Datum.Z=47.+(P.Rest.Z-48.2)*(7.55/7.18);
            const int32 Cell=address(Datum);
            double mass=0.;
            FVector motion=FVector::ZeroVector,gradient=motion;
            FVector columns[]={motion,motion,motion};
            for(int32 k=-1;k<=1;k++)for(int32 j=-1;j<=1;j++)for(int32 i=-1;i<=1;i++){
                const int32 bin=Cell+i+NX*(j+NY*k);
                if(!Grid.IsValidIndex(bin))continue;
                for(const int32 Id:Grid[bin]){
                    const auto& Trace=Source[Id];
                    FVector delta=Trace.Rest-Datum;
                    const double q=1.-delta.SizeSquared()/(Range*Range);
                    if(q<=0.)continue;
                    const double weight=q*q*q;
                    const FVector grad=delta*(6.*q*q/(Range*Range));
                    mass+=weight;motion+=Trace.Offset*weight;gradient+=grad;
                    for(int b=0;b<3;b++)columns[b]+=Trace.Offset*grad[b];
                }
            }
            if(mass<1.e-8)return false;
            P.Offset=motion/mass;
            MaxDepth=FMath::Max(MaxDepth,-P.Offset.Z);
            for(int b=0;b<3;b++){
                const double Scale=b==2?7.55/7.18:1.;
                columns[b]=Basis[b]+(columns[b]-P.Offset*gradient[b])*(Scale/mass);
            }
            const auto bend=[&](const FVector& D){return columns[0]*D.X+columns[1]*D.Y+columns[2]*D.Z;};
            const auto T= P.Tangent-P.Normal*(P.Normal|P.Tangent);
            P.LoadTangent=bend(T).GetSafeNormal();
            P.LoadNormal=(P.LoadTangent^bend(P.Normal^T)).GetSafeNormal();
            if(P.LoadNormal.IsNearlyZero()||P.LoadTangent.IsNearlyZero()||P.Offset.Size()>2.7)return false;
            MessCover.Add(P);
        }
    }
    UE_LOG(LogTemp,Display,TEXT("K01 chair cover: %d flexible vertices; %.3f cm deflection"),MessCover.Num(),MaxDepth);
    if(MaxDepth<1.9||MaxDepth>2.7)return false;
    Original->SetVisibility(false,false);
    Cover->SetCastShadow(true);
