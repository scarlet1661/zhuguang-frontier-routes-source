"""Locate the approved front-oblique shoulder outline on the current ship skin."""
from pathlib import Path
import sys, json
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent
ROOT=TOOLS.parent
sys.path.insert(0,str(TOOLS))
from K01Transom920.model.inspect import prior
io=prior.io
src=io.source
rows={r['id']:r for r in json.loads((ROOT/'SourceData/import-manifest.json').read_bytes())['parts']}
eye=np.array([1821.,-1639.,-152.])
forward=np.array([-1836.,1639.,224.]);forward/=np.linalg.norm(forward)
right=np.cross([0,0,1],forward);right/=np.linalg.norm(right)
up=np.cross(forward,right)
focal=960/np.tan(np.radians(28))
def ray(x,y):
    return forward+(x-960)/focal*right-(y-540)/focal*up
def project(p):
    off=p-eye;return np.array([960+focal*(off@right)/(off@forward),540-focal*(off@up)/(off@forward)])
def load_site():
    ids={r['id'] for r in rows.values() if r['fbx']=='batch_013.fbx'}
    stock=src.batch_models(ROOT/'SourceData/FBX/batch_013.fbx',ids)
    meshes={}
    for k,m in stock.items():
        meshes[k]=(m,np.asarray(rows[k]['origin']))
    for folder,k in [('K01TransomLocks921','part_02484'),('K01SillReturn886','SM_K01_ForwardShell829')]:
        d=TOOLS/folder/'model'
        row=json.loads((d/'manifest.json').read_bytes())['parts'][k]
        meshes[k]=(src.batch_models(d/row['fbx'],{k})[k],np.asarray(row['pivotCm']))
    trees={}
    for k,(m,pivot) in meshes.items():
        xyz=m['V']*[100,-100,100]+pivot
        ids=m['corners'][src.triangles(m)]
        trees[k]=BVHTree.FromPolygons(xyz.tolist(),ids.tolist(),all_triangles=True)
    return meshes,trees
def picks(trees,x,y):
    result=[]
    for k,t in trees.items():
        p,n,i,d=t.ray_cast(eye,ray(x,y),4000)
        if p is not None:
            result.append((d,k,i,list(p)))
    return sorted(result)
if __name__=='__main__':
    ms,trees=load_site()
    for x in [568,635,425,-545,-674,-811,-975,-1007]:
        print('vertical x',x)
        for y in [220,265,308,334,385,455,555]:
            line=[]
            for s in (1,-1):
                hits=[]
                for k,t in trees.items():
                    p,n,i,d=t.ray_cast((x,-y,600*s),(0,0,-s),1200)
                    if p is not None:
                        hits.append((d,k,int(round(p.z)),round(n.z*s,2)))
                line.append([(k[-5:],z,n) for _,k,z,n in sorted(hits)[:2]])
            print(y,line)
    for x,y in [(775,339),(782,330),(793,319),(806,313),(815,310),(828,333),(843,330),(885,313),(950,303),(1050,320),(1160,354),(1230,375),(770,360)]:
        print((x,y),[(k,i,np.round(p,1).tolist()) for d,k,i,p in picks(trees,x,y)[:4]])
