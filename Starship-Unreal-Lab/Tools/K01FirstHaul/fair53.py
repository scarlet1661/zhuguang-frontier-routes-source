"""ZG-K01-FIRSTHAUL-FAIR-53. Fairs the stern cheek of GASKET-51, hull cm.

    a, b, c = fit(base, fixed, still)    # first three of cladding.press_glass(), 51 and 52 already in

GASKET-51 ruled the cheek straight from the door frame seam to its outer fold. On
the shoulder those rulings fan out, so nearly all of the twist sat in the first two
columns beside the seam (up to 26 degrees a cell: the pleats in the client shot),
and the outer rail turned 48 degrees within one row at z 241 (the hard line across).

Here the seam line, the outer fold, the forward return, the sheet thickness, the
fasteners and the bead stay where they are. Only the skin between seam and fold is
solved again as one thin plate (least bending over the aft projection) that keeps
its bed over everything behind it, and the rail corner gets a real bend radius.
The fold beside the hood and the flat fastening land below it remain.

Replaces SternCheek_R/_L in place in a new `fixed`. Pure: no reading or writing,
nothing modified, cladding not imported. Uses gasket51 from the same tool folder.
"""
import numpy as np
import gasket51 as K

COLS=14           # cells from seam to fold
SOLVE=129         # rows of gasket51.design() that belong to the shoulder; flat land below
BLEND=5           # rows over which the plate runs into the land
BEND=(113,9)      # row where the rail bend starts, rows it takes: about 13 cm radius
RIPPLE=2.5        # cm of seam length smoothed either side
GAP=.22           # least air between the sheet's inner face and whatever is behind

def _behind(base,fixed,still,y,z,x):
    """Nearest surface ahead of the old skin at each (y,z), tighter side; nan = nothing within reach."""
    lo,hi=[-1175,236,200],[-1075,300,300];best=np.full(len(y),np.nan)
    for s in base+fixed+still:
        if s.name.startswith('SternCheek_'):continue
        for e in (1.,-1.):
            t=K._near(K._tri(s,e),lo,hi)
            if not len(t):continue
            p=t[:,:,1:];a=p.min(1);b=p.max(1)
            for i,(q,r) in enumerate(zip(np.column_stack([y,z])+[.0113,.0171],x)):
                m=((b>=q)&(a<=q)).all(1)
                if not m.any():continue
                w=t[m];A,B,C=w[:,0],w[:,1],w[:,2]
                d=(B[:,1]-A[:,1])*(C[:,2]-A[:,2])-(C[:,1]-A[:,1])*(B[:,2]-A[:,2]);k=abs(d)>1e-9
                A,B,C,d=A[k],B[k],C[k],d[k];u,v=q[0]-A[:,1],q[1]-A[:,2]
                g=(u*(C-A)[:,2]-(C-A)[:,1]*v)/d;h=((B-A)[:,1]*v-u*(B-A)[:,2])/d;n=(g>=-1e-9)&(h>=-1e-9)&(g+h<=1+1e-9)
                c=(A[:,0]+g*(B-A)[:,0]+h*(C-A)[:,0])[n];c=c[c>r+.3]
                if len(c):best[i]=np.nanmin([best[i],c.min()])
    return best

def _plate(Y,Z,X,free,limit):
    """Least-bending x over (y,z): cotangent Laplacian squared, clamped where not free, x <= limit."""
    n,m=Y.shape;id=np.arange(n*m).reshape(n,m);p=np.column_stack([Y.ravel(),Z.ravel()])
    a,b,c,d=id[:-1,:-1].ravel(),id[1:,:-1].ravel(),id[1:,1:].ravel(),id[:-1,1:].ravel()
    T=np.concatenate([np.c_[a,b,c],np.c_[a,c,d],np.c_[a,b,d],np.c_[b,c,d]])
    L=np.zeros((n*m,n*m));M=np.zeros(n*m)
    for k in range(3):
        i,j,o=T[:,k],T[:,(k+1)%3],T[:,(k+2)%3];e,f=p[i]-p[o],p[j]-p[o]
        area=abs(e[:,0]*f[:,1]-e[:,1]*f[:,0]);w=.25*np.clip((e*f).sum(1)/np.maximum(area,1e-6),-20,20)
        for r,q,v in ((i,j,-w),(j,i,-w),(i,i,w),(j,j,w)):np.add.at(L,(r,q),v)
        np.add.at(M,i,area/12)
    edge=np.zeros((n,m),bool);edge[0]=edge[:,0]=edge[:,-1]=True      # natural there: no moment on a free rim
    R=(L/np.sqrt(np.maximum(M,1e-6))[:,None])[~edge.ravel()]
    H=R.T@R;x=X.ravel().copy();fr=free.ravel().copy();lim=limit.ravel()
    for _ in range(12):
        x[fr]=np.linalg.solve(H[np.ix_(fr,fr)]+1e-9*np.eye(fr.sum()),-H[np.ix_(fr,~fr)]@x[~fr])
        bad=fr&(x>lim+1e-3)
        if not bad.any():break
        x[bad]=lim[bad];fr&=~bad
    return x.reshape(n,m)

