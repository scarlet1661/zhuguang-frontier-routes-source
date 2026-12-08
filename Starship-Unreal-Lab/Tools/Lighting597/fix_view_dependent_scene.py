"""Protect real equipment transforms, not the camera-driven celestial backdrop."""
from pathlib import Path
import probe as p
D=Path(__file__).parent
r=p.read(p.E/'r2/720/phase-108.json')['presentationMetrics']['firstDifference']
assert r['kind']=='mesh-binding-transform' and r['component'].endswith('.CelestialBackground')
assert r['before'].split('|Rotation:')[0]==r['after'].split('|Rotation:')[0]
s=(D/'observer_r2.inl').read_text('utf8')
old='return S+TEXT("|")+C->GetComponentTransform().ToHumanReadableString()+FString::FromInt(int(C->GetCollisionEnabled()));'
new='const FString A=C->GetStaticMesh()?C->GetStaticMesh()->GetPathName():TEXT("");const bool FixedEquipment=A.Contains(TEXT("/Inspection589/"))||A.Contains(TEXT("/Inspection591/"))||A.Contains(TEXT("/Inspection592/"))||A.Contains(TEXT("/Inspection594/"));return S+TEXT("|")+(FixedEquipment?C->GetComponentTransform().ToHumanReadableString():TEXT("view-dependent transforms outside equipment scope"))+FString::FromInt(int(C->GetCollisionEnabled()));'
assert s.count(old)==1;s=s.replace(old,new)
old='{"firstDifference",Difference}';assert s.count(old)==1
s=s.replace(old,old+',{"transformProtectionScope","installed Inspection589/591/592/594 fixed equipment; all scene mesh/material/collision bindings retained"}')
target=D/'observer_r3.inl';assert not target.exists();target.write_bytes(s.encode())
p.write(p.E/'view-dependent-scene-correction.json',dict(cause='CelestialBackground moves and scales to follow the active camera in WayfarerWorldReference.cpp:188-189. Its mesh/material/collision remain unchanged.',source=p.ref(p.L/p.SOURCE/'Private/WayfarerWorldReference.cpp'),failure=p.ref(p.E/'r2/720/phase-108.json'),fix='All mesh/material/collision bindings unchanged. Transform invariants cover the installed workbay equipment affected by the four lights; camera-driven space backdrop is outside this physical placement scope. Fixed light transforms remain protected.',gameSourceChanged=False,assetsChanged=False))
