"""Look for the exact mirrored MAIN706 FBX swatches on released mine equipment."""
import hashlib
import json
import os
from collections import Counter
from pathlib import Path

import unreal

lab=Path(os.environ['WF711_LAB'])
host=lab/'Automation/Work/Release382Assets'
assert Path(unreal.Paths.project_dir()).resolve()==host and '-nullrhi' in unreal.SystemLibrary.get_command_line().lower()
out=lab/'Automation/Evidence/Feeder711'
record=json.loads((lab/'Automation/Evidence/YardBoom701/normal-r2/packaged-world/review.json').read_bytes())['actual']
assembly=Path(record['path']).read_bytes()
assert hashlib.sha256(assembly).hexdigest()==record['sha256']
equipment={f'belt_mine/{i:03d}' for i in (0,1,2,3,10,11,12)}
paths={}
for row in json.loads(assembly)['pieces']:
    if row['id'] in equipment:
        path=row.get('visualAsset') or '/Game/World428/Finish563/Meshes/'+row['asset'].rsplit('/',1)[1]
        paths.setdefault(path,[]).append(row['id'])
assert {i for ids in paths.values() for i in ids}==equipment


def classify(u,v):
    if any(abs(u-centre)<1e-5 for centre in (.03125,.09375,.21875,.28125)):
        if abs(v-.031494140625)<1e-5:return 'mirrored'
        if abs(v-.968505859375)<.0005:return 'intended'
    return 'other'


control=json.loads((out/'native-uv.json').read_bytes())['fbx706']['sections']
assert sum(n for s in control for u,v,n in s['uv0'] if classify(u,v)=='mirrored')==172*3
results=[]
for path,ids in paths.items():
    rel='Content/'+path[6:]+'.uasset'
    raw=(host/rel).read_bytes()
    assert raw==(lab/rel).read_bytes()
    mesh=unreal.load_asset(path)
    assert mesh and mesh.get_num_sections(0)==len(mesh.static_materials)
    rows=[]
    for section in range(mesh.get_num_sections(0)):
        material=mesh.get_material(section).get_path_name()
        if material.split('.')[-1] not in ('MI_W11_MineShell','MI_W11_MineFrame'):continue
        _,indices,_,uvs,_=unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,section)
        assert indices and len(indices)%3==0
        counts=Counter()
        for off in range(0,len(indices),3):
            tri=[uvs[i] for i in indices[off:off+3]]
            if all(p.x==tri[0].x and p.y==tri[0].y for p in tri):
                tag=classify(tri[0].x,tri[0].y)
            else:tag='mapped'
            counts[tag]+=1
        rows.append(dict(index=section,material=material,triangles=len(indices)//3,counts=counts))
    results.append(dict(asset=path,ids=ids,sha256=hashlib.sha256(raw).hexdigest(),sections=rows))
(out/'released-swatch.json').write_text(json.dumps(dict(assemblySHA=record['sha256'],positiveControlTriangles=172,assets=results),indent=2),'utf8')
