"""Refit the narrow, folded-back strip at the ivory arch/receiver intersection."""
from pathlib import Path
import json,sys
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01CowlFair881.surface import BODY,prior,ease,project,world,sample,SCALE,RIGHT,UP,DIRECTION
from K01EngineShell872.model.build import divide

BASE='K01CowlFair881'
CASE=HERE.parent.name
OUT=HERE.parents[2]/'Automation/Evidence'/CASE
CENTER=np.array([332.,185.])
RADII=np.array([109.,36.])
SLOPE=.27

def chart(q):
    u,v=np.moveaxis(np.asarray(q),-1,0)
    return np.stack((u,v+SLOPE*(u-CENTER[0])),axis=-1)
def unchart(q):
    u,t=q
    return np.array([u,t-SLOPE*(u-CENTER[0])])
def probe(tree,f,xy):
    return sample(tree,f,*unchart(xy))
def bell(xy):
    return np.linalg.norm((xy-CENTER)/RADII,axis=-1)
phi=np.arange(32)*2*np.pi/32
RIM=CENTER+np.column_stack((np.cos(phi),np.sin(phi)))*RADII
E=np.roll(RIM,-1,axis=0)-RIM
N=np.column_stack((-E[:,1],E[:,0]))/np.linalg.norm(E,axis=1)[:,None]

def build():
    mesh,row,uv=prior.load(BASE,BODY)
    f=np.asarray(mesh.faces);slots=np.asarray(mesh.slots);tree=prior.tree(f)
    ivory=list(row['slotAssets']).index('K01_Ivory')
    # Sample both healthy shores. A Gaussian across and along the old cut
    # fits a rounded transition without propagating the inverted normals.
    origin=CENTER-RADII-[9.,22.];step=2.
    depth=np.empty((148,67))
    for i,j in np.ndindex(depth.shape):
        p,_=probe(tree,f,origin+step*np.array([i,j]))
        depth[i,j]=project(p[:3])[2]
    field=depth
    for axis,length,sigma in ((0,7,4.5),(1,20,13.)):
        offsets=np.arange(-length,length+1)
        weights=np.exp(-.5*(step*offsets/sigma)**2);weights/=weights.sum()
        field=np.apply_along_axis(lambda a: np.convolve(np.pad(a,length,mode='edge'),weights,mode='valid'),axis,field)
    gx,gy=np.gradient(field,step)
    values=np.stack((field,gx,gy),axis=2)
    def vertex(xy):
        p,_=probe(tree,f,xy)
        q=(xy-origin)/step;i,j=np.floor(q).astype(int);u,v=q-[i,j]
        h,du,dt=(1-u)*((1-v)*values[i,j]+v*values[i,j+1])+u*((1-v)*values[i+1,j]+v*values[i+1,j+1])
        old=project(p[:3])[2]
        # Derivatives are in the sheared chart; convert to physical tangent axes.
        normal=prior.unit(DIRECTION-(du+SLOPE*dt)/SCALE*RIGHT+dt/SCALE*UP)
        r=bell(xy);alpha=ease((.985-r)/.29)
        p[:3]=world(*unchart(xy),old+alpha*(h-old))
        p[3:6]=prior.unit((1-alpha)*p[3:6]+alpha*normal)
        return p

    q=project(f[:,:,:3]);xy=chart(q[:,:,:2])
    select=(slots==ivory)&(xy.max(1)>=RIM.min(0)).all(1)&(xy.min(1)<=RIM.max(0)).all(1)&(q[:,:,2].min(1)<38)&(q[:,:,2].max(1)>-32)
    out=prior.io.Surface();out.faces=list(f[~select]);out.slots=list(slots[~select])
    splits=[set(np.linspace(0.,1.,5)) for _ in E];replaced=0
    for i in np.flatnonzero(select):
        rem=f[i];pieces=[]
        for start,n in zip(RIM,N):
            rem,side=divide(rem,(chart(project(rem[:,:3])[:,:2])-start)@n)
            if side is not None:pieces.append(side)
            if rem is None:break
        if rem is None:
            out.add(f[i],ivory);continue
        q=project(rem[:,:3]);points=chart(q[:,:2])
        hit,_=probe(tree,f,points.mean(0))
        if project(hit[:3])[2]-q[:,2].mean()>12.:
            out.add(f[i],ivory);continue
        # Retain a recessed strip of the original triangles under the cut.
        # It follows each original depth layer separately at an occluding edge.
        band=f[i]
        for start,n in zip(CENTER+1.022*(RIM-CENTER),N):
            band,_=divide(band,(chart(project(band[:,:3])[:,:2])-start)@n)
            if band is None:break
        if band is not None:
            for start,n in zip(CENTER+.963*(RIM-CENTER),N):
                band,strip=divide(band,(chart(project(band[:,:3])[:,:2])-start)@n)
                if strip is not None:
                    strip=strip.copy()
                    strip[:,:3]-=.065*DIRECTION
                    out.add(strip,ivory)
                if band is None:break
        replaced+=1
        for p in pieces:out.add(p,ivory)
        for pt in points:
            for k in np.flatnonzero(abs(np.sum((pt-RIM)*N,axis=1))<.002):
                t=np.dot(pt-RIM[k],E[k])/np.dot(E[k],E[k])
                splits[k].add(round(float(np.clip(t,0,1)),6))
    rim=[]
    for k,ts in enumerate(splits):
        for t in sorted(ts):
            p=RIM[k]+t*E[k]
            if t<1 and (not rim or np.linalg.norm(p-rim[-1])>.009):rim.append(p)
    rim=np.array(rim)
    # Tessellate a single oriented sheet with all original perimeter cuts
    # represented, and a submillimetre recessed lap for quantized FBX edges.
    pts=list(rim);edges=[(i,(i+1)%len(rim)) for i in range(len(rim))]
    for i,u in enumerate(np.arange(CENTER[0]-RADII[0]+1,CENTER[0]+RADII[0],3.25)):
        for t in np.arange(142.+(i%2)*1.5,229.,3.):
            xy=np.array([u,t])
            if ((xy-RIM)*N).sum(1).min()>1.4:pts.append(xy)
    verts,_,tri,*_=delaunay_2d_cdt([Vector(p) for p in pts],edges,[],0,.00025)
    coords=np.asarray(verts);rows=[vertex(p) for p in coords]
    for face in tri:
        a,b,c=face
        # For a convex outline the full triangulation stops at the rim.
        P=np.array([rows[a],rows[b],rows[c]])
        if np.dot(np.cross(P[1,:3]-P[0,:3],P[2,:3]-P[0,:3]),DIRECTION)<0:P=P[[0,2,1]]
        out.add(P,ivory)
    prior.io.HERE=HERE;prior.io.ASSET=row['asset'].split('/Meshes/')[0];prior.io.ORIGINS[BODY]=np.array(row['pivotCm'])
    spec=prior.io.register(BODY,out,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps({'parts':{BODY:spec}},indent=2))
    OUT.mkdir(parents=True,exist_ok=True)
    stats=dict(capture1080Crop=[697,588,55,29],source=BASE,removedFacePieces=replaced,newFrontTriangles=len(tri),rimStations=len(rim),triangles=spec['triangles'])
    print(stats,flush=True);(OUT/'repair.json').write_text(json.dumps(stats,indent=2))
if __name__=='__main__':build()

