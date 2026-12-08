"""Locate visible structural joins in the independent below-quarter client camera."""
import json
import sys
from pathlib import Path
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import survey
M=survey.measure

def main():
    rows,old=survey.scene()
    spec=json.loads((HERE/'manifest.json').read_bytes())['parts']
    new=old.copy()
    for k,s in spec.items():new[k]=M.prior.fbx.batch_models(HERE/s['fbx'])[k]
    eye=np.array([-1430.,1260.,37.])
    f=np.array([-1004.,608.,100.])-eye;f/=np.linalg.norm(f)
    right=np.cross([0,0,1],f);right/=np.linalg.norm(right)
    up=np.cross(f,right)
    focal=960./np.tan(np.radians(55./2.))
    trees=[M.tree(rows,parts) for parts in (old,new)]
    hull=spec['part_02484'];feat=hull['features']
    def hit(tree,px,py):
        d=f+(px-960.)/focal*right-(py-540.)/focal*up
        loc,_,i,_=tree[0].ray_cast(Vector(eye),Vector(d))
        if i is None:return None
        key,slot,tri=tree[1][i]
        label=next((k for k,v in feat.items() if v['firstTriangle']<=tri<v['firstTriangle']+v['triangles']),'')
        return (key,slot,label if key=='part_02484' else '',float(np.linalg.norm(np.asarray(loc)-eye)))
    # A regular grid on the full actual image reports every visible cluster,
    # including its appearance at the location of previously exposed backing.
    locations={}
    for y in range(64,905,3):
        for x in range(430,1170,3):
            new_hit=hit(trees[1],x+.5,y+.5)
            if not new_hit or not new_hit[2]:continue
            old_hit=hit(trees[0],x+.5,y+.5)
            dest=locations.setdefault(new_hit[2],[])
            dest.append([x,y,old_hit])
    evidence={}
    for k,hits in locations.items():
        poly=np.array([h[:2] for h in hits])
        lo=poly.min(0);hi=poly.max(0);mid=poly.mean(0)
        i=np.argmin(np.linalg.norm(poly-mid,axis=1))
        x,y,h=hits[i]
        evidence[k]=dict(bounds1080=[int(lo[0]),int(lo[1]),int(hi[0]),int(hi[1])],
             samples=len(hits),sampleStridePx=3,visibleBackplateFormerlySky=sum(h[2] is None for h in hits),
             representative=dict(x=x,y=y,before=h,after=hit(trees[1],x+.5,y+.5)))
    print(evidence)
    (HERE/'grazing-rays.json').write_text(json.dumps(evidence,indent=2),encoding='utf8')
if __name__=='__main__':main()
