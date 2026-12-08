from pathlib import Path
import sys,json
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'model'))
from sections import KEY,meshes as scene,site
parts,piv=scene()
eye=Vector((725.,0.,187.))
pane=parts['part_01822']
tri=(pane['V']*[100,-100,100]+piv['part_01822'])[pane['corners'][site.fbx.triangles(pane)]]
directions=[(Vector(a+(b-a)*(j/16)+(c-a)*(k/16))-eye).normalized()
            for a,b,c in tri for j in range(1,15) for k in range(1,16-j)]
for key in ['part_01821','part_01822','part_01823']:parts.pop(key,None)
old,_=site.make_tree(parts,piv)
parts[KEY]=site.fbx.batch_models(HERE/'model'/(KEY+'.fbx'),{KEY})[KEY]
new,_=site.make_tree(parts,piv)
def clear(tree):
    return {i for i,ray in enumerate(directions) if tree.ray_cast(eye,ray,4000)[0] is None}
a,b=clear(old),clear(new)
stats=dict(driverEyeCm=list(eye),frontPaneSamples=len(directions),beforeClear=len(a),afterClear=len(b),
           lost=len(a-b),gained=len(b-a))
print(stats)
out=HERE.parents[1]/'Automation/Evidence'/HERE.name
(out/'driver-sight.json').write_text(json.dumps(stats,indent=2))
assert a and a==b

