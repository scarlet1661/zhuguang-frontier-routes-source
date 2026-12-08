"""Test the existing rock finishes at the now fully visible outer-belt approach."""
import sys
from contextlib import contextmanager
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
e=lab/'Automation/Evidence'
out=e/'BeltFinish683'
src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerBeltEnvironment.cpp')


def candidate(raw):
    line='\r\n' if b'\r\n' in raw else '\n'
    code=raw.decode('utf8').replace('\r\n','\n')
    def sub(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    sub('#include "Engine/StaticMesh.h"','#include "Engine/StaticMesh.h"\n#include "Materials/MaterialInstanceDynamic.h"')
    sub('UStaticMesh* Contact;FTransform Transform;', 'UStaticMesh* Contact;UMaterialInstanceDynamic* Finish=nullptr;FTransform Transform;')
    sub('        P.Visual=LoadObject<UStaticMesh>(nullptr,*(Display.IsEmpty()?Asset:Display));','''        const FString Kind=Asset.Mid(Prefix.Len());
        FString VisualPath=Display.IsEmpty()?Asset:Display;
        double UVMetres=0.;
        if(Display.IsEmpty()&&Kind==TEXT("RockMain")){
            VisualPath=TEXT("/Game/World428/RockMain583/Meshes/SM_W04_Mine_RockMain");UVMetres=420.;
        }else if(Display.IsEmpty()&&Kind==TEXT("RockC")){
            VisualPath=TEXT("/Game/World428/RockC579/Meshes/SM_W04_Mine_RockC");UVMetres=290.;
        }
        P.Visual=LoadObject<UStaticMesh>(nullptr,*VisualPath);
        if(UVMetres>0.){
            if(!P.Visual||!P.Visual->GetMaterial(0))return false;
            P.Finish=UMaterialInstanceDynamic::Create(P.Visual->GetMaterial(0),this);
            P.Finish->SetScalarParameterValue(TEXT("DetailTiling"),UVMetres*Scale/3.);
            P.Finish->SetScalarParameterValue(TEXT("SecondTiling"),UVMetres*Scale/7.5);
        }''')
    sub('        C->SetForcedLodModel(1);','        if(!Query&&P.Finish)C->SetMaterial(0,P.Finish);\n        C->SetForcedLodModel(1);')
    return code.replace('\n',line).encode('utf8')


def build():
    from beacon_distance671 import build as compile_shipping
    sys.path.insert(0,str(lab/'Tools'))
    from Build516 import benchmark as b
    out.mkdir(parents=True,exist_ok=True)
    raw=(lab/src).read_bytes()
    revised=candidate(raw)
    (out/'WayfarerBeltEnvironment.proposed.cpp').write_bytes(revised)
    orig=b.release.staged_inputs
    @contextmanager
    def inputs(version):
        with orig(version) as sources:
            file=b.H/src
            assert file.read_bytes()==raw
            file.write_bytes(revised)
            try:
                key=src.relative_to(b.release.SOURCE).as_posix()
                assert key in sources
                yield {**sources,key:b.release.sha(file)}
            finally:
                file.write_bytes(raw)
    b.release.staged_inputs=inputs
    try:
        compile_shipping(out,665)
    finally:
        b.release.staged_inputs=orig
    assert (lab/src).read_bytes()==raw


def capture(height):
    from candidate_review import game,observe_stop_request
    from desktop_capture import metrics
    from mouth624_review import same_view
    observe_stop_request()
    rec=game.read(out/'build.json')
    binary=out/rec['binary']
    assert game.digest(binary)==rec['sha256']
    folder=out/'shipping'/str(height)
    game.capture('Cavern615',binary=binary,folder=folder,height=height,base_version=665,base_content_only=True)
    route=game.read(folder/'phase-108.json')['presentationMetrics']
    metrics(route)
    ref=e/f'Foreground665/terminal/shipping/{height}'
    for before,after in zip(game.read(ref/'phase-108.json')['presentationMetrics']['samples'],route['samples'],strict=True):
        same_view(before,after)
    game.write(folder/'same-view.json',dict(samePoseAndExposure=True,releaseContent=665, binary=rec['sha256'],
        images={s['file']:[game.digest(ref/s['file']),game.digest(folder/s['file'])] for s in route['samples']}))


if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:capture(int(sys.argv[1]))
