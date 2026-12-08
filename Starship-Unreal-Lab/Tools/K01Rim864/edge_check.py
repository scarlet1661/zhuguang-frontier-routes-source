"""Sample the oblique side-pane border between the upright and the lower sill."""
from pathlib import Path
import json
import sys
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Heel863.model.build import camera_ray,project
from K01Brow852 import lip
from K01Recess854.visibility import overlay
from K01Retainer855.model import build as source

def scan(case,ref):
    scene=lip.parts()
    overlay(scene,source.old.HERE)
    folder=HERE.parent/case/'model'
    overlay(scene,folder)
    mesh,*_=source.old.door.load_mesh(folder,source.KEY,np.zeros(3))
    scene[source.KEY]=np.array(mesh.faces)[:,:,:3]
    names=list(scene)
    ends=np.cumsum([len(p) for p in scene.values()])
    tree=source.old.geom.tre(list(scene.values()))
    old_trim={'part_01838','part_01839','part_02460','part_02462'}
    eye=Vector((1480.,580.,620.))
    per_row=[]
    for y in range(766,916):
        u=np.interp(y,ref[::-1,1],ref[::-1,0])
        hits=[]
        for x in range(int(u)-28,int(u)+42):
            ray=camera_ray(np.array([x+.5,y+.5]))
            pt,n,k,_=tree.ray_cast(eye,ray,3000.)
            while pt is not None and names[np.searchsorted(ends,k,side='right')]==source.KEY and n.dot(ray)>0.:
                pt,n,k,_=tree.ray_cast(pt+ray*.002,ray,3000.)
            if pt is None:continue
            name=names[np.searchsorted(ends,k,side='right')]
            if name in old_trim:hits.append(x)
        per_row.append(len(hits))
    return dict(rowsWithTrim=sum(v>0 for v in per_row),maxPixelsPerRow=max(per_row),
                trimPixels=sum(per_row),sampledRows=len(per_row))

if __name__=='__main__':
    review=HERE.parents[1]/'Automation/Evidence'/HERE.name/'review'
    grid=np.load(review/'sections.npz')['before']
    ref=project(grid[:83,12])
    path=review/'lower-edge-check.json'
    if '--candidate-only' in sys.argv:
        result={'K01Heel863':json.loads(path.read_bytes())['K01Heel863']}
    else:
        result={'K01Heel863':scan('K01Heel863',ref)}
    result[HERE.name]=scan(HERE.name,ref)
    path.write_text(json.dumps(result,indent=2),encoding='utf8')
    print(result)

