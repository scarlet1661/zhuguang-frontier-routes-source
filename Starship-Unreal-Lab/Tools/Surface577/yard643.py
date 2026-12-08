"""Compare MAIN640 against the existing stone-ridge landing using the published cook."""
import os
import re
import shutil
import sys
from pathlib import Path
from diagnose import L, read, write, ref, sha

sys.path.insert(0, str(L/'Tools'))
from RockStation613 import playable_study as game
from Cabin606 import probe
from Patrol334 import flight_audit

art = L.parent/'Starship-Interior/artifacts/gameplay-art/ART-LAYOUT-634-port-berths'
package = art/'candidate-yard-markings-p0'
out = L/'Automation/Evidence/Yard643'
normal = out.parent/'BerthContact641/normal/static.json'
seed = out.parent/'Session373/shipping/720/crew368-state-108.json'
driver = Path(__file__).resolve()
observer = driver.with_suffix('.inl')
asset = '/Game/Inspection643/SM_AGP005B_YardMarkings640'

def admit():
    sums = package/'SHA256SUMS.txt'
    assert sha(sums) == '305a31afccb3db5662e49f781dc4ad41c42d36a7bf9d6c986c71253c43878deb'
    entries = {n:h for h,n in (row.split('  ',1) for row in sums.read_text('utf-8-sig').splitlines())}
    assert set(entries) == {p.relative_to(package).as_posix() for p in package.rglob('*') if p.is_file() and p != sums}
    assert all(sha(package/n)==h for n,h in entries.items())
    binding = read(package/'data/import-binding.json')
    source = package/binding['asset']['fbx']
    assert sha(source)==binding['asset']['sha256']
    import numpy as np
    sys.path.insert(0,str(art.parent/'ART-WORLD-14-belt-environment-v1/source-material-rebuild-p0'))
    import k6_fbxio as fbx
    objects = next(n for n in fbx.read(str(source))['top'] if n.name=='Objects')
    geometry, = (n for n in objects.kids if n.name=='Geometry')
    def values(node):return fbx.value(node.props[0])
    positions = values(geometry.one('Vertices')).reshape(-1,3)*[100,-100,100]
    ends = np.flatnonzero(values(geometry.one('PolygonVertexIndex'))<0)
    sizes = np.diff(ends,prepend=-1)-2
    slots = values(geometry.one('LayerElementMaterial').one('Materials'))
    counts = [int(sizes[slots==i].sum()) for i in range(3)]
    assert sum(counts)==452
    write(out/'admission.json',dict(asset=asset,source=str(source),fbxSHA=sha(source),materials=binding['materials'],
          counts=counts,boundsCm=[positions.min(axis=0).tolist(),positions.max(axis=0).tolist()],verifiedFiles=len(entries)+1))

def copy_material_inputs(evidence=out):
    # Only stage the three project materials and their referenced dependencies. Never overwrite a host asset.
    pending=[m['path'] for m in read(evidence/'admission.json')['materials']]
    visited=set()
    while pending:
        path=pending.pop()
        if path in visited:continue
        visited.add(path)
        rel=Path('Content')/(path.removeprefix('/Game/')+'.uasset')
        source=L/rel
        dest=game.host/rel
        if dest.exists():assert sha(dest)==sha(source),dest
        else:
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,dest)
        for dependency in re.findall(rb'/Game/[A-Za-z0-9_/]+',source.read_bytes()):
            name=dependency.decode('ascii')
            if (L/'Content'/(name[6:]+'.uasset')).is_file():pending.append(name)
    write(evidence/'host-materials.json',sorted(visited))

def identity():
    return dict(observer=ref(observer),normal=ref(normal),fixture=ref(seed),admission=ref(out/'admission.json'))

def validate(result):
    assert result['passed'] and not any(result[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    metrics=result['presentationMetrics']
    assert metrics['passed'] and metrics['restored']
    before,after=metrics['samples']
    assert [before['visible'],after['visible']]==[False,True]
    assert all(before[k]==after[k] for k in ('eye','rot','exposure','fov','port'))

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    step=sys.argv[1]
    if step=='import':
        admit()
        game.guard.idle(game.host)
        copy_material_inputs()
        with game.reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                '-script='+str(driver.with_name('yard643_import.py')),*game.guard.FLAGS],game.host,'import',out,
                dict(os.environ,WF_YARD643=str(out),WAYFARER_COMMANDLET='1'))
        assert read(out/'asset.json')['counts']==read(out/'admission.json')['counts']
    elif step=='bundle':
        published=read(normal.parent/'packaged-world/review.json')['actual']
        assert sha(Path(published['path']))==published['sha256']
        game.bundle(out,Path(asset[6:]),'Yard643Cook',assembly=read(Path(published['path'])))
    elif step=='build':
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
              edit_names={'WayfarerConsole603Audit.inl'},edit_source=lambda name,raw:observer.read_bytes(),
              marker='yard643 landing view')
    elif step in ('720','1080'):
        probe.capture(out,normal,identity,validate,'MAIN643',bundle=out/'bundle',seed=seed,height=int(step))
    else:raise SystemExit('import | bundle | build | 720 | 1080')
