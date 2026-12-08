"""Independently remeasure the scarf returns on the exported FBX and the installed support skin."""
import sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Keel927 import site
from K01Keel927.model import smooth_profile,WIDTH
def run(output=site.OUT):
    model=output/'model';row=site.read(model/'manifest.json')['parts'][site.KEY]
    m=site.src.batch_models(model/row['fbx'],{site.KEY})[site.KEY]
    xyz=m['V']*[100,-100,100]+row['pivotCm']
    mesh=site.BVHTree.FromPolygons(xyz.tolist(),m['corners'][site.src.triangles(m)].tolist(),all_triangles=True)
    _,world,_=site.sources()
    skin={k:v for k,v in world.items() if k in ('part_02460','part_02484','SM_K01_ForwardShell829')}
    roots=[];seams=[];centers=[]
    for x in np.linspace(-1133.7,991.7,261):
        w=smooth_profile(x,WIDTH)
        for f in (-.997,-.6,0,.6,.997):
            y=f*w
            a=mesh.ray_cast((x,y,-220),(0,0,1),500)[0]
            top=mesh.ray_cast((x,y,110),(0,0,-1),330)[0]
            h=site.underside(skin,x,y)
            if a is None and abs(f)>.99:continue
            assert a is not None and top is not None and h is not None
            roots.append(top.z-h[0])
            if abs(f)>.99:seams.append(a.z-h[0])
            if f==0:centers.append((x,float(h[0]-a.z)))
    assert min(roots)>2.5 and min(seams)>.2,(min(roots),min(seams))
    assert centers[0][1]<0 and centers[-1][1]<0
    for x0,x1 in [(-1060,-800),(-550,180),(390,850)]:
        vs=[d for x,d in centers if x0<x<x1];assert min(vs)>2.
    print('roots, outer edges, ends:',min(roots),min(seams),centers[0],centers[-1])
    (model/'contact.json').write_text(json.dumps(dict(rays=len(roots),minimumBuriedTopCm=min(roots),
        minimumBuriedSideCm=min(seams),endEmbedCm=[-centers[0][1],-centers[-1][1]],
        contactScope='display skin only',centerProfile=centers),indent=2))
if __name__=='__main__':run()

