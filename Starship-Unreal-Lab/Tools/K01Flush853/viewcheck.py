"""Check forward visibility through the exported overlay from the original pilot eye."""
from pathlib import Path
import sys
import json
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Brow852 import lip
from K01Canopy851 import aperture as geom
def main():
    baseline=lip.parts()
    for i in (126,129,2278,2281):
        k=f'part_{i:05}';r=geom.rows[k]
        baseline[k]=geom.native_tri(geom.source.batch_models(geom.DATA/'FBX'/r['fbx'],{k})[k],r['origin'])
    scene=baseline.copy()
    key=geom.forward
    mesh=geom.source.batch_models(HERE/'model'/(key+'.fbx'),{key})[key]
    scene[key]=geom.native_tri(mesh,np.zeros(3))
    seed=geom.scene()[1]['part_01822']
    pilot=Vector((725.,0.,187.))
    rays=[(Vector(a+(b-a)*j/16+(c-a)*k/16)-pilot).normalized() for a,b,c in seed for j in range(1,15) for k in range(1,16-j)]
    def clear(parts):
        pane=geom.tre([parts['part_01822']])
        cover=geom.tre([m for name,m in parts.items() if name not in geom.pane])
        return {i for i,r in enumerate(rays) if pane.ray_cast(pilot,r,3500)[0] is not None and cover.ray_cast(pilot,r,3500)[0] is None}
    a,b=clear(baseline),clear(scene)
    data=dict(originallyClear=len(a), retained=len(a&b), lost=len(a-b))
    print(data)
    assert a<=b
    (geom.LAB/'Automation/Evidence'/HERE.name/'review/geometry.json').write_text(json.dumps(data,indent=2),encoding='utf8')
if __name__=='__main__':main()
