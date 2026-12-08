"""Add only nine reviewed fixtures to the already tested lighting overlay."""
import sys,shutil,json
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Cabin482';F=T/'fixtures-candidate'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p12-cabin-fixtures'
assert read(E/'native-r1/assets.json')['passed']
assert not F.exists();shutil.copytree(T/'candidate',F)
b=read(F/'bindings.json');inst=read(P/'data/instances.json')
for row in inst['instances']:
 light=next(x for x in b['scene']['lights'] if x['id']==row['id'])
 M=[[row['rotationMatrixColumnsXYZ'][j][i] for j in range(3)]+[row['locationUECm'][i]] for i in range(3)]+[[0,0,0,1]]
 light['fixture']=dict(mesh='/Game/Wayfarer/Inspection482/Fixtures/'+row['mesh'],matrix=M,
   housing='/Game/Wayfarer/Materials/Instances/MI_mat_'+('0000' if row['id'] in ('cockpit_ambient','helm_stair') else '0004'),
   lens='/Game/Wayfarer/Inspection482/Fixtures/M_C03_FixtureLens')
write(F/'bindings.json',b)
p=F/'Private/WayfarerVesselInterior.cpp';s=p.read_text('utf8')
s=s.replace('#include "WayfarerLighting.h"','#include "WayfarerLighting.h"\n#include "Materials/MaterialInstanceDynamic.h"')
anchor='        Light->ComponentTags.Add(TEXT("C03CabinLight"));Light->RegisterComponent();';assert s.count(anchor)==1
s=s.replace(anchor,anchor+'\n'+(T/'fixtures482.inc').read_text('utf8'));p.write_bytes(s.encode())
p=F/'Private/WayfarerCabinPresentation.cpp';s=p.read_text('utf8')
anchor='C->SetLightColor(Emergency?Hex(TEXT("ff995e")):NormalColors[J],true);LightWrites++;'
# First occurrence is the C03 vessel branch. Legacy K01 rule remains untouched.
assert s.count(anchor)>=1
s=s.replace(anchor,'''C->SetLightColor(Emergency?Hex(TEXT("ff995e")):NormalColors[J],true);
            if(auto Vessel=GetAttachParentActor()){
                TArray<UStaticMeshComponent*> Fixtures;Vessel->GetComponents(Fixtures);
                for(auto Mesh:Fixtures)if(Mesh->ComponentHasTag(TEXT("C03Fixture"))&&Mesh->ComponentHasTag(C->GetFName()))
                    if(auto Mat=Cast<UMaterialInstanceDynamic>(Mesh->GetMaterial(1)))Mat->SetVectorParameterValue(TEXT("Tint"),C->GetLightColor());
            }LightWrites++;''',1);p.write_bytes(s.encode())
o=read(T/'overlay.json')
for r in o['files']:r['candidateSHA256']=sha(F/r['path'])
o['bindingCandidate']=sha(F/'bindings.json');write(T/'fixtures-overlay.json',o)
write(E/'integration-scope.json',dict(fixtures=9,airlock='unchanged P11 source; thin fixture awaits author',
    lights='Reuse calibrated P11 x4 only for seven service lamps; no other photometry delta',
    emissive='Per-component private dynamic material, emergency tint follows paired light, no shared material writes',
    collision=False,shadows=False,indirectLightContribution=False,installed=False))
print('Nine fixtures prepared in isolated overlay; frozen packages and production unchanged.')
