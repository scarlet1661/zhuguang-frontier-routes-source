"""Compare the visible static hull and the two nozzle faces from the Shipping cameras."""
import json
import sys
from pathlib import Path
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import survey as s

def compare():
    old,piv=s.assembly()
    new=old.copy()
    model=HERE/'model'
    for k,row in json.loads((model/'manifest.json').read_bytes())['parts'].items():
        assert np.allclose(row['pivotCm'],piv[k])
        new[k]=s.fbx.batch_models(model/row['fbx'],{k})[k]
    bases=[s.make_tree(v,piv) for v in (old,new)]
    stats={}
    for view,(x0,y0,x1,y1) in [('stern',(345,381,1254,837)),('boarding',(377,385,1564,735))]:
        camera=s.measure.Camera(view);eye=Vector(camera.eye)
        cores={'part_02513','part_02514'}
        changes=[]
        sky=[0,0]
        core_count=[0,0];core_lost=0
        for y in range(y0,y1,2):
            for x in range(x0,x1,2):
                ray=Vector(camera.ray(x+.5,y+.5))
                pair=[]
                for t,labels in bases:
                    hit=t.ray_cast(eye,ray)[2]
                    pair.append(labels[hit][0] if hit is not None else '')
                for i,k in enumerate(pair):
                    sky[i]+=not bool(k);core_count[i]+=k in cores
                if pair[0] in cores and pair[1]!=pair[0]:core_lost+=1
                if bool(pair[0])!=bool(pair[1]):changes.append((x,y,pair))
        stats[view]=dict(stridePx=2,box=(x0,y0,x1,y1),nozzleSamplesBeforeAfter=core_count,
                         nozzleSamplesLost=core_lost,
                         originallySolidNowEmpty=sum(not bool(v[2][1]) for v in changes),
                         originallyEmptyNowSolid=sum(not bool(v[2][0]) for v in changes),
                         outlineExamples=changes[:12])
    print(stats)
    assert stats['stern']['nozzleSamplesBeforeAfter'][0]>0
    assert not any(st['nozzleSamplesLost'] for st in stats.values())
    (s.LAB/'Automation/Evidence'/HERE.name/'review/mesh-view-check.json').write_text(
        json.dumps(stats,indent=2),encoding='utf8')
if __name__=='__main__':compare()
