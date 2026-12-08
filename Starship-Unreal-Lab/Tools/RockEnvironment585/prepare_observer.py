"""Prepare the four-image ordinary-client observer without changing runtime sources."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/RockEnvironment585'


def main():
    inputs = json.loads((E / 'reuse-inputs.json').read_bytes())
    source = L / 'Tools/RockMain583/observer.inl'
    code = source.read_text('utf-8').replace('RockMain583', 'RockEnvironment585').replace('rockMain583', 'rockEnvironment585').replace('rockmain583', 'environment585')
    start = code.index(' static TStrongObjectPtr<UStaticMesh> Before,After;static List Bindings;')
    end = code.index(' auto Site=', start)
    code = code[:start] + ''' struct FVariant {TStrongObjectPtr<UStaticMesh> Before,After;TStrongObjectPtr<UMaterialInterface> Material;};
 static TArray<FVariant> Variants;static List Bindings;
 auto Show=[&](bool Candidate){for(int32 I=0;I<Variants.Num();++I){auto* C=Visuals[I];const auto& P=Variants[I];
  C->SetStaticMesh(Candidate?P.After.Get():P.Before.Get());C->EmptyOverrideMaterials();if(Candidate)C->SetMaterial(0,P.Material.Get());}};
''' + code[end:]
    start = code.index('  for(auto* C:All)if(C->ComponentTags.Contains(TEXT("belt_mine/007/finish568")))')
    end = code.index('  ActionsDone=true;return {};', start)
    entries = []
    for row in inputs['instances']:
        entries.append('   {TEXT("%s"),{TEXT("%s"),TEXT("%s"),TEXT("%s"),%.10f,%.10f,%.10f}},' % (
            row['componentTag'], row['mesh'], row['visualAsset'], row['material'],
            row['scale'], row['DetailTiling'], row['SecondTiling']))
    replacement = '''  struct FExpected {FString Kind,Mesh,Parent;double Scale,Detail,Second;};
  const TMap<FString,FExpected> Expected={
''' + '\n'.join(entries) + '''
  };
  TSet<FString> Seen;bool Correct=true,Queries=true,Materials=true;int32 EnvironmentCount=0;
  for(auto* C:All){
   if(!C->ComponentTags.Contains(TEXT("MineEnvironment571")))continue;
   ++EnvironmentCount;
   const FString Tag=C->ComponentTags.Last().ToString();const auto* Want=Expected.Find(Tag);if(!Want)continue;
   if(Seen.Contains(Tag))return Fail(TEXT("environment585 duplicate environment ID"));Seen.Add(Tag);
   UStaticMesh* Mesh=C->GetStaticMesh();auto* MID=Cast<UMaterialInstanceDynamic>(C->GetMaterial(0));
   const FString ObjectPath=Want->Mesh+TEXT(".")+FPaths::GetBaseFilename(Want->Mesh);
   const FString ParentPath=Want->Parent+TEXT(".")+FPaths::GetBaseFilename(Want->Parent);
   if(!Mesh||!MID||!MID->Parent||Mesh->GetPathName()!=ObjectPath||MID->Parent->GetPathName()!=ParentPath)
    return Fail(TEXT("environment585 private reviewed visual and per-component material"));
   const FString OldPath=TEXT("/Game/World428/Finish568/Meshes/SM_W04_Mine_")+Want->Kind;
   auto* Old=LoadObject<UStaticMesh>(nullptr,*OldPath);if(!Old)return Fail(TEXT("environment585 baseline retained"));
   Correct &= Mesh!=Old&&Mesh->GetBoundingBox().Equals(Old->GetBoundingBox(),.03)&&
    Mesh->GetRenderData()->LODResources[0].GetNumTriangles()==Old->GetRenderData()->LODResources[0].GetNumTriangles()&&
    C->GetRelativeScale3D().Equals(FVector(Want->Scale),1e-6)&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
   UStaticMeshComponent* Query=nullptr;for(auto* Q:All)if(Q->ComponentTags.Contains(TEXT("MineEnvironmentContact571"))&&Q->ComponentTags.Contains(FName(*Tag)))Query=Q;
   Queries &= Query&&Query->GetStaticMesh()&&Query->GetStaticMesh()->GetPathName()==
    TEXT("/Game/World428/Placed/SM_W04_Mine_")+Want->Kind+TEXT(".SM_W04_Mine_")+Want->Kind&&
    Query->GetRelativeTransform().Equals(C->GetRelativeTransform());
   float Detail=0,Second=0;Materials &= MID->GetScalarParameterValue(FMaterialParameterInfo(TEXT("DetailTiling")),Detail)&&
    MID->GetScalarParameterValue(FMaterialParameterInfo(TEXT("SecondTiling")),Second)&&
    FMath::IsNearlyEqual(double(Detail),Want->Detail,1e-4)&&FMath::IsNearlyEqual(double(Second),Want->Second,1e-4);
   for(auto Param:{TEXT("CrackDarken"),TEXT("CrackRough"),TEXT("DetailNormal"),TEXT("DetailNormalCrack"),TEXT("MacroNormal"),TEXT("SecondNormal"),TEXT("SecondWeight"),TEXT("ToneAmount")}){
    float A0=0,B0=0;Materials &= MID->GetScalarParameterValue(FMaterialParameterInfo(Param),A0)&&MID->Parent->GetScalarParameterValue(FMaterialParameterInfo(Param),B0)&&A0==B0;
   }
   Visuals.Add(C);auto& P=Variants.AddDefaulted_GetRef();P.Before.Reset(Old);P.After.Reset(Mesh);P.Material.Reset(MID);
   Bindings.Add(V(Make({{"id",Tag},{"before",Old->GetPathName()},{"after",Mesh->GetPathName()},
    {"parent",MID->Parent->GetPathName()},{"scale",Want->Scale},{"DetailTiling",double(Detail)},{"SecondTiling",double(Second)},
    {"query",Query&&Query->GetStaticMesh()?Query->GetStaticMesh()->GetPathName():FString()},
    {"component",C->GetPathName()},{"relativeTransform",C->GetRelativeTransform().ToString()}})).Data);
  }
  if(!Record("exact22EnvironmentalVisuals",Correct&&Seen.Num()==22&&EnvironmentCount==61&&Visuals.Num()==22)||
     !Record("privateVisualKeepsQuery",Queries&&B(R.Stations->AuditMineEnvironment571(),"passed"))||
     !Record("physicalScaleAndPrivateParameters",Materials))return End(false);
  // All 61 queries, the 39 other environment visuals and accepted site meshes are protected.
  for(auto* C:All)if(!Visuals.Contains(C))ProtectedAssets.Add(C,AssetBinding(C));
'''
    code = code[:start] + replacement + code[end:]
    code = code.replace('  for(int I=0;I<C->GetNumMaterials();++I)S+=',
        '  S+=TEXT("|")+C->GetRelativeTransform().ToString();for(int I=0;I<C->GetNumMaterials();++I)S+=')
    code = code.replace('// The actual trip runs on the candidate. Do not stage this until native acceptance.',
        '// The trip runs on the candidate. Frozen mapping acceptance must precede staging/building.\n// Existing two private meshes have already passed native import; no new assets here.')
    # Whole inherited route/camera block remains intact; only target selection and held swaps change.
    tail = ' const float Dt=FMath::Min(R.GetWorld()->GetDeltaSeconds(),.1f);Sync();'
    original_tail = source.read_text('utf-8').split(tail, 1)[1].replace('rockmain583', 'environment585')
    assert code.split(tail, 1)[1] == original_tail
    path = Path(__file__).with_name('observer.inl')
    path.write_bytes(code.replace('\n', '\r\n').encode())
    report = dict(task='MAIN585', status='prepared-not-compiled',
        source=str(source), sourceSHA256=hashlib.sha256(source.read_bytes()).hexdigest(),
        observer=str(path), observerSHA256=hashlib.sha256(path.read_bytes()).hexdigest(),
        normalRouteAndCameraUnchanged=True, selectedVisuals=22, totalEnvironmentVisuals=61,
        protected='All61 queries, other39 environment visuals and accepted site meshes/materials/transforms.',
        newChecks=['exact22EnvironmentalVisuals', 'physicalScaleAndPrivateParameters'],
        captureBudget=4, installed=False, compiled=False, gpuVerified=False,
        limitation='Source preparation only. C++ compilation and ordinary client assertions are still required.')
    (E / 'observer-preparation.json').write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
    print('Prepared22-instance observer; inherited actual route/camera is byte-equivalent after diagnostic rename.')


if __name__ == '__main__':
    main()
