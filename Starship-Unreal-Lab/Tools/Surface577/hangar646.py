"""Import and compare Claude's frozen MAIN644 neighbour bay in the normal desktop cook."""
import os
import sys
import numpy as np
from yard643 import L,Path,normal,game,probe,flight_audit,copy_material_inputs,ref,read,write,sha
from Workflow import plan

family=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-10-outer-hub-exterior-v1'
pkg=family/'candidate-neighbour-hangar-p0'
handoff=family/'handoff-main644-neighbour-hangar.json'
out=normal.parents[2]/'Hangar646'
asset='/Game/Inspection646/SM_W10_NeighbourHangar_Grey'
seed=out/'hub-berth.json'
observer=Path(__file__).with_suffix('.inl')
importer=observer.with_name('yard643_import.py')

def admit():
    report=read(handoff)['deliver']
    sums=pkg/'SHA256SUMS.txt'
    assert sha(sums)==report['sha256sums']=='6dfaa5f6ca2b95df1655ce338a40ebae3e0eb0d92c8eff2624883320b5bc6ca4'
    entries={n:h for h,n in (l.split(maxsplit=1) for l in sums.read_text('utf-8-sig').splitlines())}
    assert len(entries)+1==report['files']==28
    assert set(entries)=={f.relative_to(pkg).as_posix() for f in pkg.rglob('*') if f.is_file() and f!=sums}
    assert all(sha(pkg/n)==h for n,h in entries.items())
    source=pkg/report['fbx']['path']
    assert sha(source)==report['fbx']['sha256']
    sys.path.insert(0,str(family.parent/'ART-WORLD-14-belt-environment-v1/source-material-rebuild-p0'))
    import k6_fbxio as fbx
    objects=next(n for n in fbx.read(str(source))['top'] if n.name=='Objects')
    geom,=[n for n in objects.kids if n.name=='Geometry']
    vals=lambda node:fbx.value(node.props[0])
    v=vals(geom.one('Vertices')).reshape(-1,3)*[1,-1,1]
    sizes=np.diff(np.flatnonzero(vals(geom.one('PolygonVertexIndex'))<0),prepend=-1)
    slots=vals(geom.one('LayerElementMaterial').one('Materials'))
    assert len(sizes)==420 and np.all(sizes==3)
    binding=read(pkg/'data/assembly-transform.json')
    materials=[dict(name=n,slot=i,path='/Game/World428/Materials/'+n) for i,n in enumerate(binding['slots'])]
    assert np.allclose(binding['locationUeCm'],[-14900,6000,-205]) and binding['scale']==1
    write(out/'admission.json',dict(asset=asset,source=str(source),fbxSHA=sha(source),materials=materials,counts=np.bincount(slots).tolist(),
          boundsCm=[v.min(0).tolist(),v.max(0).tolist()],verifiedFiles=len(entries)+1,identity=ref(sums),binding=ref(pkg/'data/assembly-transform.json')))

def identity():
    return dict(normal=ref(normal),observer=ref(observer),admission=ref(out/'admission.json'),seed=ref(seed))

def validate(result):
    assert result['passed'] and not any(result[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    m=result['presentationMetrics']
    assert m['passed'] and m['restored'] and len(m['samples'])==4
    for b,a in zip(m['samples'][::2],m['samples'][1::2]):
        assert not b['visible'] and a['visible'] and all(b[k]==a[k] for k in ('eye','rot','fov','exposure','port'))
        assert a['port']=='outer_hub' and a['fov']==62

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    action=sys.argv[1]
    if action=='admit':
        admit()
        state=read(out.parent/'CrewModule617/reference-query/phase-108.json')['presentationMetrics']['finalState']
        assert state['flight']['dock']=='outer_hub'
        write(seed,state)
    elif action=='import':
        game.guard.idle(game.host)
        copy_material_inputs(out)
        with game.reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                '-script='+str(importer),*game.guard.FLAGS],game.host,'import',out,
                dict(os.environ,WF_YARD643=str(out),WAYFARER_COMMANDLET='1'))
        assert read(out/'asset.json')['counts']==read(out/'admission.json')['counts']
        published=read(normal.parent/'packaged-world/review.json')['actual']
        assert ref(Path(published['path']))==published
        game.bundle(out,Path(asset[6:]),'Hangar646Cook',assembly=read(Path(published['path'])))
    elif action=='build':
        write(out/'inputs.json',identity())
        write(out/'plan.json',plan.create([Path(__file__),observer,importer],task='MAIN646',test_only=True,
              impacts=['audit','visual'],surfaces=2,scope_review='Nonoperational neighbour bay; same exposure on/off, published assembly, two fixed views.'))
        flight_audit.OUT=out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl'},edit_source=lambda name,raw:observer.read_bytes(),marker='hangar646 fixed hub views')
    elif action in ('720','1080'):
        probe.capture(out,normal,identity,validate,'MAIN646',bundle=out/'bundle',seed=seed,height=int(action))
    else:
        raise ValueError(action)
