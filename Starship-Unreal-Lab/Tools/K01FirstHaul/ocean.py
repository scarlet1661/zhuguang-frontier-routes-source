"""Reuse the original epoch's system projection, colour atlas, moons and night lights."""
def install(read,write,unit,patch,version):
    name='WayfarerWorldReference.cpp'
    old='Screen->SetStaticMesh(Mesh);Dynamic=UMaterialInstanceDynamic::Create(Parent,this);Screen->SetMaterial(0,Dynamic);Ready=Dynamic!=nullptr;'
    s=patch(read(name),old,"""auto* Orbit=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulOcean/M_Orbit.M_Orbit"));
    if(!Orbit)return false;
    Dynamic=UMaterialInstanceDynamic::Create(Orbit,this);
    if(!Dynamic)return false;
    // Texture parameters are borrowed from the *installed* W01 material,
    // preserving moon, giant, coastlines and existing settlement locations.
    for(const TCHAR* Source:{TEXT("Agri"),TEXT("Moon"),TEXT("Giant"),TEXT("Night")}){
        UTexture* Asset=nullptr;
        if(!Parent->GetTextureParameterValue(FHashedMaterialParameterInfo(Source),Asset)||!Asset)return false;
        Dynamic->SetTextureParameterValue(FName(Source),Asset);
    }
    Screen->SetStaticMesh(Mesh);Screen->SetMaterial(0,Dynamic);Ready=true;""")
    write(name,s)
