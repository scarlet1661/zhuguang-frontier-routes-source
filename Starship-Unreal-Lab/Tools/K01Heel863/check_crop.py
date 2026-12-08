"""Measure first-hit owners on the same 144 × 122 pixel crop as the Shipping comparison."""
from pathlib import Path
import json
import sys
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Heel863.model.build import camera_ray
from K01Brow852 import lip
from K01Recess854.visibility import overlay
from K01Retainer855.model import build as source

def check(case):
    folder=HERE.parent/case/'model'
    scene=lip.parts()
    overlay(scene,source.old.HERE)
    overlay(scene,folder)
    mesh,*_=source.old.door.load_mesh(folder,source.KEY,np.zeros(3))
    scene[source.KEY]=np.asarray(mesh.faces)[:,:,:3]
    keys=list(scene)
    ends=np.cumsum([len(v) for v in scene.values()])
    tree=source.old.geom.tre(list(scene.values()))
    labels=[]
    image=np.zeros((122,144),dtype=np.uint8)
    eye=Vector((1480.,580.,620.))
    for y,x in np.ndindex(image.shape):
        ray=camera_ray(np.array([486+x+.5,639+y+.5]))
        hit,normal,idx,_=tree.ray_cast(eye,ray,4000.)
        # The imported opaque pressing is single-sided; retain the two-sided
        # glazing plus the conservative double-sided stock envelope.
        while (hit is not None and keys[np.searchsorted(ends,idx,side='right')]==source.KEY
               and normal.dot(ray)>0.):
            hit,normal,idx,_=tree.ray_cast(hit+ray*.002,ray,4000.)
        owner='sky'
        if hit is not None:
            k=np.searchsorted(ends,idx,side='right')
            owner=keys[k]
            if owner==source.KEY:
                local=idx-(ends[k-1] if k else 0)
                owner='frame-'+str(mesh.slots[local])
        if owner not in labels:
            labels.append(owner)
        image[y,x]=labels.index(owner)
    out=HERE.parents[1]/'Automation/Evidence'/HERE.name/'review'
    out.mkdir(parents=True,exist_ok=True)
    np.save(out/(case+'-hits.npy'),image)
    (out/(case+'-tags.json')).write_text(json.dumps(labels),encoding='utf8')

if __name__=='__main__':
    for case in sys.argv[sys.argv.index('--')+1:]:
        check(case)

