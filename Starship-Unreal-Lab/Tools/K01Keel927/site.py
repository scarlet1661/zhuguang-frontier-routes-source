"""Read the mounted keel and the hull skins flanking the new centre section, in ship cm."""
import json
from pathlib import Path
import sys
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'K01AftPorts924'))
import sites
from shoulder_site import src,io
BASE=LAB/'Automation/Evidence/K01HullArcs867/assets/491bb499e2c7'
KEY='batch_013_part_02483'
OUT=LAB/'Automation/Evidence/K01Keel927'
read=lambda p:json.loads(p.read_bytes())
def sources():
    # The original assembly inventory provides names/pivots; supersede each local skin with its cooked source.
    meshes,trees=sites.models()
    row=read(BASE/'recipe.json')['rows'][KEY]
    path=BASE/'input'/(KEY+'.fbx')
    import hashlib
    assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
    for key in (KEY,'batch_013_part_02460'):
        meta=read(BASE/'recipe.json')['rows'][key]
        srcfile=BASE/'input'/(key+'.fbx')
        assert hashlib.sha256(srcfile.read_bytes()).hexdigest()==meta['sha256']
        m=src.batch_models(srcfile,{key})[key]
        piv=np.array(meta['pivotCm']);w=m['V']*[100,-100,100]+piv
        meshes[key[-10:]]=(m,piv)
        trees[key[-10:]]=BVHTree.FromPolygons(w.tolist(),m['corners'][src.triangles(m)].tolist(),all_triangles=True)
    return meshes,trees,row
def underside(trees,x,y,exclude=()):
    hits=[]
    for k,b in trees.items():
        if k in exclude:continue
        p,n,i,d=b.ray_cast((x,y,-220),(0,0,1),540)
        if p is not None:hits.append((float(p.z),k))
    return min(hits) if hits else None
if __name__=='__main__':
    _,trees,row=sources()
    for x in [-1180,-1160,-1140,-1120,-1100,-1050,-1000,-960,-920,-900,-850,-750,-550,-300,0,250,350,370,420,480,550,630,720,800,900,1000,1110]:
        print(x,' '.join(f'{v[1][-5:]}:{v[0]:.1f}' if v else 'void' for y in [0,30,65,95,119,140,195] for v in [underside(trees,x,y)]))

