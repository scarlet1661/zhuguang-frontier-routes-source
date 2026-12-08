"""Resolve screen-space highlights back to triangle normals and material in the FBX."""
from geometry import *
from math import tan,radians
from raking import CASES

def grid(key,shot,pixels):
    rows=sources()
    table={k:surface(rows[k],k) for k in key}
    eye,aim,fov,side=shot
    eye=np.array(eye); look=np.array(aim)-eye;look/=np.linalg.norm(look)
    right=np.cross([0.,0,1],look);right/=np.linalg.norm(right);up=np.cross(look,right)
    for x,y in pixels:
        d=look+(right*(x-640)-up*(y-360))*tan(radians(fov/2))/640
        hits=[]
        for k,(m,v,tri,n,a,rv) in table.items():
            t=v[tri]; e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0]
            p=np.cross(d,e2);det=(e1*p).sum(1)
            den=np.where(abs(det)>1.e-8,det,1);s=eye-t[:,0];u=(s*p).sum(1)/den
            q=np.cross(s,e1);vv=q@d/den;dist=(e2*q).sum(1)/den
            ok=(abs(det)>1.e-8)&(u>=0)&(vv>=0)&(u+vv<=1)&(dist>0)
            if ok.any():
                valid=np.flatnonzero(ok);i=valid[dist[valid].argmin()]
                hits.append((dist[i],k,i,m['slots'][m['mat'][i]],np.round(eye+d*dist[i],2).tolist(),(-n[i]).round(3).tolist()))
        if hits:
            _,k,i,mat,pos,normal=min(hits)
            print((x,y),k,i,mat,pos,normal)
if __name__=='__main__':
    details=g.read(OUT/'details.json')
    grid(['part_02488','part_02484'],details['near-aft-return'],[(x,y) for y in (380,465,550) for x in (690,748,778,820,880,930)])
