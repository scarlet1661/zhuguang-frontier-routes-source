"""Seat the two internal glazing ribbons under their *actual* pane.
All lengths in cm in the original undistorted ship space. Keep the
aperture clear. After computing setback, keep the inner foot in the
viewing shadow of the exterior flange over the flight eye box.
"""
from dataclasses import replace
import numpy as np
from mullion50 import T,FRAME,GLASS,LOWER,OUT

GAP=.046
def overlay(t,g):
    """Intersections of projected triangles expressed on the ribbon.
    Depth is affine in both; extrema occur on this clipped polygon."""
    try:
        inv=np.linalg.inv(np.column_stack((g[:,:2],np.ones(3))))
    except np.linalg.LinAlgError:return
    v=np.column_stack((t[:,:2],np.ones(3)))@inv
    poly=list(np.eye(3))
    for row in v.T:
        rest=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            d=a@row; e=b@row
            if d>=-1e-10:rest.append(a)
            if (d<0<e or e<0<d):rest.append(a+d/(d-e)*(b-a))
        if not rest:return
        poly=rest
    for a in poly:
        yield a,a@t[:,2]-(a@v)@g[:,2]

def limits(L,G):
    u=(L.p-T)@FRAME.T
    st=(G.xyz-T)@FRAME.T
    mask=(np.abs(u[:,1])>59)&(np.abs(u[:,1])<104)&(u[:,0]<142)&(u[:,0]>-8)
    keep=np.where(mask)[0]
    assert len(keep)==30
    # Do not move the upper and lower lands. Include the transition faces.
    movable=keep[(u[keep,0]>0.)&(u[keep,0]<110.)]
    assert len(movable)==18
    weight=np.zeros((len(u),len(movable)))
    weight[movable]=np.eye(len(movable))
    first=st[:,:,:2].min(1);last=st[:,:,:2].max(1)
    A=[];B=[];side=[];which=[]
    for j in np.where(mask[L.idx].any(1))[0]:
        ids=L.idx[j]
        tri=u[ids]
        for glaze in st[((first<=tri[:,:2].max(0))&(last>=tri[:,:2].min(0))).all(1)]:
            for a,b in overlay(tri,glaze):
                A.append(a@weight[ids]);B.append(b);side.append(np.sign(tri[0,1]));which.append(j)
    return movable,np.array(A),np.array(B),np.array(side),np.array(which)

def retreat(L,G):
    # Least displacement satisfying every half-space. Successive projections
    # with per-constraint residuals solve the convex dual without a solver dependency.
    move,A,B,side,idx=limits(L,G)
    err=B+GAP
    active=np.where(err>0)[0]
    M=A[active];N=err[active];s=np.square(M).sum(1)
    if not np.all(s>1e-12):raise ValueError(('land intrudes',idx[active[s<1e-12]].tolist()))
    R=np.zeros(len(move));dual=np.zeros(len(M))
    for it in range(1000):
        old=R.copy()
        for i,row in enumerate(M):
            d=max(-dual[i],(N[i]-row@R)/s[i])
            R+=row*d;dual[i]+=d
        if max(abs(R-old))<1e-10 and (N-M@R).max()<1e-9:break
    else:raise RuntimeError('ribbon fit did not converge')
    # Mill each station on a straight transverse datum; avoid visible
    # inflections within the 45 mm strip. Keep under 0.02 mm quantisation.
    local=(L.p-T)@FRAME.T
    for i in range(len(move)):
        same=(abs(local[move,0]-local[move[i],0])<.025)&(local[move,1]*local[move[i],1]>0)
        R[same]=np.ceil(R[same].max()*1000.-1e-7)/1000.
    p=L.p.copy()
    p[move]-=np.outer(R,OUT)
    # The centre of the flange is 84 cm off centre, the driver is
    # ~91 cm behind the pane. Recessing parallel to OUT alone takes
    # ~1,200 pixels out of the port view. Follow the actual sight fan.
    # End points span the 18 cm head box and the inclining edge.
    for u in (25,49,71):
        for sgn in (-1,1):
            q=local[move]
            ix=np.where((abs(q[:,0]-u)<1)&(q[:,1]*sgn>59)&(q[:,1]*sgn<104))[0]
            if len(ix)!=3:raise ValueError('new inner ribbon profile')
            across=q[ix,1]*sgn
            if abs(np.ptp(across)-4.5)>.002:raise ValueError('width')
            p[move[ix],1]-=sgn*R[ix]*(.975+.34*(across-across.min()-2.25)/2.25)
    # Six embedded tab triangles on each side used to run through the
    # return of the original roof beam. The new flange already closes this
    # joint from behind. Seat the open end just shy of that return instead.
    u=local[:,0];v=abs(local[:,1])
    root=(v>59)&(v<104)&(u< -6)&(u> -7)
    trim=root[L.idx].any(1)&(u[L.idx].min(1)<-8)
    if root.sum()!=6 or trim.sum()!=12:raise ValueError('upper tab changed')
    p[root]+=.25*FRAME[0]-.14*OUT
    p[root,1]-=.25*np.sign(local[root,1])
    # Keep the authored basis: rotate each changed triangle from its old
    # plane to its new one. No change to unmodified corners or material IDs.
    def perpendicular(x):
        v=np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0])
        return v/np.linalg.norm(v,axis=1)[:,None]
    changed=np.any((L.p!=p)[L.idx],(1,2))&~trim
    a=perpendicular(L.xyz[changed]);b=perpendicular(p[L.idx[changed]])
    ca=(a*b).sum(1)
    if not np.all(ca>.99):raise ValueError(('folded liner',ca.min()))
    axis=np.cross(a,b)[:,None,:]
    normals=L.n.copy()
    normal=normals[changed];tmp=np.cross(axis,normal)
    normals[changed]=normal+tmp+np.cross(axis,tmp)/(1+ca[:,None,None])
    other=replace(L,p=p,n=normals[~trim],idx=L.idx[~trim],mat=L.mat[~trim])
    _,_,diff,sgn,ids=limits(other,G)
    if diff.max()>-.045 or max(R)>2.:raise ValueError(('standoff',diff.max(),R.tolist()))
    data=dict(peakBefore=[round(float(B[side==k].max()),4)for k in [1,-1]],
              minAfter=[round(float(-diff[sgn==k].max()),4)for k in [1,-1]],
              intersections=len(diff),strokes=R.round(4).tolist())
    data['triangles']=int(changed.sum())
    data['moves']=[[a.round(6).tolist(),b.round(6).tolist()]for a,b in zip(L.p,p)if not np.array_equal(a,b)]
    data['trim']=L.xyz[trim].round(6).tolist()
    return other,data

def seat(still):
    old=next(q for q in still if q.name==LOWER)
    liner,data=retreat(old,next(q for q in still if q.name==GLASS))
    return [liner if q is old else q for q in still],data

if __name__=='__main__':
    from cladding import still
    s={o.name:o for o in still()}
    print({k:v for k,v in retreat(s[LOWER],s[GLASS])[1].items()if k not in ('moves','trim')})
