"""Surface heights, corner normals and inspection-pocket bounds in ship centimeters."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import BASE,prior,np

def surface(side):
    faces=[];slots=[]
    for k in ('part_02484','part_02479' if side>0 else 'part_02478'):
        m,r,_=prior.load(BASE,k);f=np.asarray(m.faces)
        x,y,z=f[:,:,0],side*f[:,:,1],f[:,:,2]
        mask=(x.min(1)<-913)&(x.max(1)>-1120)&(y.max(1)>490)&(z.max(1)>183)
        faces.extend(f[mask]);slots.extend(np.array(list(r['slotAssets']))[np.array(m.slots)[mask]])
    faces=np.array(faces)
    return prior.tree(faces),faces,np.array(slots)

def cross(bvh,side,x,v):
    p,n,i,_=bvh.ray_cast((x,side*(740+v/2),740-v/2),(0,-side,-1))
    return (abs(p.y)+p.z,np.array(n),i) if p else (np.nan,None,None)

if __name__=='__main__':
 for s in [1,-1]:
    b,f,mat=surface(s)
    for v in range(235,443,12):
        vals=[cross(b,s,x,v) for x in np.arange(-1075,-919)]
        d=np.array([a[0] for a in vals]);turn=abs(np.diff(d,2))
        old=[-1012,-1004,-998,-996,-995.2,-994.8,-990,-988,-982,-977,-970,-960,-950,-940,-930]
        print(s,v,'h',[(x,round(cross(b,s,x,v)[0],1)) for x in old[::2]],
              'peak d2 X',int(np.nanargmax(turn[54:114]))-1020,
              'pocket',[(x,mat[i]) for x,(_,_,i) in zip(range(-1075,-919,4),vals[::4]) if i is not None and mat[i] not in ('K01_Ivory','K01_SageFrame')][:12])
