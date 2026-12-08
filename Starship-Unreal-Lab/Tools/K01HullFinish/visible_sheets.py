"""Verify line of sight through the assembled skin before choosing which panels to fair."""
from sight_geometry import *
import itertools

def inspect():
    rows=sources()
    tris,keys=hull(rows)
    lo,hi=tris.min(1),tris.max(1)
    candidates=[]
    seen=set()
    for folder in ('survey','wide-survey'):
        for path in (OUT/folder).glob('*.json'):
            for r in g.read(path):
                if (r['key'],r['face']) in seen:continue
                seen.add((r['key'],r['face']))
                if abs(r['error'])<=max(.09,r['boundary']*1.25):continue
                centre=np.array(r['point']); outward=-np.array(r['normal'])
                for direction in ([0,1,.45],[0,-1,.45],[-1,.5,.6],[-1,-.5,.6],[.7,1,-.6],[.7,-1,-.6],[.8,.7,.9],[.8,-.7,.9],[0,0,1],[-.3,0,-1]):
                    d=np.array(direction,dtype=float)
                    d/=np.linalg.norm(d)
                    if d@outward<.20:continue
                    eye=centre+d*240
                    low=np.minimum(eye,centre)-1
                    high=np.maximum(eye,centre)+1
                    valid=((lo<=high)&(hi>=low)).all(1)
                    hit=hits(tris[valid],keys[valid],eye,centre)
                    if hit and abs(hit[1])<.06 and hit[0]==r['key']:
                        candidates.append(dict(folder=folder,**{k:v for k,v in r.items() if k not in ('inside','perimeter','faceIds')},eye=eye.round(2).tolist()))
                        break
    g.write(OUT/'visible.json',candidates)
    for r in sorted(candidates,key=lambda x:abs(x['error'])*x['area']**.25,reverse=True)[:35]:
        print(r['key'],r['face'],r['error'],r['boundary'],round(r['area']),r['point'],r['eye'])
if __name__=='__main__':inspect()
