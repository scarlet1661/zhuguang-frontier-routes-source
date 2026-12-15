// Applied only to the private editor copy of K-01. No geometry guessed from
// a bounding box. The input is the authoring mesh in component centimetres.
#include "FirstHaulFrame.h"
#include "Engine/StaticMesh.h"
#include "MeshDescription.h"
#include "MeshElementRemappings.h"
#include "StaticMeshAttributes.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_MODULE(FDefaultModuleImpl,FirstHaulFrame)

int32 UFirstHaulFrame::Recess(UStaticMesh* Frame, const TArray<FVector>& Corners, int32 Removed, bool bCut)
{
    if (!IsRunningCommandlet() || !Frame || Frame->GetPathName() != TEXT("/Game/Wayfarer/Meshes/batch_013_part_02460.batch_013_part_02460")
        || Frame->GetNumSourceModels()!=1 || Removed<1 || Removed>200 || Corners.Num()!=1931*3)
        return -1;
    FMeshDescription* Sheet = Frame->GetMeshDescription(0);
    if (!Sheet || Sheet->Triangles().Num()!=(1931-(bCut?0:Removed)) || Sheet->PolygonGroups().Num()!=2) return -2;
    FStaticMeshAttributes Attributes(*Sheet);
    const auto MaterialSlots=Attributes.GetPolygonGroupMaterialSlotNames();
    TArray<FTriangleID> ToCut;
    const int32 Count=Sheet->Triangles().Num();
    TBitArray<> Used(false,1931);
    // The FBX and the editor may reorder indices or reverse winding.
    // Check all three corners in every face, once only, within 0.01 mm.
    for (FTriangleID Face:Sheet->Triangles().GetElementIDs())
    {
        const auto Ids=Sheet->GetTriangleVertices(Face);
        const FVector V[]{FVector(Sheet->GetVertexPosition(Ids[0])),FVector(Sheet->GetVertexPosition(Ids[1])),FVector(Sheet->GetVertexPosition(Ids[2]))};
        int32 Match=INDEX_NONE;
        for (int32 J=(bCut?0:Removed);J<1931 && Match==INDEX_NONE;++J)
        {
            if (Used[J]) continue;
            const FVector* Q=&Corners[J*3];
            for (int32 T=0;T<3;++T)
                if (V[0].Equals(Q[T],.001) &&
                    ((V[1].Equals(Q[(T+1)%3],.001) && V[2].Equals(Q[(T+2)%3],.001)) ||
                     (V[2].Equals(Q[(T+1)%3],.001) && V[1].Equals(Q[(T+2)%3],.001))))
                { Match=J; break; }
        }
        if (Match==INDEX_NONE) return -3;
        Used[Match]=true;
        if (Match<Removed)
        {
            if (MaterialSlots[Sheet->GetTrianglePolygonGroup(Face)]!=FName(TEXT("mat_0239"))) return -4;
            ToCut.Add(Face);
        }
    }
    if (ToCut.Num()!=(bCut?Removed:0)) return -5;
    if (!bCut) return Count;
    Frame->Modify();
    Sheet->DeleteTriangles(ToCut);
    FElementIDRemappings Remap;
    Sheet->Compact(Remap);
    if (Sheet->Triangles().Num()!=Count-Removed || Sheet->PolygonGroups().Num()!=2) return -6;
    UStaticMesh::FCommitMeshDescriptionParams Params;
    Params.bUseHashAsGuid=true;
    Frame->CommitMeshDescription(0,Params);
    Frame->Build(true);
    return Count-Removed;
}