def rails(base):
    """gasket51's own rails. The outer corner gets a bend radius by standing aft, never by
    cutting into the dark return; the seam line loses its ripple, also only aftward."""
    D,aft=K.design(base,[]);D=D.copy();i=np.arange(len(D))
    x=D[:,1,0];t=np.clip(BEND[0]-i,0,None);slope=(x[85]-x[100])/15;flat=x[BEND[0]]
    d=np.minimum(flat+slope*np.where(t<BEND[1],t*t/(2*BEND[1]),t-BEND[1]/2)-x,0)
    w=np.clip((i-40)/55,0,1);d=K._smooth((d*w*w*(3-2*w)*(i<BEND[0]))[:,None],2)[:,0]
    D[:,1,0]+=d;D[:,2,0]+=d
    a=D[:,0];l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a[:,1:],axis=0),axis=1))];q=np.arange(0,l[SOLVE]+6,.25);k=int(RIPPLE/.25)
    v=np.interp(q,l,a[:,0]);v=K._smooth(np.array([v[max(0,m-k):m+k+1].min() for m in range(len(v))])[:,None],k)[:,0]
    w=np.clip(np.minimum((i-12)/20,(SOLVE+6-i)/12),0,1);D[:,0,0]+=np.minimum(np.interp(l,q,v)-a[:,0],0)*w*w*(3-2*w)
    return D

def surface(base,fixed,still):
    """Outer skin rows G[station][0..COLS+9] and its normals, starboard handed."""
    D=rails(base);n=SOLVE;s=np.linspace(0,1,COLS+1)
    F=D[:,0,None]+(D[:,1]-D[:,0])[:,None]*s[None,:,None]
    Y,Z,X=F[:n,:,1],F[:n,:,2],F[:n,:,0]
    b=_behind(base,fixed,still,Y.ravel(),Z.ravel(),X.ravel()).reshape(Y.shape)
    du,dv=np.gradient(F[:n],axis=0),np.gradient(F[:n],axis=1);N=np.cross(du,dv);N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9)
    lim=np.where(np.isfinite(b),b-(K.SHEET+GAP)/np.clip(abs(N[...,0]),.45,1),1e6)
    free=np.ones(Y.shape,bool);free[:,[0,-1]]=False;free[[0]]=False;free[-BLEND:]=False
    x=_plate(Y,Z,X,free,np.maximum(lim,X.min()-9));F=F.copy();F[:n,:,0]=x
    G=[]
    for row,(a,f,t) in zip(F,D):
        q=np.r_[0,np.cumsum(np.linalg.norm(np.diff(row,axis=0),axis=1))];e1=t-f;l1=np.linalg.norm(e1);l0=q[-1]
        r=min(1.8,.5*l0,.45*l1);at=lambda v:np.array([np.interp(v,q,row[:,k]) for k in range(3)])
        u=np.linspace(0,l0-r,COLS+1);flat=np.column_stack([np.interp(u,q,row[:,k]) for k in range(3)])
        p=flat[-1];g=f+e1/l1*r;v=np.linspace(0,1,6)[1:,None];arc=(1-v)**2*p+2*v*(1-v)*f+v**2*g
        G.append(np.vstack([flat,arc,g+(t-g)*np.linspace(0,1,4)[1:,None]]))
    G=np.array(G);return G,K._normals(G)

