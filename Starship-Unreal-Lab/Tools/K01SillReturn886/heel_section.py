"""Compare sharp depth steps through the toe in the two assembled exports."""
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'model'))
from profile import data,sections,scene,KEY,site,prior,OUT
def run():
    _,_,_,F,S=data();g=sections(F,S);parts,pivots=scene()
    before,_=site.make_tree(parts,pivots)
    parts[KEY]=site.fbx.batch_models(HERE/'model'/(KEY+'.fbx'),{KEY})[KEY]
    after,_=site.make_tree(parts,pivots)
    result=[]
    for grid in g:
        sign=np.sign(grid[0,6,1]);n=prior.unit(np.array([.42,.74*sign,.53]))
        for j in (5,6,7,8,9):
            a=grid[14,j];d=(a-grid[18,j])/7.30
            # Stay on the outer face, from the intact sill towards the opaque nose.
            points=[a+t*d for t in np.arange(15.,51.,1.)];pair=[]
            for tree in (before,after):
                heights=[]
                for ii,p in enumerate(points):
                    hit=tree.ray_cast(p+50*n,-n,120)[0]
                    if hit is None:
                        heights.append(float('nan'));continue
                    heights.append(float((np.array(hit)-p)@n))
                steps=np.diff(heights)
                pair.append(dict(noHit=sum(not np.isfinite(v) for v in heights),maxStepCm=round(float(np.nanmax(np.abs(steps))),2),heightsCm=[round(v,2) if np.isfinite(v) else None for v in heights]))
            result.append(dict(side=int(sign),section=j,before=pair[0],after=pair[1]))
    (OUT/'toe-sections.json').write_text(json.dumps(result,indent=2))
    print([(r['side'],r['section'],r['before']['maxStepCm'],r['after']['maxStepCm']) for r in result])
if __name__=='__main__':run()
