"""Measure the new pressed skin on the exported FBX and render both clay views."""
from pathlib import Path
import sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import assembly,site,OUT
from K01HullJoints866 import clay
from sections import cast,BODY

def run():
    base,piv=assembly()
    after,_=assembly(True)
    trees=[site.make_tree(parts,piv) for parts in (base,after)]
    audit={}
    for side in (1,-1):
        locked=[(-1040,306),(-1036,251),(-1031.5,290),(-1050,307),(-1072,307),
                (-1024,325),(-1010,339),(-987,350),(-975,388),(-953,281)]
        for x,v in locked:
            pairs=[cast(tree,side,x,v) for tree,_ in trees]
            assert all(pair[2] is not None for pair in pairs)
            assert abs(pairs[0][0]-pairs[1][0])<.015,(side,x,v,pairs)
            assert trees[0][1][pairs[0][2]][:2]==trees[1][1][pairs[1][2]][:2]
        strips=[]
        for xc,vc in [(-1022,191),(-844,305),(-1056,88)]:
            # Curvature change across the visible old fan, sampled every 2 cm.
            measures=[]
            for tree,labels in trees:
                heights=[]
                for x in np.arange(xc-16,xc+16.1,2.):
                    row=[]
                    for v in np.arange(vc-12,vc+12.1,2.):
                        h,_,i=cast(tree,side,x,v)
                        assert i is not None,(side,x,v)
                        row.append(h)
                    heights.append(row)
                values=np.array(heights)
                angles=np.degrees(np.arctan(np.diff(values,axis=0)/(2*np.sqrt(2))))
                measures.append(round(float(np.percentile(np.abs(np.diff(angles,axis=0)),95)),3))
            strips.append(dict(x=xc,v=vc,p95AdjacentLongitudinalTurnDeg=measures))
        audit[str(side)]=dict(protectedRays=len(locked),sections=strips)
    print(audit,flush=True)
    (OUT/'geometry.json').write_text(json.dumps(audit,indent=2))
    rev=OUT/'review';rev.mkdir(exist_ok=True)
    clay.main((after,piv),rev,solid=True,views=[('near',(-9.98,-6.02,2.83),(-1,-.79,.56),4.35),
                                             ('far',(-9.98,6.02,2.83),(-1,.86,.53),4.35)])
if __name__=='__main__':run()
