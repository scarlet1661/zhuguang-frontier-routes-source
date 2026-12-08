"""Check actual exported geometry against the approved handle and upper-frame surfaces."""
from pathlib import Path
import sys
import json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Transom920.model.inspect import base,prior

def main():
    old,metadata,_=base()
    new,edited,_=base(HERE/'model')
    assert metadata['slots']==edited['slots'] and metadata['pivotCm']==edited['pivotCm']
    a,b=prior.tree(np.asarray(old.faces)),prior.tree(np.asarray(new.faces))
    errors=[];different_materials=0
    for y in np.arange(-320.25,321,4):
        for z in np.arange(94.75,285,4):
            src=(-1280,y,z)
            x=a.ray_cast(src,(1,0,0),360);q=b.ray_cast(src,(1,0,0),360)
            assert (x[0] is None)==(q[0] is None)
            if x[0] is not None:
                errors.append(abs(x[0].x-q[0].x))
                different_materials+=int(old.slots[x[2]]!=new.slots[q[2]])
    assert errors and max(errors)<.03 and different_materials==0
    # Both broad lands are flat across the central span, including directly
    # underneath the two handles. A stray old support would break these rays.
    bands=[]
    for z0,z1 in [(25,40),(-12,7)]:
        normals=[]; depths=[]
        for z in np.linspace(z0,z1,8):
            xs=[]
            for y in np.linspace(-130,130,27):
                p,n,i,_=b.ray_cast((-1300,y,z),(1,0,0),300)
                assert p is not None and new.slots[i]==edited['slots'].index('K01_Ivory')
                xs.append(p.x);normals.append(np.array(n))
            depths.append(float(np.ptp(xs)))
        bands.append(dict(normal=np.mean(normals,axis=0).round(4).tolist(),maxLateralVariationCm=max(depths)))
    assert max(band['maxLateralVariationCm'] for band in bands)<.05
    n1,n2=[np.array(band['normal']) for band in bands]
    angle=float(np.degrees(np.arccos(np.clip(n1@n2,-1,1))))
    assert 25<angle<65
    report=dict(upperPanelAndHandlesRays=len(errors),maxDeviationCm=max(errors),changedMaterials=different_materials,
                lowerLands=bands,foldAngleDegrees=angle,baseline=metadata['sha256'],candidate=edited['sha256'])
    dest=HERE.parents[1]/'Automation/Evidence'/HERE.name/'review/mesh-check.json'
    dest.write_text(json.dumps(report,indent=2))
    print(report)
if __name__=='__main__':main()