int32 UFirstHaulFrame::BedLiner(UStaticMesh* Frame, const TArray<FVector>& Old, const TArray<FVector>& NewPositions, const TArray<FVector>& Tabs, bool bChange)
{
    if (!IsRunningCommandlet() || !Frame || Frame->GetPathName()!=TEXT("/Game/Wayfarer/Meshes/batch_010_part_01838.batch_010_part_01838")
        || Frame->GetNumSourceModels()!=1 || Old.Num()!=21 || NewPositions.Num()!=21 || Tabs.Num()!=36) return -1;
    FMeshDescription* Sheet=Frame->GetMeshDescription(0);
    if (!Sheet || Sheet->Triangles().Num()!=(bChange?2559:2547) || Sheet->PolygonGroups().Num()!=1) return -2;
    FStaticMeshAttributes Attributes(*Sheet);
    auto Normals=Attributes.GetVertexInstanceNormals();
    auto Tangents=Attributes.GetVertexInstanceTangents();
    TMap<FVertexID,FVector3f> Changes;
    for(int32 J=0;J<Old.Num();++J)
    {
        if(Old[J].ContainsNaN() || NewPositions[J].ContainsNaN() ||
            FVector::Dist(Old[J],NewPositions[J])>2.5 || Old[J].Equals(NewPositions[J],.01)) return -3;
        const FVector& Expected=bChange?Old[J]:NewPositions[J];
        int32 Hits=0;
        for(FVertexID Id:Sheet->Vertices().GetElementIDs())
        {
            if(FVector(Sheet->GetVertexPosition(Id)).Equals(Expected,.001))
            {
                if(Changes.Contains(Id)) return -4;
                Changes.Add(Id,FVector3f(NewPositions[J]));
                ++Hits;
            }
        }
        if(Hits==0) return -5;
    }
    TMap<FVertexInstanceID,FVector3f> NormalSum,TangentSum;
    TArray<FTriangleID> Trim;
    TBitArray<> Used(false,12);
    int32 Affected=0;
    for (FTriangleID Face:Sheet->Triangles().GetElementIDs())
    {
        const auto Ids=Sheet->GetTriangleVertices(Face);
        if(!Changes.Contains(Ids[0]) && !Changes.Contains(Ids[1]) && !Changes.Contains(Ids[2])) continue;
        if(bChange)
        {
            const FVector V[]{FVector(Sheet->GetVertexPosition(Ids[0])),FVector(Sheet->GetVertexPosition(Ids[1])),FVector(Sheet->GetVertexPosition(Ids[2]))};
            int32 Index=INDEX_NONE;
            for(int32 I=0;I<12 && Index==INDEX_NONE;++I)
            {
                if(Used[I]) continue;
                const FVector* Q=&Tabs[I*3];
                for(int32 J=0;J<3;++J)
                    if(V[0].Equals(Q[J],.001) &&
                        ((V[1].Equals(Q[(J+1)%3],.001) && V[2].Equals(Q[(J+2)%3],.001)) ||
                        (V[2].Equals(Q[(J+1)%3],.001) && V[1].Equals(Q[(J+2)%3],.001))))
                    { Index=I;break; }
            }
            if(Index!=INDEX_NONE) {Used[Index]=true; Trim.Add(Face);continue;}
        }
        ++Affected;
        if(!bChange) continue;
        FVector3f A[3], B[3];
        for(int32 I=0;I<3;++I)
        {
            A[I]=Sheet->GetVertexPosition(Ids[I]);
            B[I]=Changes.Contains(Ids[I])?Changes[Ids[I]]:A[I];
        }
        const FVector3f From=((A[1]-A[0])^(A[2]-A[0])).GetSafeNormal();
        const FVector3f To=((B[1]-B[0])^(B[2]-B[0])).GetSafeNormal();
        if((From|To)<.99f) return -6;
        const FQuat4f Q=FQuat4f::FindBetweenNormals(From,To);
        for (FVertexInstanceID VI:Sheet->GetTriangleVertexInstances(Face))
        {
            NormalSum.FindOrAdd(VI,FVector3f::ZeroVector)+=Q.RotateVector(Normals[VI]);
            TangentSum.FindOrAdd(VI,FVector3f::ZeroVector)+=Q.RotateVector(Tangents[VI]);
        }
    }
    if(Affected!=28 || Trim.Num()!=(bChange?12:0)) return -7;
    if(!bChange) return Affected;
    Frame->Modify();
    auto Positions=Attributes.GetVertexPositions();
    for(const auto& Pair:Changes)Positions[Pair.Key]=Pair.Value;
    for(const auto& Pair:NormalSum)
    {
        const FVector3f N=Pair.Value.GetSafeNormal(), V=TangentSum[Pair.Key];
        Normals[Pair.Key]=N;
        Tangents[Pair.Key]=(V-(V|N)*N).GetSafeNormal();
    }
    Sheet->DeleteTriangles(Trim);
    FElementIDRemappings Remap;
    Sheet->Compact(Remap);
    if(Sheet->Triangles().Num()!=2547 || Sheet->PolygonGroups().Num()!=1)return -8;
    UStaticMesh::FCommitMeshDescriptionParams Params;
    Params.bUseHashAsGuid=true;
    Frame->CommitMeshDescription(0,Params);
    Frame->Build(true);
    return Affected;
}
