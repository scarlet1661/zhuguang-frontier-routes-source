"""Check cooked data at the fitting point. No rebake and no changes to the signed 322 source."""
def install(change, read, unit):
    change('CabinPresentation.cpp',
    ('#ifndef WF_ZONES_102', '''namespace WFZones102 {
struct FFitReadback {
    const TCHAR* Reason=TEXT("not requested");
    int32 Shell=0, Belt=0, Paints=0, Slots=0, CPU=0, Lods=0, Flags=0, Faces=0, PaneCount=0;
    int32 Recoat[3]={}, ActualFaces=0, ActualSlots=0;
    double Elapsed=0;
};
static FFitReadback Stamp;
FString ReadFitting323(){
    return FString::Printf(TEXT("%s|root=%d belt=%d jobs=%d slots=%d cpu=%d lods=%d access=%d faces=%d glass=%d leaf=%d rim=%d sill=%d output=%d finishes=%d ms=%.2f"),
        Stamp.Reason,Stamp.Shell,Stamp.Belt,Stamp.Paints,Stamp.Slots,Stamp.CPU,Stamp.Lods,Stamp.Flags,Stamp.Faces,Stamp.PaneCount,
        Stamp.Recoat[0],Stamp.Recoat[1],Stamp.Recoat[2],Stamp.ActualFaces,Stamp.ActualSlots,Stamp.Elapsed);
}
}
#ifndef WF_ZONES_102'''),
    ('    Reason=TEXT("no readable mesh");','''    Stamp.Slots=From.GetStaticMaterials().Num();
    Stamp.CPU=From.bAllowCPUAccess;
    Stamp.Lods=Old?Old->LODResources.Num():0;
    Reason=TEXT("no readable mesh");'''),
    ('    if(!Count||int32(Att.GetNumVertices())!=Count', '''    Stamp.Flags=int(Pos.GetAllowCPUAccess())+2*int(Att.GetAllowCPUAccess())+4*int(Lod.IndexBuffer.GetAllowCPUAccess())+8*int(Pos.GetVertexData()!=nullptr)+16*int(Att.GetTangentData()!=nullptr)+32*int(Att.GetTexCoordData()!=nullptr);
    Stamp.Faces=Lod.GetNumTriangles();
    if(!Count||int32(Att.GetNumVertices())!=Count'''),
    ('    if(Panes!=PaneFaces', '''    Stamp.PaneCount=Panes;
    for(int32 I=0;I<3;++I)Stamp.Recoat[I]=Repainted[I];
    if(Panes!=PaneFaces'''),
    ('    if(!Mesh){\n        UE_LOG(LogTemp,Error,TEXT("K01 zones', '''    Stamp.Reason=Reason;
    Stamp.Elapsed=(FPlatformTime::Seconds()-Start)*1000.;
    if(!Mesh){
        UE_LOG(LogTemp,Error,TEXT("K01 zones'''),
    ('    Fits->SetStaticMesh(Mesh);','''    if(!Fits->SetStaticMesh(Mesh)||Fits->GetStaticMesh()!=Mesh){
        Stamp.Reason=TEXT("mount rejected");
        return false;
    }
    Stamp.ActualFaces=Fits->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles();
    Stamp.ActualSlots=Fits->GetNumMaterials();'''),
    ('    if(!Shell||!Fit(*Shell)||!Belt)return;', '''    Stamp=FFitReadback{};
    Stamp.Paints=Painted.Num();
    Stamp.Shell=Shell!=nullptr;
    Stamp.Belt=Belt!=nullptr;
    Stamp.Reason=TEXT("missing crown");
    if(!Shell||!Fit(*Shell)||!Belt)return;'''))

def observer(hud, patch):
    hud=patch(hud, '#include "WayfarerClientHUD.h"', '#include "WayfarerClientHUD.h"\nnamespace WFZones102 {FString ReadFitting323();}')
    key='if(Op==TEXT("state")&&Arg==TEXT("look302")){'
    return patch(hud,key,key+'\n        Packet->SetStringField(TEXT("skin323"),WFZones102::ReadFitting323());')
