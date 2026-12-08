"""Export new rigid bodies; reuse the two already-imported MAIN900 doors."""
from pathlib import Path
import sys,json,hashlib,numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent))
from K01Nozzle832.model import build as io
out=HERE.parents[1]/'Automation/Evidence'/HERE.name
src=np.load(out/'author.npz')
dest=HERE/'model';dest.mkdir(exist_ok=True);io.HERE=dest;io.ASSET='/Game/K01ForeFoot903'
slots=[('BoxPaint','Sage'),('Metal','SkirtMetal'),('Frame','Graphite'),('Sole','Graphite')]
rows={};tag=hashlib.sha256((HERE/'assembly.py').read_bytes()).hexdigest()
for name in src.files:
    if name.endswith('_slots') or name.startswith('Door'):continue
    t=src[name];mats=src[name+'_slots'];used=sorted(set(mats));m=io.Surface()
    for tri,slot in zip(t,mats):
        n=np.cross(tri[1]-tri[0],tri[2]-tri[0])
        if np.linalg.norm(n)>1e-7:io.stern.facet(m,tri,n,used.index(slot))
    k='SM_K01_Box_'+name
    io.ORIGINS[k]=np.zeros(3);materials={slots[i][0]:'/Game/K01ShellMatch830/Materials/MI_K01_'+slots[i][1] for i in used}
    rows[k]=io.register(k,m,materials,['UVMap','UV1'],tag,{'sourcePivotCm':[0.,0.,0.]})
    raw=io.source.batch_models(dest/(k+'.fbx'),{k})[k]
    v=(raw['V']*[100,-100,100])[raw['corners'][io.source.triangles(raw)]]
    def ptset(a):return np.unique(np.round(a.reshape(-1,3),3),axis=0)
    a=ptset(t);b=ptset(v)
    # FBX float32 may straddle a rounding boundary; check actual nearest point.
    from mathutils.kdtree import KDTree
    for source,target in [(a,b),(b,a)]:
        tree=KDTree(len(target))
        for i,pt in enumerate(target):tree.insert(pt,i)
        tree.balance();assert max(tree.find(p)[2] for p in source)<.003
(dest/'manifest.json').write_text(json.dumps({'parts':rows},indent=2))
