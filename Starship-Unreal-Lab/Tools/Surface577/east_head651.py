"""Read the frozen east head, then inspect it in a private copy of MAIN650."""
import os
import sys
import numpy as np
from hangar646 import family,game,probe,flight_audit,copy_material_inputs,seed,L,Path,read,write,ref,sha
import hangar646

pkg=family/'candidate-east-dock-head-p0'
out=L/'Automation/Evidence/EastHead651'
normal=out.parent/'Tank650/normal/static.json'
observer=out/'observer.inl'
asset='/Game/Inspection651/SM_W10_EastDockHead_Grey'
importer=hangar646.importer


def admission():
    h=read(family/'handoff-main650-east-dock-head.json')['deliver']
    manifest=pkg/'SHA256SUMS.txt'
    assert sha(manifest)==h['sha256sums']=='f18061bd728dd994caebd2f08792dcfbcbc022d76a5a9f509c075b3648c36e22'
    entries={name:digest for digest,name in (line.split(maxsplit=1) for line in manifest.read_text('utf-8-sig').splitlines())}
    assert len(entries)+1==h['files']==30
    assert set(entries)=={p.relative_to(pkg).as_posix() for p in pkg.rglob('*') if p.is_file() and p!=manifest}
    assert all(sha(pkg/name)==digest for name,digest in entries.items())
    source=pkg/h['fbx']['path']
    assert sha(source)==h['fbx']['sha256']
    sys.path.insert(0,str(family.parent/'ART-WORLD-14-belt-environment-v1/source-material-rebuild-p0'))
    import k6_fbxio as fbx
    objects=next(n for n in fbx.read(str(source))['top'] if n.name=='Objects')
    geom,=[n for n in objects.kids if n.name=='Geometry']
    def values(n):return fbx.value(n.props[0])
    verts=values(geom.one('Vertices')).reshape(-1,3)*[1,-1,1]
    indices=values(geom.one('PolygonVertexIndex'))
    counts=np.bincount(values(geom.one('LayerElementMaterial').one('Materials'))).tolist()
    assert sum(counts)==324 and np.all(np.diff(np.flatnonzero(indices<0),prepend=-1)==3)
    row=read(pkg/'data/assembly-transform.json')
    assert np.allclose(row['locationUeCm'],[11300,13300,-205]) and row['scale']==1
    assert [row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')]==np.eye(3).tolist()
    mats=[dict(name=n,slot=i,path='/Game/World428/Materials/'+n) for i,n in enumerate(row['slots'])]
    assert [m['name'] for m in mats]==['MI_W04_GreyStructure','MI_W04_GreyDark','MI_W04_GreyGlass']
    write(out/'admission.json',dict(asset=asset,source=str(source),identity=ref(manifest),counts=counts,materials=mats,
          boundsCm=[verts.min(0).tolist(),verts.max(0).tolist()],binding=row,fbxSHA=sha(source),verifiedFiles=30))


def make_observer():
    orbit,=[r for r in read(out.parent/'Hub645/720/phase-108.json')['presentationMetrics']['samples'] if r['file']=='berth-orbit-toward-hall.png']
    deck=read(pkg/'data/render-report.json')['views']['deck']
    def vec(v):return 'FVector('+','.join(str(float(x)) for x in v)+')'
    text=hangar646.observer.read_text('utf8')
    def replace(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    replace('hangar646 fixed hub views','east head 651 fixed sightlines')
    replace(hangar646.asset+'.SM_W10_NeighbourHangar_Grey',asset+'.SM_W10_EastDockHead_Grey')
    replace('static UStaticMeshComponent* Hangar=nullptr;', 'static UStaticMeshComponent* Hangar=nullptr; static USceneComponent* HeadRoot=nullptr;')
    replace('if(Started){','if(HeadRoot){HeadRoot->DestroyComponent();HeadRoot=nullptr;} if(Started){')
    replace('Hangar->SetupAttachment(Terminal->GetAttachParent());','''HeadRoot=NewObject<USceneComponent>(Terminal->GetOwner());Terminal->GetOwner()->AddInstanceComponent(HeadRoot);
  HeadRoot->SetMobility(EComponentMobility::Movable);HeadRoot->SetupAttachment(Terminal->GetAttachParent());HeadRoot->SetRelativeLocation(FVector(11300,13300,-205));HeadRoot->RegisterComponent();
  Hangar->SetupAttachment(HeadRoot);''')
    # The author W04 mesh uses (site Y, -site X, Z) after standard UE FBX import.
    replace('FVector(-14900,6000,-205)','FVector::ZeroVector')
    replace('PreviousCamera=Pilot.Camera->GetComponentTransform();','''if(!Check(TEXT("site transform and display only"),HeadRoot->GetRelativeTransform().Equals(FTransform(FVector(11300,13300,-205)))&&Hangar->GetCollisionEnabled()==ECollisionEnabled::NoCollision))return End(false);
  PreviousCamera=Pilot.Camera->GetComponentTransform();''')
    replace('Arrival?FVector(-26000,-2600,2400):FVector(-3200,1800,450)','Arrival?'+vec(orbit['eyeInSiteCm'])+':'+vec(np.array(deck['eye'])*100))
    replace('((Arrival?FVector(3000,5200,1700):FVector(-12500,6200,400))-LocalEye)','(Arrival?'+vec(orbit['frontInSite'])+':('+vec(np.array(deck['target'])*100)+'-LocalEye))')
    replace('SetFieldOfView(62)','SetFieldOfView(Arrival?52:76)')
    replace('TEXT("arrival-before.png"),TEXT("arrival-after.png"),TEXT("berth-before.png"),TEXT("berth-after.png")','TEXT("berth-before.png"),TEXT("berth-after.png"),TEXT("deck-before.png"),TEXT("deck-after.png")')
    replace('if(++Step==4)return End(true);','if(++Step==4 || (Step==2&&PC->GetLocalPlayer()->ViewportClient->Viewport->GetSizeXY().Y==720))return End(true);')
    observer.write_text(text,'utf8')


def identity():
    return dict(normal=ref(normal),observer=ref(observer),admission=ref(out/'admission.json'),seed=ref(seed))


def validate(result):
    assert result['passed'] and not any(result[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    m=result['presentationMetrics']
    assert m['passed'] and m['restored']
    pairs=[('berth',52)]+([('deck',76)] if sys.argv[1]=='1080' else [])
    assert len(m['samples'])==2*len(pairs)
    for i,(view,fov) in enumerate(pairs):
        before,after=m['samples'][2*i:2*i+2]
        assert [before['file'],after['file']]==[view+'-before.png',view+'-after.png']
        assert not before['visible'] and after['visible']
        assert after['port']=='outer_hub' and after['fov']==fov
        assert all(before[k]==after[k] for k in ('eye','rot','fov','exposure','port'))


if __name__=='__main__':
    action=sys.argv[1]
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    out.mkdir(exist_ok=True)
    if action=='prepare':
        admission();make_observer()
    elif action=='import':
        game.guard.idle(game.host)
        copy_material_inputs(out)
        with game.reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(importer),*game.guard.FLAGS],
                        game.host,'import',out,dict(os.environ,WF_YARD643=str(out),WAYFARER_COMMANDLET='1'))
        assert read(out/'asset.json')['counts']==read(out/'admission.json')['counts']
        actual=read(normal.parent/'packaged-world/review.json')['actual']
        assert ref(Path(actual['path']))==actual
        game.bundle(out,Path(asset[6:]),'EastHead651Cook',assembly=read(Path(actual['path'])))
    elif action=='build':
        write(out/'inputs.json',identity());flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',edit_names={'WayfarerConsole603Audit.inl'},
                          edit_source=lambda name,raw:observer.read_bytes(),marker='east head 651 fixed sightlines')
    elif action in ('720','1080'):
        probe.capture(out,normal,identity,validate,'MAIN651',bundle=out/'bundle',seed=seed,height=int(action))
