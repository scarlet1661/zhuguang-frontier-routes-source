"""Specialize the existing isolated P8 comparison; unchanged client safety guards."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
s=(L/'Tools/Materials480/capture_interior.py').read_text('utf-8')
s=s.replace("OUT = LAB / 'Automation/Evidence/Materials480/interior'","OUT = LAB / 'Automation/Evidence/Cabin481/visual-r1'")
s=s.replace("PROBE = LAB / 'Tools/Materials480/interior.inl'","PROBE = LAB / 'Tools/Cabin481/interior.inl'")
s=s.replace('Plume479/normal-r1/static.json','Materials480/normal-r1/static.json')
s=s.replace('680194f1b293a3dd2614c859f545729021186091eb0a69b6850cab9e152c2c90','5524e3160062847c2b6c6594b538d7c189514249e4e7f38b4b42f56f7ece7725')
s=s.replace('Playable-479-r1','Playable-480-r1').replace("==479","==480").replace('version=479','version=480').replace("task='MAIN480'","task='MAIN481'")
s=once(s,"    import bundle\n    native=bundle.identity", "    overlay=read(LAB/'Tools/Cabin481/overlay.json')\n    for row in overlay['files']:\n        assert sha(LAB/SOURCE/row['path'])==row['productionSHA256']\n        assert sha(LAB/'Tools/Cabin481/candidate'/row['path'])==row['candidateSHA256']\n    native_result=read(OUT.parent/'native-current.json');assert native_result['passed']\n    import bundle\n    native=bundle.identity")
s=once(s,'driverSha256=sha(Path(__file__)),seedSha256=sha(native_identity()))',"driverSha256=sha(Path(__file__)),seedSha256=sha(native_identity()),overlaySHA256=sha(LAB/'Tools/Cabin481/overlay.json'),\n                bindingSHA256=sha(LAB/'Tools/Cabin481/candidate/bindings.json'),nativeSHA256=sha(Path(native_result['folder'])/'native.json'))")
s=once(s,"    assert name=='WayfarerPackageAudit.cpp'", "    if name in ('WayfarerVesselInterior.cpp','WayfarerCabinPresentation.cpp'):\n        return (LAB/'Tools/Cabin481/candidate/Private'/name).read_bytes()\n    assert name=='WayfarerPackageAudit.cpp'")
s=once(s,"    first,rest=raw.split(b'\\n',1)",'''    anchor=b'    auto Store=FWayfarerSaveStore::Fixture(Directory);if(!Store){Error=TEXT("Fixture rejected.");return false;}'
    assert raw.count(anchor)==1
    raw=raw.replace(anchor,anchor+b'\\n    if(Phase==108&&!FFileHelper::LoadFileToString(R.VesselBindingData,*(Directory/TEXT("c03-lights481.json")))){Error=TEXT("Missing isolated C03 lighting binding");return false;}')
    first,rest=raw.split(b'\\n',1)''')
s=s.replace('#include "StaticMeshResources.h"\\n','#include "StaticMeshResources.h"\\n#include "Components/PointLightComponent.h"\\n')
s=once(s,"edit_names={'WayfarerTerminal372Audit.inl','WayfarerPackageAudit.cpp'}", "edit_names={'WayfarerTerminal372Audit.inl','WayfarerPackageAudit.cpp','WayfarerVesselInterior.cpp','WayfarerCabinPresentation.cpp'}")
s=once(s,"        for key in ('exposure','camera','rotation','fov','state'):assert before[key]==after[key]", "        for key in ('exposure','camera','rotation','fov','state','lights'):assert before[key]==after[key]\n        assert len(after['lights'])==10")
s=once(s,"        shutil.copy2(seed, fixture/'crew-seed.json')", "        shutil.copy2(seed, fixture/'crew-seed.json')\n        shutil.copy2(LAB/'Tools/Cabin481/candidate/bindings.json',fixture/'c03-lights481.json')")
(H/'capture.py').write_text(s,encoding='utf-8',newline='\n')
s=(L/'Tools/Materials480/interior.inl').read_text('utf-8')
s=once(s,'   Images.Add(V(Make({', '''   List Lamps;TArray<UPointLightComponent*> Lights;R.VesselPlayerRoot->GetOwner()->GetComponents(Lights);
   for(auto C:Lights)if(C->ComponentHasTag(TEXT("C03CabinLight")))Lamps.Add(V(Make({{"id",C->GetName()},{"position",C->GetRelativeLocation().ToString()},
    {"direction",C->GetRelativeRotation().Vector().ToString()},{"candela",C->Intensity},{"rangeCm",C->AttenuationRadius},{"shadow",bool(C->CastShadows)}})).Data);
   if(!Need(Lamps.Num()==10,TEXT("P11 ten real scene lights in rendered comparison")))return Finish(false);
   Images.Add(V(Make({''')
s=once(s,'{"bindings",Bindings},{"state",Clone(G.Session.Data())}', '{"bindings",Bindings},{"lights",Lamps},{"state",Clone(G.Session.Data())}')
(H/'interior.inl').write_text(s,encoding='utf-8',newline='\n')