def _keep(G,N,tol=.012,turn=2.2):
    """Stations actually needed: straight runs lose their 1.2 cm slicing."""
    keep=[0];i=0
    while i<len(G)-1:
        j=i+1
        while j+1<len(G):
            k=np.arange(i+1,j+1);w=((k-i)/(j+1-i))[:,None,None]
            if abs(G[i]*(1-w)+G[j+1]*w-G[k]).max()>tol or np.degrees(np.arccos(np.clip((N[i]*N[j+1]).sum(1),-1,1))).max()>turn or np.linalg.norm(G[j+1]-G[i],axis=1).max()>14:break
            j+=1
        keep.append(j);i=j
    return np.array(keep)

def sheet(G,N):
    """Closed 0.8 pressed sheet with the rolled seam edge of gasket51."""
    I=G-N*K.SHEET;c=COLS
    for i in range(len(G)):                          # inside of a fold tighter than the sheet: one sharp corner
        d=np.diff(G[i,c-2:],axis=0)
        if (np.einsum('ij,ij->i',np.diff(I[i,c-2:],axis=0),d)<=.02*(d**2).sum(1)).any():I[i,c:c+6]=I[i,c:c+6].mean(0)
    g=K._Out();e=G[:,1]-G[:,0];l=np.linalg.norm(e,axis=1,keepdims=True);e/=l;roll=np.minimum(.32,.6*l)
    O=G.copy();O[:,0]=G[:,0]+e*roll;lip=G[:,0]-N[:,0]*.32
    g.grid(O,N,'primer');g.grid(I,-N,'deep')
    mid=N[:,0]-e;mid/=np.linalg.norm(mid,axis=1,keepdims=True)
    g.grid(np.stack([O[:,0],lip],1),np.stack([N[:,0],mid],1),'primer')
    g.grid(np.stack([lip,I[:,0]],1),np.stack([-e,-e],1),'primer')
    k=G[:,-1]-G[:,-2];k/=np.linalg.norm(k,axis=1,keepdims=True)
    g.grid(np.stack([G[:,-1],I[:,-1]],1),np.stack([k,k],1),'primer')
    for i,o in ((0,G[0]-G[1]),(-1,G[-1]-G[-2])):
        C=[(O[i,0],I[i,0],lip[i])]
        for j in range(G.shape[1]-1):C+=[(O[i,j],O[i,j+1],I[i,j+1]),(O[i,j],I[i,j+1],I[i,j])]
        C=np.array(C);f=np.cross(C[:,1]-C[:,0],C[:,2]-C[:,0])
        if np.sum(f@o.mean(0))<0:C=C[:,::-1]
        for t in C:K._one(g,t,'primer')
    return g

def heads(g,G,N):
    """The same quarter-turns as gasket51, seated on the skin."""
    c=COLS+1
    for y,z in K.FASTENERS:
        F=G[:,:c].reshape(-1,3);i=np.argmin(np.hypot(F[:,1]-y,F[:,2]-z));n=N[:,:c].reshape(-1,3)[i]
        p=F[i]+np.array([0,y-F[i,1],z-F[i,2]]);p[0]-=(n[1]*(y-F[i,1])+n[2]*(z-F[i,2]))/n[0]
        g.head(p,n,'rim',1.75,.16);g.head(p,n,'rail',1.12,.34)
    for s,z in K.FLANK:
        i=np.argmin(abs(G[:,-1,2]-z));a,b=G[i,-4],G[i,-1];p=a+(b-a)*s;n=N[i,-2]
        g.head(p,n,'rim',1.75,.16);g.head(p,n,'rail',1.12,.34)

def fit(base,fixed,still):
    at=[i for i,s in enumerate(fixed) if s.name in ('SternCheek_R','SternCheek_L')]
    if len(at)!=2 or not any(s.name=='SternReturn_R' for s in fixed):raise ValueError('needs GASKET-51 and SILL-52')
    if any(len(fixed[i].idx)!=24738 for i in at):raise ValueError('cheek changed or already faired, resurvey')
    G,N=surface(base,fixed,still);k=_keep(G,N);g=sheet(G[k],N[k]);heads(g,G,N)
    new=list(fixed)
    for i in at:new[i]=g.skin(fixed[i].name,1. if fixed[i].name.endswith('R') else -1.)
    return list(base),new,list(still)