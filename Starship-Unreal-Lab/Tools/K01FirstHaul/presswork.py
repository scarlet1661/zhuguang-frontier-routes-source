"""Cross-section tools for K01. Distances are ship centimetres, not drawing units.
The common return on each fold has its own faces. Only bend radii are smooth;
the flats on either side keep their manufactured break. No two-sided polygons.
"""
import numpy as np,math
from rib_loft import Skin
def norm(v):
    return np.linalg.norm(v,axis=-1,keepdims=True)
def unit(v):
    return v/np.maximum(1.e-15,norm(v))
def smooth(q):
    t=np.clip(q,0,1)
    return t*t*(3.-2.*t)
def interp(track,x):
    v=np.asarray(track)
    return np.array([np.interp(x,v[:,0],row)for row in v.T[1:]])
def corner(track,cut=6,steps=4):
    p=np.array(track,dtype='f8')
    if np.isscalar(cut):cut=np.full(len(p),cut)
    pts=[p[0]]
    for i in range(1,len(p)-1):
        l,r=abs(p[i,0]-p[i-1,0]),abs(p[i+1,0]-p[i,0])
        if not cut[i]:pts.append(p[i]);continue
        a,b,c=p[i-1:i+2]
        run=min(cut[i],min(l,r)*.46)
        for t in np.linspace(0,1,steps+1):
            pts.append(b+(a-b)*(1.-t)**2*run/l+(c-b)*t*t*run/r)
    pts.append(p[-1])
    return np.array(pts)

def tri_skin(name,v,t,c,smooth_group=None):
    v=np.asarray(v,dtype='f8');t=np.array(t,dtype='i4')
    n=unit(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]))
    if norm(n).min()<.99:raise ValueError(name+' fell through')
    if smooth_group is not None:
        keys=t+np.repeat(np.asarray(smooth_group,dtype='i4')[:,None],3,axis=1)*len(v)
        idx,redirect=np.unique(keys.reshape(-1),return_inverse=True)
        out=np.zeros((idx.size,3))
        # Interior angle weighting preserves the tangent on long skinny shoulders.
        vv=v[t];a=vv[:,[1,2,0]]-vv;b=vv[:,[2,0,1]]-vv
        weight=np.arctan2(norm(np.cross(a,b)),(a*b).sum(-1,keepdims=True))
        np.add.at(out,redirect,(n[:,None]*weight).reshape(-1,3))
        N=unit(out)[redirect.reshape(-1,3)]
    else:N=np.repeat(n[:,None],3,axis=1)
    slots=list(dict.fromkeys(c));names={name:i for i,name in enumerate(slots)}
    return Skin(name,np.zeros(3),v,N[:,::-1,:],t,np.fromiter((names[k]for k in c),int),slots)

def loft(name,sections,coats,rad=1.7,ends=None,parts=3):
    """Sections follow a wall around a common axis. The material belongs to
    the outgoing flat. Roll blends get the finish of the flatter flange."""
    sp=np.asarray(sections,dtype='f8')
    ends=ends or [coats[0],coats[0]]
    off=np.roll(sp,1,axis=1)-sp;on=np.roll(sp,-1,axis=1)-sp
    span=np.minimum(norm(on),norm(off))*.44
    at=np.minimum(np.broadcast_to(np.asarray(rad),sp.shape[1])[None,:,None],span)
    columns=[];cl=[];ng=[]
    for i,c in enumerate(coats):
        p=sp[:,i];u=off[:,i];w=on[:,i]
        if np.max(at[:,i])<=1.e-8:
            columns.append(p);cl.append(c);ng.append(i+1)
        else:
            h=p+unit(u)*at[:,i];k=p+unit(w)*at[:,i]
            for j in range(parts+1):
                t=j/parts
                columns.append((1-t)**2*h+2*(1-t)*t*p+t*t*k)
                cl.append(c if j*2>=parts else coats[i-1]);ng.append(1)
    rings=np.stack(columns,axis=1)
    n,r,_=rings.shape
    t=[];m=[];s=[];rev=0
    for i in range(n-1):
        for j in range(r):
            a=i*r+j;b=i*r+(j+1)%r
            t.extend([(a,b,b+r),(a,b+r,a+r)])
            m.extend([cl[j]]*2);s.extend([ng[j]]*2)
    v=rings.reshape(-1,3)
    # Cap each section by a projected, winding-preserving ear cut. This
    # also handles the concave return at the cooler's recessed land.
    for end in [0,1]:
        z=(n-1)*r*end
        R=rings[-1 if end else 0]
        az=np.cross(R,np.roll(R,-1,axis=0)).sum(axis=0)
        a0=rings[-2 if end else 0]
        a1=rings[-1 if end else 1]
        orient=np.dot(az,(a1-a0).mean(axis=0))
        if end==0:rev=orient<0
        assert (orient<0)==rev,name
        p=np.delete(R,np.argmax(abs(az)),axis=1)
        def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
        turn=np.sign(cross(p,np.roll(p,-1,axis=0)).sum())
        ring=np.arange(r)
        while len(ring)>2:
            old=ring.size
            last=ring[np.arange(old)-1];nxt=np.roll(ring,-1)
            skew=turn*cross(p[ring]-p[last],p[nxt]-p[ring])
            for i in np.argsort(-skew):
                if skew[i]<=1.e-11:raise ValueError('non-simple '+name+' '+str(ring))
                a,j,b=last[i],ring[i],nxt[i]
                sub=p[ring[(ring!=a)&(ring!=j)&(ring!=b)]]
                if len(sub) and ((turn*cross(p[j]-p[a],sub-p[a])>=-1.e-10)&
                    (turn*cross(p[b]-p[j],sub-p[j])>=-1.e-10)&
                    (turn*cross(p[a]-p[b],sub-p[b])>=-1.e-10)).any():continue
                t.append((a+z,j+z,b+z) if end else (b+z,j+z,a+z));m.append(ends[end]);s.append(100+end)
                ring=np.delete(ring,i);break
            if len(ring)>=old:raise ValueError(name)
    return tri_skin(name,v,np.asarray(t)[:,::-1] if rev else t,m,s)

def right(name,track,profile,coats,hand=1,blend=14,rad=1.4,ends=None):
    a=corner(track,blend)
    return loft(name+('_R'if hand>0 else '_L'),[[(x,y*hand,z)for y,z in profile(*q)] for x,*q in a],coats,rad,ends)
