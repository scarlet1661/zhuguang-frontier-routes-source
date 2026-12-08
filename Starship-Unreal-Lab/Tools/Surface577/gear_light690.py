"""Read the frozen MAIN687 lamp placement and test it in the isolated Haven client."""
import hashlib
import json
import sys
from gear686 import L, Path, read, ref, write, flight_audit, probe, normal, seed, observer

out = L/'Automation/Evidence/GearLight690'
family = L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-08-haven-hangar-v1'
handoff = family/'handoff-main687-gear-side-light.json'
package = family/'analysis-gear-side-light-p0'
lamp = package/'data/service-lamp.json'


def admit():
    delivery = read(handoff)['deliver']
    sums = package/'SHA256SUMS.txt'
    assert ref(sums)['sha256'] == delivery['sha256sums'] == '8f83b79bdacee288fd01b0387f17e7964b209437d89a991dc4721c55026b005f'
    files = {sums}
    for row in sums.read_text('utf-8-sig').splitlines():
        digest,name = row.split(maxsplit=1)
        path=(package/name).resolve()
        assert path.is_relative_to(package) and path not in files and hashlib.sha256(path.read_bytes()).hexdigest()==digest
        files.add(path)
    assert files=={f for f in package.rglob('*') if f.is_file()} and len(files)==delivery['files']
    assert not any(read(handoff)['flags'].values())
    return dict(files=len(files), manifest=ref(sums), handoff=ref(handoff), source=ref(lamp))


def identity():
    return dict(manifest=admit()['manifest'],client=ref(normal),seed=ref(seed),baseObserver=ref(observer),driver=ref(Path(__file__)))


def edit(name,raw):
    if name=='WayfarerPackageAudit.cpp':
        anchor=b'#include "WayfarerPackageAudit.h"'
        assert raw.count(anchor)==1
        return raw.replace(anchor,anchor+b'\n#include "Components/SpotLightComponent.h"')
    config=read(lamp)
    head=','.join(map(str,config['section']['origin']))
    aim=','.join(map(str,config['aimDir']))
    code=observer.read_text('utf8')
    def replace(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    replace('static UMaterialInterface* Paint=nullptr;', 'static USpotLightComponent* Lamp=nullptr;')
    replace('if(!Paint){','if(!Lamp){')
    replace('Haven gear686 finish','Haven gear690 low work light')
    start=code.index('   Paint=LoadObject')
    end=code.index('   R.Game->ClosePanel()',start)
    code=code[:start]+'''   if(Parts.Num()!=Tags.Num())return Fail(TEXT("gear ownership"));
   Lamp=NewObject<USpotLightComponent>(&R);
   Lamp->SetMobility(EComponentMobility::Movable);
   Lamp->SetUseInverseSquaredFalloff(true);Lamp->SetIntensityUnits(ELightUnits::Candelas);
   Lamp->SetCastShadows(true);Lamp->SetAttenuationRadius(1200);
   Lamp->SetInnerConeAngle(14);Lamp->SetOuterConeAngle(24);Lamp->SetSourceRadius(6);
   Lamp->SetIntensity(0);Lamp->RegisterComponent();
   Lamp->SetWorldLocationAndRotation(FVector('''+head+'''),FVector('''+aim+''').Rotation());
'''+code[end:]
    replace('if(!Warm)for(int I=0;I<Parts.Num();++I)Parts[I]->SetMaterial(0,Step==1?Paint:Original[I]);','if(!Warm){const float Cd[]={0,600,2100,0};Lamp->SetIntensity(Cd[Step]); Lamp->SetVisibility(Step==1||Step==2);}')
    replace('TEXT("gear-coating.png")','TEXT("gear-600cd.png"),TEXT("gear-2100cd.png")')
    replace('{"bindings",Bindings}', '{"bindings",Bindings},{"cd",Lamp->Intensity},{"head",Lamp->GetComponentLocation().ToString()},{"aim",Lamp->GetForwardVector().ToString()}')
    replace('if(++Step==3)return Make({{"passed",true},{"samples",Samples}});','if(++Step==4){Lamp->DestroyComponent();return Make({{"passed",true},{"samples",Samples}});}')
    return code.encode('utf8')


def validate(result):
    assert result['passed'] and not any(result[k] for k in ('osInput','nativeWindow','personalSaveAccessed'))
    samples=result['presentationMetrics']['samples']
    assert [s['cd'] for s in samples]==[0,600,2100,0]
    for sample in samples:
        assert len(sample['bindings'])==8 and all(sample[k]==samples[0][k] for k in ('bindings','eye','rot','fov','exposure','head','aim'))


if __name__=='__main__':
    action=sys.argv[1]
    if action=='build':
        out.mkdir(exist_ok=True)
        write(out/'admission.json',admit())
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,marker='Haven gear690 low work light')
    elif action in ('720','1080'):
        probe.capture(out,normal,identity,validate,'MAIN690 Haven service light',seed=seed,height=int(action))
