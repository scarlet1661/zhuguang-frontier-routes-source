import json,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Transom920.model.inspect import base
from K01ServiceLadder930 import geometry as g
ev=here.parents[1]/'Automation/Evidence';out=ev/here.name;model=out/'model'
body,row,uv=base(ev/'K01LadderRetract934/model')
raw=np.array(body.faces);p=raw[:,:,:3];v=p.reshape(-1,3)
tree=BVHTree.FromPolygons(v.tolist(),np.arange(len(v)).reshape(-1,3).tolist(),all_triangles=True)
def roof(x,y):
 hit=tree.ray_cast((x,y,600),(0,0,-1),900)[0]
 return round(hit.z,3) if hit else None
if __name__=='__main__':
 for x in [-143,-135,-125,-95,-55,-25,0,50,100,125,160,200,240,280,315,345,365,397]:
  print(x,[roof(x,y) for y in (-362,-350,-340,-330,-320,-310,-300,-290,-280,-260,-240,-220,-200,-180,-155)],flush=True)
