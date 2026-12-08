"""Inspect the short-bridge door in a private north-hub fixture."""
import os
import sys
from pathlib import Path
import numpy as np
import hangar646 as p0
import gallery648 as p1
import west_loading654 as routes
from hangar646 import L, game, flight_audit, probe, read, ref, sha, write, seed

pkg=p0.family/'candidate-neighbour-hangar-backdoor-p2'
handoff=p0.family/'handoff-main654-hangar-backdoor.json'
out=p0.out.parent/'WestDoor658'
baseline=p0.out.parent/'Tank650/normal/static.json'
names=['SM_W10_NeighbourHangar_Grey','SM_W10_NeighbourHangar_Gallery_Grey']
meshes=['/Game/Inspection658/WestDoor/'+name for name in names]
observer=Path(__file__).with_suffix('.inl')
importer=out/'import_door.py'


def prepare():
    out.mkdir(exist_ok=True)
    delivery=read(handoff)['deliver']
    manifest=pkg/'SHA256SUMS.txt'
    assert sha(manifest)==delivery['sha256sums']=='a51127872a245d011d5b78bb1d5cf8f3edcc5b3494c2d5452b880074bd58665b'
    entries={n:h for h,n in (line.split(maxsplit=1) for line in manifest.read_text('utf-8-sig').splitlines())}
    assert len(entries)+1==delivery['files']==17 and set(entries)=={p.relative_to(pkg).as_posix() for p in pkg.rglob('*') if p.is_file() and p!=manifest}
    assert all(sha(pkg/n)==h for n,h in entries.items())
    binding=read(p0.pkg/'data/assembly-transform.json')
    assert np.allclose(read(pkg/'data/replacement-list.json')['transform']['locationUeCm'],binding['locationUeCm'])
    sys.path.insert(0,str(p0.family.parent/'ART-WORLD-14-belt-environment-v1/source-material-rebuild-p0'))
    import k6_fbxio as fb
    assets=[]
    for i,name in enumerate(names):
        f=pkg/'fbx'/(name+'.fbx')
        objects=next(n for n in fb.read(str(f))['top'] if n.name=='Objects')
        geo,=[n for n in objects.kids if n.name=='Geometry']
        values=lambda n:fb.value(n.props[0])
        verts=values(geo.one('Vertices')).reshape(-1,3)*[1,-1,1]
        idx=values(geo.one('PolygonVertexIndex'))
        counts=np.bincount(values(geo.one('LayerElementMaterial').one('Materials'))).tolist()
        assert np.all(np.diff(np.flatnonzero(idx<0),prepend=-1)==3) and sum(counts)==[540,324][i]
        assert counts==([96,384,60] if i==0 else [276,48])
        assets.append(dict(asset=meshes[i],source=str(f),fbxSHA=sha(f),counts=counts,
            boundsCm=[verts.min(0).tolist(),verts.max(0).tolist()],
            materials=[dict(name=n,slot=j,path='/Game/World428/Materials/'+n) for j,n in enumerate(binding['slots'][:len(counts)])]))
    write(out/'admission.json',dict(manifest=ref(manifest),assets=assets,view=read(pkg/'data/render-report.json')['view']))
    # Reuse the existing native import and readback, once for each replacement.
    body=p0.importer.read_text('utf8').split("path=record['asset']",1)[1].split("(out/'asset.json')",1)[0]
    body=body.replace('len(names)==3','len(names)==len(materials)').replace('counts=[0,0,0]','counts=[0]*len(names)').replace('for i in range(3))','for i in range(len(names)))')
    body=body.replace('sub.enable_section_collision(mesh,False,0,i)','sub.enable_section_collision(mesh,True,0,i)')
    body=body.replace('not any(sub.is_section_collision_enabled','all(sub.is_section_collision_enabled')
    body=body.replace('assert lib.save_loaded_asset','mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag",ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)\nassert lib.save_loaded_asset')
    template="""import json,os
from pathlib import Path
import unreal as ue
out=Path(os.environ['WF_WEST_DOOR'])
assert Path(ue.Paths.project_dir()).resolve()==out.parents[1]/'Work/Release382Assets'
lib=ue.EditorAssetLibrary
receipts=[]
for record in json.loads((out/'admission.json').read_bytes())['assets']:
"""
    body="path=record['asset']"+body+"receipts.append(dict(asset=path,counts=counts,slots=names,boundsCm=bounds))"
    importer.write_text(template+'\n'.join('    '+line for line in body.splitlines())+
                        "\n(out/'native.json').write_text(json.dumps(receipts),encoding='utf8')\n",'utf8')


def native():
    game.guard.idle(game.host)
    if not (out/'native.json').exists():
        with game.reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript','-script='+str(importer),*game.guard.FLAGS],
                game.host,'import',out,dict(os.environ,WF_WEST_DOOR=str(out),WAYFARER_COMMANDLET='1'))
    assert [sum(r['counts']) for r in read(out/'native.json')]==[540,324]
    write(out/'asset.json',dict(asset=meshes[0]))
    table=read(baseline.parent/'packaged-world/review.json')['actual']
    assert ref(Path(table['path']))==table
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(meshes[0][6:]),'WestDoor658Cook',assembly=read(Path(table['path'])),
                    extra_assets=[meshes[1],p0.asset,p1.asset])


def identity():
    return dict(driver=ref(Path(__file__)),observer=ref(observer),admission=ref(out/'admission.json'),
                routes=routes.identity(),seed=ref(seed),normal=ref(baseline),inputs=ref(out/'bundle/files.json'))


def substitute(name,raw):
    if name=='WayfarerCargoPresentation.h':
        key=b'    FTransform RoverPoseInShip() const;'
        assert raw.count(key)==1
        return raw.replace(key,key+b'\n    bool AuditWestRoll(FVector& P);')
    if name=='WayfarerCargoPresentation.cpp':
        return raw+b'\nbool AWayfarerCargoPresentation::AuditWestRoll(FVector& P){FQuat Q=FQuat::Identity;if(!FollowSurface(P,Q))return false;Rover->SetRelativeTransform(FTransform(Q,P));return true;}\n'
    if name!='WayfarerConsole603Audit.inl':return routes.inject(name,raw)
    original=routes.inject(name,raw).decode()
    track_code=original.split('TArray<FWayfarerCargoTrack> Tracks;',1)[1].split('auto* Def=',1)[0]
    return observer.read_text('utf8').replace('/* TRACKS */',track_code).encode()


def validate(r):
    m=r['presentationMetrics']
    assert r['passed'] and m['passed'] and m['restored'],m
    assert not any(r[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    a,b=m['samples']
    assert [a['file'],b['file']]==['bridge-before.png','bridge-after.png']
    assert all(a[k]==b[k] for k in ('eye','rot','fov','exposure','port'))


if __name__=='__main__':
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    action=sys.argv[1]
    if action=='prepare':prepare()
    elif action=='import':native()
    elif action=='build':
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl','WayfarerCargo.cpp','WayfarerCargo.h','WayfarerCargoPresentation.h','WayfarerCargoPresentation.cpp','WayfarerPackageAudit.cpp'},
            edit_source=substitute,marker='west door 658')
    else:
        probe.capture(out,baseline,identity,validate,'MAIN654 west door',bundle=out/'bundle',seed=seed,height=int(action))
