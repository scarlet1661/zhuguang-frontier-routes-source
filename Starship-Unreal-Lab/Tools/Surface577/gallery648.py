"""Compare P0 against P0 + the MAIN646 increment; keep both private meshes collision-free."""
import os
import sys
from pathlib import Path

import numpy as np
import hangar646 as p0
from hangar646 import game, normal, seed, probe, flight_audit, read, ref, sha, write, L

pkg=p0.family/'candidate-neighbour-hangar-berthside-p1'
out=p0.out.parent/'Gallery648'
asset='/Game/Inspection648/SM_W10_NeighbourHangar_Gallery_Grey'
handoff=p0.family/'handoff-main646-berthside.json'
observer=out/'observer.inl'
importer=out/'import_gallery.py'


def admit():
    out.mkdir(exist_ok=True)
    h=read(handoff)['deliver']
    sums=pkg/'SHA256SUMS.txt'
    assert sha(sums)==h['sha256sums']=='00566c00516966e04143ca03e7f3532847e905437bd4424f0554760912c0faf9'
    rows={name:digest for digest,name in (line.split(maxsplit=1) for line in sums.read_text('utf-8-sig').splitlines())}
    assert len(rows)+1==h['files']==25 and set(rows)=={f.relative_to(pkg).as_posix() for f in pkg.rglob('*') if f.is_file() and f!=sums}
    assert all(sha(pkg/name)==digest for name,digest in rows.items())
    assert ref(p0.pkg/'SHA256SUMS.txt')==read(p0.out/'admission.json')['identity']
    sys.path.insert(0,str(p0.family.parent/'ART-WORLD-14-belt-environment-v1/source-material-rebuild-p0'))
    import k6_fbxio as fbx
    source=pkg/h['fbx']['path']
    objects=next(n for n in fbx.read(str(source))['top'] if n.name=='Objects')
    geometry,=[n for n in objects.kids if n.name=='Geometry']
    get=lambda n:fbx.value(n.props[0])
    verts=get(geometry.one('Vertices')).reshape(-1,3)*[1,-1,1]
    indices=get(geometry.one('PolygonVertexIndex'))
    assert np.all(np.diff(np.flatnonzero(indices<0),prepend=-1)==3)
    faces=np.where(indices<0,-indices-1,indices).reshape(-1,3)
    counts=np.bincount(get(geometry.one('LayerElementMaterial').one('Materials'))).tolist()
    assert len(faces)==sum(counts)==336
    binding=read(pkg/'data/assembly-transform.json')
    assert np.allclose(binding['locationUeCm'],[-14900,6000,-205]) and binding['scale']==1
    assert [binding[k] for k in ('xAxisUe','yAxisUe','zAxisUe')]==np.eye(3).tolist()
    # Exact conservative rejection: each triangle must be wholly outside along at least one axis.
    site=(verts[:,[1,0,2]]*[-1,1,1]+binding['locationUeCm'])/100
    tris=site[faces];lo,hi=tris.min(1),tris.max(1)
    zones={'clearBay':([-149,50,-2.05],[-112,70,9.95]),'westDoor':([-149.1,50,-2.05],[-148.9,70,8.95]),
           'bridgeBeyondDoorFace':([-110.949,62,-2.05],[-104,68,.95]),
           'S0':([-500,-45,-5],[500,45,35])}
    for k,(minimum,maximum) in zones.items():
        assert not np.any(np.all((hi>np.array(minimum)+1e-5)&(lo<np.array(maximum)-1e-5),axis=1)),k
    assert binding['slots']==[m['name'] for m in read(p0.out/'admission.json')['materials']]
    assert counts==[276,60]
    write(out/'admission.json',dict(asset=asset,source=str(source),sourceSHA=sha(source),identity=ref(sums),counts=counts,
          materials=read(p0.out/'admission.json')['materials'][:2],unusedPalette=binding['slots'][2:],boundsCm=[verts.min(0).tolist(),verts.max(0).tolist()],trianglesExcludedFrom=list(zones)))
    adapter=p0.importer.read_text('utf8')
    for old,new in [('len(names)==3','len(names)==len(materials)'),('counts=[0,0,0]','counts=[0]*len(materials)'),
                    ('is_section_collision_enabled(mesh,0,i) for i in range(3)','is_section_collision_enabled(mesh,0,i) for i in range(len(names))')]:
        assert adapter.count(old)==1,old
        adapter=adapter.replace(old,new)
    importer.write_text(adapter,encoding='utf8')
    # Inherit the already proven fixed views, camera restore and ordinary-client capture.
    text=p0.observer.read_text('utf8')
    def change(old,new):
        nonlocal text
        assert text.count(old)==1
        text=text.replace(old,new)
    change('static UStaticMeshComponent* Hangar=nullptr;', 'static UStaticMeshComponent* Hangar=nullptr; static UStaticMeshComponent* Shell=nullptr;')
    change('if(Hangar){Hangar->DestroyComponent();Hangar=nullptr;}','if(Hangar){Hangar->DestroyComponent();Hangar=nullptr;} if(Shell){Shell->DestroyComponent();Shell=nullptr;}')
    change('if(!Check(TEXT("pad and imported mesh"),Terminal&&Terminal->GetAttachParent()&&Mesh))',
           'auto* Gallery=LoadObject<UStaticMesh>(nullptr,TEXT("'+asset+'.SM_W10_NeighbourHangar_Gallery_Grey")); if(!Check(TEXT("P0 and gallery assets"),Terminal&&Terminal->GetAttachParent()&&Mesh&&Gallery))')
    change('PreviousCamera=Pilot.Camera->GetComponentTransform();','''Shell=NewObject<UStaticMeshComponent>(Terminal->GetOwner());Terminal->GetOwner()->AddInstanceComponent(Shell);
  Shell->SetMobility(EComponentMobility::Movable);Shell->SetupAttachment(Hangar->GetAttachParent());Shell->SetRelativeTransform(Hangar->GetRelativeTransform());
  Shell->SetStaticMesh(Mesh);Shell->SetCollisionEnabled(ECollisionEnabled::NoCollision);Shell->SetGenerateOverlapEvents(false);
  Shell->SetCanEverAffectNavigation(false);Shell->RegisterComponent();Hangar->SetStaticMesh(Gallery);
  if(!Shell->IsVisible() || !Shell->GetComponentTransform().Equals(Hangar->GetComponentTransform()))return End(false);
  PreviousCamera=Pilot.Camera->GetComponentTransform();''')
    change('hangar646 fixed hub views','gallery648 fixed hub views')
    # One binary for both isolated bundles; only the tank bundle mounts this private asset.
    signature='Map Console603('
    orbit=Path(__file__).with_name('tank_orbit647.inl').read_text('utf8')
    assert orbit.count(signature)==text.count(signature)==1
    wrapper='''
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool Extra=false){
 static const bool Tank=FPackageName::DoesPackageExist(TEXT("/Game/World428/Tanks647/SM_HubTankSupports"));
 return Tank?TankOrbit647(R,Pilot,Extra):Gallery648(R,Pilot,Extra);
}
'''
    observer.write_text(orbit.replace(signature,'Map TankOrbit647(')+text.replace(signature,'Map Gallery648(')+wrapper,encoding='utf8')


def identity():
    return dict(base=ref(normal),seed=ref(seed),observer=ref(observer),admission=ref(out/'admission.json'))


if __name__=='__main__':
    action=sys.argv[1]
    if action=='admit':
        admit()
    elif action=='build':
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl'},edit_source=lambda name,raw:observer.read_bytes(),marker='gallery648 fixed hub views')
    elif action=='import':
        game.guard.idle(game.host)
        with game.reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(importer),*game.guard.FLAGS],
                          game.host,'import',out,dict(os.environ,WF_YARD643=str(out),WAYFARER_COMMANDLET='1'))
        assert read(out/'admission.json')['counts']==read(out/'asset.json')['counts']
        game.bundle(out,Path(asset[6:]),'Gallery648Cook',assembly=read(p0.out/'bundle/assembly.json'),extra_assets=[p0.asset])
    else:
        probe.capture(out,normal,identity,p0.validate,'MAIN648',bundle=out/'bundle',seed=seed,height=int(action))
