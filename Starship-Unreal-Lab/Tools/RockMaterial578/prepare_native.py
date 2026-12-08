"""Pin the frozen first material candidate; no editor or production writes."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from check_scope import L,E,P,digest,write
sys.dont_write_bytecode=True
sys.path[:0]=[str(L/'Tools/Rock568'),str(L/'Tools')]
import mesh_delta as fbx
from Workflow import plan

package=P/'candidate-material-rebuild-p0'
assert digest(package/'SHA256SUMS.txt')=='db46843c3286ce2b4355028e5f474a5854db68c6d6ca27c63fa044cf4697876c'
assert json.loads((E/'scope-p0.json').read_bytes())['scopePassed']
files={}
for line in (package/'SHA256SUMS.txt').read_text().splitlines():
    sha,name=line.split(None,1);name=name.lstrip('*')
    assert digest(package/name)==sha,name
    files[name]=sha
manifest=json.loads((package/'manifest.json').read_bytes())
assert not any(manifest.get(k,False) for k in ('installed','unrealVerified','gpuVerified'))
source=package/'fbx/SM_W14_MotherRock.fbx'
b=fbx.arrays(fbx.k.read(source));uv=b['uv'].copy();uv[:,:,1]=1-uv[:,:,1]
np.savez_compressed(E/'native-expected.npz',triangles=b['triangles']*[1,-1,1],
                   normals=b['normals']*[1,-1,1],uv=uv,slots=b['slots'])
textures=[]
for key,name,size,mode in [('Macro','T_W14_RockMacro_M',1024,'RGBA'),('DetailBC','T_W14_RockPhoto_BC',2048,'RGB'),
                           ('DetailN','T_W14_RockPhoto_N',2048,'RGB'),('DetailORM','T_W14_RockPhoto_ORM',2048,'RGB')]:
    p=package/'textures'/(name+'.png')
    with Image.open(p) as image:
        assert image.size==(size,size) and image.mode==mode,(name,image.size,image.mode)
    textures.append(dict(key=key,name=name,path=str(p),sha256=digest(p),size=size))
F='/Game/World428/RockMaterial578'
review=dict(passed=True,package=str(package),SHA256SUMS=digest(package/'SHA256SUMS.txt'),files=files,
    textures=textures,recipe=str(package/'data/material-recipe.json'),recipeSHA256=digest(package/'data/material-recipe.json'),
    parent=F+'/Materials/M_W14_RockTwoScale',instance=F+'/Materials/MI_W14_RockPhoto',
    sharedCut='/Game/World428/Finish563/MI_W11_CutFace',
    part=dict(source=str(source),sourceSHA=digest(source),candidate=F+'/Meshes/SM_W14_MotherRock',
              baseline='/Game/World428/Foundation574/Meshes/SM_W14_MotherRock',triangles=9920,
              slots=b['names'],nativeMin=(b['triangles']*[1,-1,1]).min((0,1)).tolist(),nativeMax=(b['triangles']*[1,-1,1]).max((0,1)).tolist()),
    estimatedTextureMiB=12.,visualAccepted=False,nativeImported=False,installed=False,
    cpuObservation='Large-scale folds reduced; broader transitions with sparse fractures. Berth effect subtle; CPU image has proxy ship and different lighting, so ordinary client must decide benefit.')
write(E/'native-input.json',review)
paths=['Tools/RockMaterial578/'+n for n in ('prepare_native.py','material_graph.py','native.py','import_native.py','check_scope.py','normal_convention.py')]
q=plan.create(paths,task='MAIN578',scope_review='Isolated material/UV import only. Unchanged exact mesh geometry and cut-slot basis reuse prior clearance/collision. No game source, production asset, lighting or save changes.')
write(E/'native-tool-plan.json',q)
print('Pinned',len(files),'files; 9920 triangles; four textures; native import pending.')
