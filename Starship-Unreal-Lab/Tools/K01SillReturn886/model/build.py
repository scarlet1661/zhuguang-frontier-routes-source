"""Re-form the final length of each sill across its mounting on the nose."""
from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from profile import *
within=14
def blend(t):
    t=np.clip(t,0.,1.);return t*t*(3.-2.*t)
def weld(p):return tuple(np.round(p,3))
def footprint(f,grid,mask):
    old={weld(p) for p in grid[:within].reshape(-1,3)}
    indices=np.flatnonzero(mask)
    members=np.fromiter((any(weld(p) in old for p in t) for t in f[indices,:,:3]),bool,len(indices))
    selected=set(indices[members].tolist())
    # At the two long returns the companion triangle of a quad may only
    # have one visible vertex, at the first retained station.
    for j in [0,12]:
        ends={weld(grid[i,j]) for i in [within-1,within]}
        for idx in tuple(selected):
            tr={weld(p) for p in f[idx,:,:3]}
            if not ends.issubset(tr):continue
            lower=(tr-ends).pop()
            for k in [idx-1,idx+1]:
                pts={weld(p) for p in f[k,:,:3]}
                if lower in pts and weld(grid[within,j]) in pts and len(pts&tr)==2:selected.add(k)
    return selected
def normal(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def vertex(mesh,p,n,uv,expected,slot):
    p=np.array(p);n=np.array(n);uv=np.array(uv)
    cross=np.cross(p[1]-p[0],p[2]-p[0])
    if cross@expected<0:p=p[[0,2,1]];n=n[[0,2,1]];uv=uv[[0,2,1]]
    mesh.add(np.column_stack((p,n,uv,uv)),int(slot))
def build_half(mesh,F,S,grid,carrier,side):
    a=grid[within];speed=(a-grid[within+4])/7.30
    axis=normal(np.array([.42,.74*side,.53]))
    # Station zero and its first derivative come directly from the retained
    # pressing. Vary the end positions across the section to roll the outer
    # corner into the cheek and the inner corner into the glazing rebate.
    width=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
    v=width/width[-1]
    end=49.+6.*np.sin(np.pi*v)-2.*v
    t=np.linspace(0,1,36)
    # Draw the finish boundary back towards the cheek and rebate on either side.
    # The material break follows this continuous arc across the mesh.
    bend=np.sin(np.pi*t)[:,None]**2
    u=(t[:,None]-(.02+.09*(2*v-1)**2)*bend)*end[None,:]
    nominal=a[None,:,:]+u[:,:,None]*speed[None,:,:]
    measured=np.array([[carrier(point,axis) for point in row] for row in nominal],float)
    if not np.isfinite(measured).all():raise ValueError((side,np.argwhere(~np.isfinite(measured)).tolist(),nominal[~np.isfinite(measured)][:3].round(2).tolist()))
    # Fair the contact field along the strip; the last few stations penetrate
    # the existing shell, beyond the visible tangent landing.
    pad=np.pad(measured,((3,3),(0,0)),mode='edge')
    smooth=sum(w*pad[i:i+len(t)] for i,w in enumerate([1,2,3,4,3,2,1]))/16.
    h=np.maximum(smooth,measured-.16)
    w=blend((t[:,None]-.16)/.72)
    lift=(4.05+.62*np.sin(np.pi*v))[None,:]*(1-blend((t[:,None]-.48)/.47))
    h=w*(h+lift)-.55*blend((t[:,None]-.86)/.14)
    h=np.maximum(h,np.where((t[:,None]>.14)&(t[:,None]<.78),measured+1.36,-1000.))*blend(t[:,None]/.16)
    contact=blend((t[:,None]-.84)/.16)
    h=(1-contact)*h+contact*(measured-.55)
    G=nominal+axis*h[:,:,None]
    n=normal(np.cross(np.gradient(G,axis=0),np.gradient(G,width,axis=1)))
    n*=np.where(np.sum(n*axis,axis=2)<0.,-1.,1.)[:,:,None]
    # Match the normal on the upstream side of the shared section. A sub-pixel
    # paint boundary separates the frame finish from the nose return.
    orig={}
    for tri in F[np.isin(S,[7,8])]:
        for p in tri:orig[weld(p[:3])]=p[3:6]
    old=np.array([orig[weld(p)] for p in a])
    mix=blend(t/.22)[:,None,None];n=normal(old[None,:,:]*(1-mix)+n*mix)
    def quad(q,ns,st,expect,mat):
        for ii in ([0,1,2],[0,2,3]):vertex(mesh,np.array(q)[ii],np.array(ns)[ii],np.array(st)[ii],expect,mat)
    for i in range(len(t)-1):
        for j in range(12):
            ids=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            # A coherent finish break across the pressing, flush on the same
            # faces: the ivory nose begins where the flange lays onto the hood.
            mat=(8 if j>=10 else 7) if t[i]<.625 else 0
            q=[G[k,l] for k,l in ids];ns=[n[k,l] for k,l in ids]
            quad(q,ns,[[u[k,l]/70.,width[l]/70.] for k,l in ids],np.mean(ns,0),mat)
        for j in [0,12]:
            other=1 if j==0 else 11
            q0,q1=G[i,j],G[i+1,j]
            b0=nominal[i,j]+axis*(measured[i,j]-.9)
            b1=nominal[i+1,j]+axis*(measured[i+1,j]-.9)
            facing=G[i,j]-G[i,other]
            face=normal(np.cross(q1-q0,b0-q0));face*=1 if face@facing>0 else -1
            quad([q0,q1,b1,b0],[face]*4,np.array([[0,0],[1,0],[1,1],[0,1]])/70,face,(7 if j==0 else 8) if t[i]<.625 else 0)
    return dict(side=side,lengthCm=[round(end.min(),2),round(end.max(),2)],endDepthCm=np.round(h[-1]-measured[-1],3).tolist())
def main():
    mesh,row,uv,F,S=data(); grids=sections(F,S);carrier=receiver(F,S)
    mask=np.isin(S,[7,8]);removed=set()
    for g in grids:removed|=footprint(F,g,mask)
    keep=np.ones(len(F),bool);keep[list(removed)]=False
    mesh.faces=list(F[keep]);mesh.slots=list(S[keep])
    report=[build_half(mesh,F,S,g,carrier,np.sign(g[0,6,1])) for g in grids]
    prior.io.HERE=HERE;prior.io.ORIGINS[KEY]=np.array(row['pivotCm']);prior.io.ASSET=row['asset'].split('/Meshes/')[0]
    item=prior.io.register(KEY,mesh,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps({'parts':{KEY:item}},indent=2))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'construction.json').write_text(json.dumps(dict(original=len(F),removed=len(removed),final=item['triangles'],ends=report),indent=2))
if __name__=='__main__':main()
