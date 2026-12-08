"""Generate fixed six-strap comparison from the already accepted MAIN382 audit."""
import json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def main():
    src=(LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerAssets382Audit.inl').read_text('utf-8-sig')
    src=once(src,'{"testOnly",false}','{"testOnly",true}')
    src=once(src,'review382 isolated cargo labels','review383 isolated six straps')
    src=once(src,'    if(!ActionsDone){',r'''    auto Strap=[&](bool Candidate){
        TArray<UStaticMeshComponent*> Cs;R.Cargo->GetComponents(Cs);TSet<FString> Ids;int Changed=0;
        TMap<UStaticMeshComponent*,UMaterialInterface*> Other;TMap<UStaticMeshComponent*,FTransform> Poses;
        UMaterialInterface* Original=nullptr;UMaterialInstanceDynamic* Private=nullptr;
        for(auto* C:Cs){UStaticMesh* Mesh=C->GetStaticMesh();if(!Mesh)continue;const FString N=Mesh->GetName();bool Target=false;
            for(int Id=470;Id<=475;++Id)Target|=N.EndsWith(FString::Printf(TEXT("_cpart_%05d"),Id));
            if(!Target){Other.Add(C,C->GetMaterial(0));continue;}
            if(Mesh->GetStaticMaterials().Num()!=1||Mesh->GetMaterial(0)->GetName()!=TEXT("MI_cmat_0004"))return false;
            if(!Original)Original=Mesh->GetMaterial(0);if(Original!=Mesh->GetMaterial(0))return false;
            C->SetMaterial(0,Original);Poses.Add(C,C->GetComponentTransform());Ids.Add(N);Changed++;
        }
        if(Ids.Num()!=6||!Original)return false;
        float OldBroad=0;FLinearColor OldTint;
        if(!Original->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Broad")),OldBroad)||!Original->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Tint")),OldTint))return false;
        if(Candidate){Private=UMaterialInstanceDynamic::Create(Original,&R,TEXT("MI_cmat_0004_S1SecuredStrap_Test383"));if(!Private)return false;
            Private->SetVectorParameterValue(TEXT("Tint"),FLinearColor(.60f,.42f,.14f,1));Private->SetScalarParameterValue(TEXT("Broad"),.12f);
            for(auto& Pair:Poses)Pair.Key->SetMaterial(0,Private);
            for(auto Param:{TEXT("Family"),TEXT("Metallic"),TEXT("Roughness"),TEXT("Stain"),TEXT("Variation"),TEXT("Patterned")}){
                float A=0,B0=0;if(!Original->GetScalarParameterValue(FMaterialParameterInfo(Param),A)||!Private->GetScalarParameterValue(FMaterialParameterInfo(Param),B0)||A!=B0)return false;}
            for(auto Param:{TEXT("Detail"),TEXT("Fabric"),TEXT("Pattern")}){UTexture *A=nullptr,*B0=nullptr;
                if(!Original->GetTextureParameterValue(FMaterialParameterInfo(Param),A)||!Private->GetTextureParameterValue(FMaterialParameterInfo(Param),B0)||A!=B0)return false;}
        }
        for(auto& Pair:Other)if(Pair.Key->GetMaterial(0)!=Pair.Value)return false;
        for(auto& Pair:Poses)if(!Pair.Key->GetComponentTransform().Equals(Pair.Value,.00001)||Pair.Key->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)return false;
        float NowBroad=0;FLinearColor NowTint;Original->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Broad")),NowBroad);Original->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Tint")),NowTint);
        if(OldBroad!=NowBroad||OldTint!=NowTint)return false;
        Metrics.Add(V(Make({{"step",Step},{"candidate",Candidate},{"uniqueStrapAssets",Ids.Num()},{"strapComponents",Changed},{"untouchedOtherComponents",Other.Num()},{"sharedMaterialUnchanged",true},{"unchangedScalarsAndTextures",true},{"originalTint",OldTint.ToString()},{"originalBroad",OldBroad}})).Data);return true;
    };
    if(!ActionsDone){''')
    old='if(!Applied){Layout(Step==0?0:1);const TCHAR* Names[]={TEXT("ore-parts-F12"),TEXT("water-food-F12"),TEXT("struts-seat"),TEXT("struts-left"),TEXT("struts-right"),TEXT("struts-upper")};Name=Names[Step];Applied=true;Warm=0;}'
    new='if(!Applied){Layout(Step<2?0:1);if(!Need(Strap(Step%2==1),TEXT("review383 exact six strap assets private MID preserves other components")))return Result(false);const TCHAR* Names[]={TEXT("ore-parts-baseline"),TEXT("ore-parts-strap"),TEXT("water-food-baseline"),TEXT("water-food-strap")};Name=Names[Step];Applied=true;Warm=0;}'
    src=once(src,old,new)
    src=once(src,'const FVector Local=Step<2?FVector(-200,30,166):FVector(725,0,187);','const FVector Local=FVector(-200,30,166);')
    src=once(src,'(Step<2?FRotator(-2.7261769,-176.0995062,0):FRotator(Step==5?25:0,Step==3?-25:Step==4?25:0,0)).Quaternion()','FRotator(-2.7261769,-176.0995062,0).Quaternion()')
    src=once(src,'{"sameF12",Step<2}','{"sameF12",true}')
    src=once(src,'if(Step==5){','if(Step==3){')
    (HERE/'CargoAudit.inl').write_text(src,'utf-8')
    cap=(LAB/'Tools/Review380/capture.py').read_text('utf-8-sig')
    cap=once(cap,"OUT = LAB / 'Automation/Evidence/Review380'","OUT = LAB / 'Automation/Evidence/Review383'")
    cap=once(cap,"SHOTS = {108: ['ore-parts-F12','water-food-F12','water-food-side-diagnostic']}","SHOTS = {110: ['ore-parts-baseline','ore-parts-strap','water-food-baseline','water-food-strap']}")
    cap=once(cap,"RESULT_LABEL='shipping-r2'","RESULT_LABEL='cargo-shipping'")
    cap=once(cap,"PROBE = LAB/'Tools/Review380/cargo.inl'","PROBE = LAB/'Tools/Review383/CargoAudit.inl'")
    start=cap.index('def edit_source(');end=cap.index('\ndef accepted(',start)
    cap=cap[:start]+'''def edit_source(name,raw):
    assert name=='WayfarerAssets382Audit.inl'
    return PROBE.read_bytes()

def build():
    seed=native_identity()
    sys.path.insert(0,str(LAB/'Tools/Patrol334'));import flight_audit as builder
    builder.OUT=OUT/'cargo-shipping';builder.OUT.mkdir(parents=True,exist_ok=True)
    assert not (builder.OUT/'build.json').exists()
    write(OUT/'cargo-inputs.json',dict(sourceSha256=sha(PROBE),seedSha256=sha(seed)))
    builder.build(prepare=native_identity,audit=LAB/SOURCE/'Private/WayfarerPatch323Audit.inl',
        edit_names={'WayfarerAssets382Audit.inl'},edit_source=edit_source,marker='review383 isolated six straps')

''' +cap[end:]
    cap=once(cap,"OUT/'audit-inputs-r2.json'","OUT/'cargo-inputs.json'")
    cap=once(cap,"    assert identity['adapterSha256']==sha(Path(__file__).with_name('labels.inl'))\n",'')
    cap=cap.replace("OUT/'shipping-r2/","OUT/'cargo-shipping/")
    cap=once(cap,"binary=OUT/'shipping-r2'/EXE.name","binary=OUT/'cargo-shipping'/EXE.name")
    cap=once(cap,"Session372/normal/static.json","Review382/normal/static.json")
    cap=cap.replace('version=372','version=382').replace('Wayfarer-Playable-372/Windows','Wayfarer-Playable-382/Windows').replace("static['version']==372","static['version']==382")
    cap=once(cap,"task='MAIN380'","task='MAIN383'")
    cap=cap.replace('Review380-test-','Review383-straps-')
    a=cap.index("        assets=read(ASSET_OUT/'cooked-assets.json')");b=cap.index('        fixture =',a)
    cap=cap[:a]+"        state['productionCookUnmodified']=True\n"+cap[b:]
    cap=once(cap,"SHOTS={108:[]}","SHOTS={110:[]}")
    (HERE/'cargo_capture.py').write_text(cap,'utf-8')
    compile(cap,str(HERE/'cargo_capture.py'),'exec')
    print('Fixed isolated capture generated; no production or frozen asset modified.')
if __name__=='__main__':main()
