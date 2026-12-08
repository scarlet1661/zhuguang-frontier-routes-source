"""Prepare, but do not install/compile, the four-image MAIN579 observer."""
import ast
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/RockC579'
source=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRockMaterial578Audit.inl'
dest=Path(__file__).with_name('observer.inl')
text=source.read_text('utf-8-sig')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ref=lambda p:dict(path=str(p),sha256=sha(p))
def change(old,new):
    global text
    assert text.count(old)==1,(old,text.count(old))
    text=text.replace(old,new)

text=text.replace('RockMaterial578','RockC579').replace('rockMaterial578','rockC579').replace('surface577','rockc579').replace('Surface577','RockC579')
change('TEXT("belt_mine/foundation574/rock00")','TEXT("belt_mine/005/finish568")')
change('/Game/World428/Foundation574/Meshes/SM_W14_MotherRock','/Game/World428/Finish568/Meshes/SM_W04_Mine_RockC')
change('/Game/World428/RockC579/Meshes/SM_W14_MotherRock','/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC')
change('static Map Pose,Exposure,EnvironmentChecks=Make({});static TArray<UStaticMeshComponent*> Visuals;',
'''static Map Pose,Exposure,EnvironmentChecks=Make({});static TArray<UStaticMeshComponent*> Visuals;
 static TMap<TWeakObjectPtr<UStaticMeshComponent>,FString> ProtectedAssets;
 auto AssetBinding=[](UStaticMeshComponent* C){FString S=C->GetStaticMesh()?C->GetStaticMesh()->GetPathName():TEXT("null");
  for(int I=0;I<C->GetNumMaterials();++I)S+=TEXT("|")+(C->GetMaterial(I)?C->GetMaterial(I)->GetPathName():FString(TEXT("null")));return S;};
 auto ProtectedUnchanged=[&](){for(const auto& P:ProtectedAssets)if(!P.Key.IsValid()||AssetBinding(P.Key.Get())!=P.Value)return false;return true;};''')
change('ActionsDone=true;return {};',
'''// Every other station mesh/material binding is protected, including the
  // original RockC query, the accepted mother rock and 61 environment visuals.
  UStaticMeshComponent* Query=nullptr;
  for(auto* C:All){if(C->ComponentTags.Contains(TEXT("belt_mine/005")))Query=C;
   if(C!=Visuals[0])ProtectedAssets.Add(C,AssetBinding(C));}
  if(!Record("privateVisualKeepsQuery",Query&&Query->GetStaticMesh()&&
     Query->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/World428/Placed/SM_W04_Mine_RockC."))&&
     Visuals[0]->GetCollisionEnabled()==ECollisionEnabled::NoCollision))return End(false);
  ActionsDone=true;return {};''')
change('if(Group==2){Record("sameRouteArrived",G.Session.Dock()==TEXT("belt_mine"));return End(B(EnvironmentChecks,"sameRouteArrived"));}',
'''if(Group==1){
  if(G.Session.Dock()!=TEXT("belt_mine"))return {};
  Record("sameRouteArrived",true);Record("otherAssetsUnchanged",ProtectedUnchanged());
  return End(B(EnvironmentChecks,"otherAssetsUnchanged"));
 }''')
start=text.index('  if(Group==0)ViewSite();else{')
end=text.index('  Sync();PC->PlayerCameraManager->UpdateCamera(0);',start)
text=text[:start]+'  ViewSite();\n'+text[end:]
start=text.index('  FHitResult Hit;FCollisionQueryParams Q(')
end=text.index('  Pairing=true;',start)
text=text[:start]+'''  if(!Record("otherAssetsUnchanged",ProtectedUnchanged()))return End(false);
'''+text[end:]
change('const bool Ready=Group==0?(Snap.Phase==TEXT("orbital_arrive")&&Range<=70000.):G.Session.Dock()==TEXT("belt_mine");',
       'const bool Ready=Snap.Phase==TEXT("orbital_arrive")&&Range<=70000.;')
change('const TCHAR* Names[]={TEXT("near-exterior"),TEXT("berth-wide")};Name=FString(Names[Group])+(Variant?TEXT("-after"):TEXT("-before"));',
       'Name=FString(TEXT("near-exterior"))+(Variant?TEXT("-after"):TEXT("-before"));')
change('if(!Equal(V(Pose).Data,V(G.Session.Data()).Data))return Fail(TEXT("rockc579 paired state unchanged"));',
'''if(!Equal(V(Pose).Data,V(G.Session.Data()).Data))return Fail(TEXT("rockc579 paired state unchanged"));
 if(!ProtectedUnchanged())return Fail(TEXT("rockc579 other scene assets unchanged during pair"));''')
assert 'berth-wide' not in text and 'foundationQueryHit' not in text and 'Group==2' not in text
assert text.count('FScreenshotRequest::RequestScreenshot')==1
assert text.count('SetStaticMesh(')==1
dest.write_bytes(text.replace('\r\n','\n').encode('utf-8'))
receipt=dict(task='MAIN579',status='prepared-not-staged',source=ref(source),observer=ref(dest),
    geometryAndMaterialTarget='belt_mine/005/finish568',captureBudget=4,
    protected='All other station component mesh and material bindings, including query and environment visuals',
    naturalRoute='outer_hub to belt_mine; simulation held only during approach before/after pair',
    compiled=False,clientRun=False,gpuVerified=False,installed=False,
    gate='Do not stage observer or touch production runtime before frozen candidate/native acceptance.',
    personalSaveAccessed=False)
(E/'observer-preparation.json').write_bytes((json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print('Prepared one approach pair per resolution; runtime and desktop not modified.')
