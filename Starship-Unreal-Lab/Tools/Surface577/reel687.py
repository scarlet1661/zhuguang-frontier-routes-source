"""Isolated Haven-only reel. Keep the ordinary Canopy657 camera and game entry."""
import os
import sys
import numpy as np
from yard643 import L,Path,ref,read,write,sha,game,copy_material_inputs,flight_audit,probe
from Workflow.resource_budget import reserve
from diagnose import module

out=L/'Automation/Evidence/ShoreReel687'
art=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-08-haven-hangar-v1'
p=art/'candidate-shore-power-reel-p0'
mesh='/Game/Wayfarer/Hangar685/Meshes/SM_W08_ShorePowerReel'
base=out.parent/'Foreground665/normal'
seed=out.parent/'Crew368/shipping/720/crew368-state-107.json'


def admit():
    h=read(art/'handoff-main685-shore-power-reel.json')
    sums=p/'SHA256SUMS.txt'
    assert sha(sums)==h['deliver']['sha256sums']=='5e4a72227f0f285509f43cc6013461430cf9e18138263f902eeb13cfe5a289ca'
    rows=[line.split(None,1) for line in sums.read_text(encoding='utf-8-sig').splitlines()]
    files={f.relative_to(p).as_posix() for f in p.rglob('*') if f.is_file() and f!=sums}
    assert len(rows)==len(files)==16 and {name for _,name in rows}==files
    assert all(sha(p/name)==digest for digest,name in rows) and not any(h['flags'].values())
    binding=read(p/'data/binding.json');src=p/binding['newVisual']['fbx']
    assert sha(src)==binding['newVisual']['sha256']
    reader=module('reel687_fbx',p/'source/k1_fbx.py')
    model,=reader.batch_models(src).values()
    names=[slot['name'] for slot in binding['slots']]
    assert model['slots']==names and all(model['sizes']>=3)
    counts=[int((model['sizes'][model['mat']==i]-2).sum()) for i in range(3)]
    assert sum(counts)==3364
    pts=model['V']*[100,-100,100];bounds=np.array([pts.min(0),pts.max(0)])
    world=bounds+binding['newVisual']['locationWorldCm']
    assert np.allclose(world,np.array(list(binding['envelopeWorldCm'].values())).T,atol=.06)
    write(out/'admission.json',dict(asset=mesh,manifest=ref(sums),verifiedIncludingManifest=17,
        source=str(src),fbxSHA=sha(src),boundsCm=bounds.tolist(),counts=counts,worldCm=world.tolist(),
        materials=[dict(name=n,slot=i,path='/Game/Wayfarer/Runtime/World/Materials/MI_'+n) for i,n in enumerate(names)]))


def prepare():
    record=read(out/'admission.json')
    copy_material_inputs(out);game.guard.idle(game.host)
    script=Path(__file__).with_name('yard643_import.py')
    if not (out/'asset.json').exists():
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(script),*game.guard.FLAGS],game.host,'import',out,
                dict(os.environ,WF_YARD643=str(out),WAYFARER_COMMANDLET='1'))
    native=read(out/'asset.json')
    assert native['slotOrder']==[m['name'] for m in record['materials']] and native['counts']==record['counts'] and not native['collision']
    current=read(base/'packaged-world/review.json')['actual']
    table=Path(current['path']);assert sha(table)==current['sha256']
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(mesh[6:]),'Reel687Cook',assembly=read(table))


def edit(name,raw):
    anchor=b'    Hangars=Data->GetArrayField'
    assert name=='WayfarerWorld.cpp' and raw.count(anchor)==1
    extra='''    // Isolated presentation candidate. Same attachment frame as the original Haven wall.
    auto* Haven=Nodes.FindChecked(TEXT("wpart_00280")).Get();
    auto* ReelAsset=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Wayfarer/Hangar685/Meshes/SM_W08_ShorePowerReel.SM_W08_ShorePowerReel"));
    if(!ReelAsset||!Haven->GetComponentTransform().Equals(FTransform::Identity,.01))return false;
    auto* Reel=NewObject<UStaticMeshComponent>(this,TEXT("HavenShoreReel687"));
    AddInstanceComponent(Reel);Reel->SetMobility(EComponentMobility::Movable);Reel->SetupAttachment(Haven);
    Reel->SetStaticMesh(ReelAsset);Reel->SetRelativeLocation(FVector(1250,-2400,-40));
    Reel->SetCollisionEnabled(ECollisionEnabled::NoCollision);Reel->SetGenerateOverlapEvents(false);
    Reel->SetCanEverAffectNavigation(false);Reel->RegisterComponent();
'''
    return raw.replace(anchor,extra.encode()+anchor)


def build():
    flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
    flight_audit.build(prepare=lambda:read(out/'admission.json'),audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
        edit_names={'WayfarerWorld.cpp'},edit_source=edit,marker='HavenShoreReel687')


if __name__=='__main__':
    out.mkdir(exist_ok=True)
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    step=sys.argv[1]
    if step=='admit':admit()
    elif step=='import':prepare()
    elif step=='build':build()
    elif step=='capture':
        b=read(out/'build/build.json');exe=out/'build'/game.exe.name
        assert b['hostRestored'] and sha(exe)==b['sha']
        game.capture('Canopy657',binary=exe,folder=out/'720',height=720,seed=seed,bundle_dir=out/'bundle',base_version=665)
