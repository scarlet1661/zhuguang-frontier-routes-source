// Use the same patterns in both the author stand and the client. The pad
// is rendered exclusively by the flexible procedural mesh in the latter.
bool MessPad(UProceduralMeshComponent& Cover, UMaterialInterface& Original){
    Metal Pad;
    livedQuarters(Pad,true);
    auto* Welt=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WaySaddle.M_WaySaddle"));
    auto* Oat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayCanvas.M_WayCanvas"));
    if(!Welt||!Oat)return false;
    UMaterialInterface* Stock[]={Oat,Welt,&Original};
    int32 j=0;
    for(int i:{int(Primer),int(Seal),int(Porcelain)}){
        auto& B=Pad.Sections[i];
        Cover.SetMaterial(j,Stock[j]);
        Cover.CreateMeshSection(j,B.Vertex,B.Face,B.Normal,B.UV,TArray<FColor>(),B.Tangent,false);
        ++j;
    }
    return true;
}
