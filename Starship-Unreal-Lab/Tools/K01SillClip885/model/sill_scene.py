from pathlib import Path
import sys,json
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS/'K01NoseJoints884/model'))
from sections import meshes,KEY,prior,site
BASE='K01NoseJoints884';OUT=TOOLS.parent/'Automation/Evidence'/HERE.parent.name
def scene():
    parts,piv=meshes()
    parts[KEY]=site.fbx.batch_models(TOOLS/BASE/'model'/(KEY+'.fbx'),{KEY})[KEY]
    return parts,piv
def run():
    parts,piv=scene();tree,labels=site.make_tree(parts,piv)
    cam=site.measure.Camera('boarding')
    for x in range(1384,1422,3):
        y=591+(x-1384)*.663
        for off in (-2.,0,2.9,4.8,7.):
            ray=cam.ray(x+.5,y+off+.5);h,normal,i,d=tree.ray_cast(cam.eye,ray)
            if not h:continue
            lbl=labels[i];row=[(lbl[0],lbl[1],lbl[2],np.round(h,1).tolist())]
            for step in range(2):
                h,normal,i,d=tree.ray_cast(h+.006*Vector(ray),ray,50)
                if not h:break
                l=labels[i];row.append((l[0][-6:],l[1],round(d,1)))
            print((x,round(y+off)),row)
if __name__=='__main__':run()
