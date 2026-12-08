"""Measure finished lock faces and the retained lower return in the re-read FBX."""
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Transom920.model.inspect import base, prior


def lower(mesh):
    p = np.asarray(mesh.faces)[:,:,:3]
    mask = (p[:,:,2].max(1)<91.36) & (p[:,:,0].max(1)<-1100) & (abs(p[:,:,1]).max(1)<265)
    return p[mask], np.asarray(mesh.slots)[mask]


def main():
    old, row, uv = base(HERE.parent/'K01Transom920/model')
    new, after, new_uv = base(HERE/'model')
    assert uv==new_uv and all(row[k]==after[k] for k in ('slotAssets','pivotCm','slots'))
    a, old_slots = lower(old)
    b, new_slots = lower(new)
    assert a.shape==b.shape and np.allclose(a,b,rtol=0,atol=.001) and np.array_equal(old_slots,new_slots)
    tree = prior.tree(np.asarray(new.faces))
    def hit(y,z):
        p,n,i,_ = tree.ray_cast((-1300,y,z),(1,0,0),350)
        assert p is not None and n.x < -.80
        return p.x+1150.6, after['slots'][new.slots[i]]
    report = {}
    for sign in (-1,1):
        rect = [hit(sign*107 + y,151.5+z) for y in range(-25,26,2) for z in range(-11,12,2)]
        assert max(abs(d) for d,_ in rect)<.005 and all(s=='K01_Graphite' for _,s in rect)
        cy = sign*169
        disk = [hit(cy+d,151.5) for d in (-3.2,3.2)]
        side = [hit(cy+d,151.5) for d in (-6,6)]
        center = hit(cy,151.5)
        assert all(abs(d-.12)<.005 and s=='K01_Sage' for d,s in disk)
        assert all(abs(d)<.005 and s=='K01_Graphite' for d,s in side), (sign, side)
        assert center[1]=='K01_SocketMatte' and abs(center[0]-1.75)<.005
        report[str(sign)] = dict(filledFaceSamples=len(rect),toolFaceSetbackCm=disk[0][0],hexFloorCm=center[0])
    report['retainedLowerTriangles'] = len(a)
    report['maxLowerVertexDeltaCm'] = float(abs(a-b).max())
    destination = HERE.parents[1]/'Automation/Evidence'/HERE.name/'review'
    destination.mkdir(exist_ok=True, parents=True)
    (destination/'geometry.json').write_text(json.dumps(report,indent=2))
    print(report)

if __name__=='__main__':
    main()
