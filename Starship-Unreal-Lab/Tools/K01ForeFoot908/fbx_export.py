"""Run in Blender. Export isolated body parts and sweep exactly the exported geometry."""
import sys, json, hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Nozzle832.model import build as io
from mathutils.kdtree import KDTree
g=np.load(HERE.parents[1]/'Automation/Evidence'/HERE.name/'author.npz')
io.HERE=HERE/'model';io.HERE.mkdir(exist_ok=True)
io.ASSET='/Game/K01ForeFoot908'
slots=[('BoxPaint','Sage'),('Metal','SkirtMetal'),('Frame','Graphite'),('Sole','Graphite')]
rows={}
tag=hashlib.sha256((HERE/'assembly.py').read_bytes()).hexdigest()
for name in ('Box','Shoe','DoorIn','DoorOut'):
    tris,mats=g[name],g[name+"_slots"];used=sorted(set(mats));mesh=io.Surface()
    for tri,slot in zip(tris,mats):
        norm=np.cross(tri[1]-tri[0],tri[2]-tri[0])
        if np.linalg.norm(norm)>1.e-7:io.stern.facet(mesh,tri,norm,used.index(slot))
    key='SM_K01_Box_'+name;io.ORIGINS[key]=np.zeros(3)
    materials={slots[i][0]:'/Game/K01ShellMatch830/Materials/MI_K01_'+slots[i][1] for i in used}
    rows[key]=io.register(key,mesh,materials,['UVMap','UV1'],tag,{'sourcePivotCm':[0.,0.,0.]})
    raw=io.source.batch_models(io.HERE/(key+'.fbx'),{key})[key]
    actual=(raw['V']*[100,-100,100])[raw['corners'][io.source.triangles(raw)]]
    for source,target in ((tris,actual),(actual,tris)):
        pts=target.reshape(-1,3);tree=KDTree(len(pts))
        for j,v in enumerate(pts):tree.insert(v,j)
        tree.balance();assert max(tree.find(v)[2] for v in source.reshape(-1,3))<.003
(io.HERE/'manifest.json').write_text(json.dumps({'parts':rows},indent=2))

