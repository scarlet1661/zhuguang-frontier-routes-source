from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p12-cabin-fixtures'
s=(T/'harness.cpp').read_text('utf8');s=s[:s.index(' const FVector Positions[]')]
s=s.replace('#include "WayfarerLighting.h"','#include "WayfarerLighting.h"\n#include "Components/StaticMeshComponent.h"\n#include "Materials/MaterialInstanceDynamic.h"')
s+='''
 TArray<UStaticMeshComponent*> All,Fixtures;Root->GetOwner()->GetComponents(All);
 for(auto C:All)if(C->ComponentHasTag(TEXT("C03Fixture")))Fixtures.Add(C);
 if(!Check(TEXT("nine isolated fixture components"),Fixtures.Num()==9))return Finish();
 auto TestFixture=[&](const TCHAR* Id,FVector Position,FQuat Rotation){
  UStaticMeshComponent* C=nullptr;for(auto Mesh:Fixtures)if(Mesh->ComponentHasTag(FName(Id)))C=Mesh;
  auto Light=FindObject<UPointLightComponent>(Root->GetOwner(),Id);
  if(!Check(FString(Id)+TEXT(" mesh and light paired"),C&&Light))return;
  auto Mat=Cast<UMaterialInstanceDynamic>(C->GetMaterial(1));
  Check(FString(Id)+TEXT(" author transform materials no collision shadow tick"),
   C->GetRelativeTransform().Equals(FTransform(Rotation,Position,FVector::OneVector),.001)&&C->GetAttachParent()==Root
   &&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&!C->CastShadow&&!C->IsComponentTickEnabled()
   &&C->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/Wayfarer/Inspection482/Fixtures/"))
   &&Mat&&Mat->K2_GetVectorParameterValue(TEXT("Tint")).Equals(Light->GetLightColor(),.001));
 };
'''
for r in json.loads((P/'data/instances.json').read_bytes())['instances']:
 s+=' TestFixture(TEXT("'+r['id']+'"),FVector('+','.join(map(str,r['locationUECm']))+'),FQuat('+','.join(map(str,r['quaternionXYZW']))+'));\n'
s+='''
 bool Calibrated=true;for(auto C:Components){if(C->GetName().StartsWith(TEXT("aisle_"))||C->GetName().StartsWith(TEXT("cooling_")))Calibrated&=FMath::Abs(C->Intensity-.6439*11*4)<.0001;}
 Check(TEXT("seven calibrated service lamps actual candela"),Calibrated);
 const auto Disk=Text481(R->Save->Path()),Data=Json(G.Session.Data());
 auto Paired=[&](){bool OK=true;for(auto C:Fixtures){auto Mat=Cast<UMaterialInstanceDynamic>(C->GetMaterial(1));
  for(auto Light:Components)if(C->ComponentHasTag(Light->GetFName()))OK&=Mat&&Mat->K2_GetVectorParameterValue(TEXT("Tint")).Equals(Light->GetLightColor(),.001);
 }return OK;};
 G.ManualEmergency=true;R->Cabin->Apply(G,0);Check(TEXT("private lenses follow emergency colour"),Paired());
 G.ManualEmergency=false;R->Cabin->Apply(G,0);Check(TEXT("private lenses restore normal colour"),Paired());
 const auto Original=Root->GetComponentTransform();Root->SetWorldTransform(FTransform(FRotator(0,37,0),Original.GetTranslation()+FVector(43,29,137),FVector::OneVector));
 bool Follow=true;for(auto C:Fixtures)Follow&=C->GetComponentTransform().Equals(C->GetRelativeTransform()*Root->GetComponentTransform(),.001);
 Check(TEXT("fixtures follow ship root"),Follow);Root->SetWorldTransform(Original);
 Check(TEXT("fixture presentation never writes save"),Data==Json(G.Session.Data())&&Disk==Text481(R->Save->Path()));
 TArray<TWeakObjectPtr<UStaticMeshComponent>> Old;for(auto C:Fixtures)Old.Add(C);
 auto Q=G.Session.VesselQuote(TEXT("legacy-kestrel-0001"));if(!Check(TEXT("switch releases fixtures"),B(Q,"ok")&&R->SwitchVesselPresentation(Q)))return Finish();
 bool Released=true;for(auto C:Old)Released&=!C.IsValid()||!C->IsRegistered();Check(TEXT("old fixtures unregistered"),Released);
 return Finish();
}
'''
(T/'fixtures482.cpp').write_bytes(s.encode())
s=(T/'verify.py').read_text('utf8').replace("E=L/'Automation/Evidence/Cabin481'","E=L/'Automation/Evidence/Cabin482/runtime'")
s=s.replace("H/'overlay.json'","H/'fixtures-overlay.json'").replace("H/'candidate'","H/'fixtures-candidate'")
s=s.replace("H/'candidate/bindings.json'","H/'fixtures-candidate/bindings.json'").replace("H/'harness.cpp'","H/'fixtures482.cpp'")
s=s.replace('    assets=list(dict.fromkeys(assets))',"    assets += [L/'Automation/Work/Release382Assets'/n for n in read(L/'Automation/Evidence/Cabin482/native-r1/assets.json')['assets']]\n    assets=list(dict.fromkeys(assets))")
s=s.replace('q=host/p.relative_to(L)\n        if not q.exists()',"q=host/(p.relative_to(L/'Automation/Work/Release382Assets') if p.is_relative_to(L/'Automation/Work/Release382Assets') else p.relative_to(L))\n        if not q.exists()")
a=s.index("    if '--emergency-only' in sys.argv:");b=s.index("    with reserve('build'",a);s=s[:a]+s[b:]
(T/'verify_fixtures482.py').write_bytes(s.encode())
print('Native check only new fixtures, actual calibrated intensity and tint/changeover.')
