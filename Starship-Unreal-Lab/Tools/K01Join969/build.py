"""Roll the rail end and give the adjacent frame a single, non-crossing lower edge."""
import hashlib,json,sys
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_mesh import data,row,k,ev,here,islands
from build_mesh import bands,smooth,skin_table,io
from mathutils.bvhtree import BVHTree

out=ev/here.name
cut=-278.5
stations=np.r_[cut,np.arange(-277.,-188.,2.),-186.,-184.,-183.,-182.4,-182.,-181.75,-181.6]

def edges_at(tris,x):
    for tri in tris[(tris[:,:,0].min(1)<x)&(tris[:,:,0].max(1)>x)]:
        p=[]
        for a,b in zip(tri,np.roll(tri,-1,axis=0)):
            if (a[0]-x)*(b[0]-x)<0:
                p.append(a+(b-a)*((x-a[0])/(b[0]-a[0])))
        if len(p)==2:yield np.array(p)

def tree(surf):
    tri=np.asarray(surf.faces)[:,:,:3]
    return BVHTree.FromPolygons(tri.reshape(-1,3).tolist(),np.arange(len(tri)*3).reshape(-1,3).tolist(),all_triangles=True)

def main():
    assert hashlib.sha256(Path(row["fbx"]).read_bytes()).hexdigest()==row["sha256"]
    raw,t,slots,cc=data(row["fbx"])
    source=io.read_surface(raw,100,np.array(row["pivotCm"]))
    fs=np.array(source.faces);t=fs[:,:,:3];cc=islands(t);slots=np.asarray(source.slots)
    frame,rail,wall=1311,1315,1281
    sizes=[(cc==v).sum() for v in (frame,rail,wall)]
    assert np.max(abs(np.array(sizes)-[6113,3110,9374]))<=1,sizes
    edges=list(edges_at(fs[cc==rail],cut))
    profile=np.concatenate(edges)
    ymin,zmin=profile[:,1:3].min(0);ymax,zmax=profile[:,1:3].max(0)
    xx,yy=skin_table(t[cc==wall])
    # Continue the original transverse profile, maintaining a broad end face
    # outside the backing skin instead of running two tips through it.
    def form(p,x):
        y,z=p[:,1],p[:,2];u=(y-ymin)/(ymax-ymin);v=(z-zmin)/(zmax-zmin)
        blend=smooth(cut,-214.,x)
        base=np.interp(x,xx,yy);dy=y-np.interp(cut,xx,yy)
        yout=base+dy*(1-blend)+(-2.2+8.6*u)*blend
        zout=z*(1-blend)+(-13.1+16.4*v)*blend
        # Round the exposed end in plan and in profile; its exposed face
        # retains height down to the bearing surface. Both ends of the bevel
        # are tangent to the side and end respectively.
        roll=np.clip((x+184.)/2.4,0.,1.)
        bevel=1-np.sqrt(np.maximum(0.,1-roll**2))
        yout-=2.1*bevel*u
        zout-=1.8*bevel*(2*v-1)
        xout=np.full(len(p),x)-smooth(-199.,-182.,x)*(2.9*(2*v-1)**4+2*(1-u)**3)
        return np.column_stack((xout,yout,zout))
    # Cut the front frame on a ruled surface and form its return from that
    # exact edge. Moving the old underside up also bent the inspection cover.
    grid=np.r_[np.arange(-317.45,-272.,4.),-270.45]
    heights=-14.+40.*smooth(grid[0],grid[-1],grid)
    def limit(x):return np.interp(x,grid,heights)
    def toe(x):
        top=zmax+(3.3-zmax)*smooth(cut,-214.,x)
        return np.minimum(limit(x),top+.95+9.*smooth(-198.,-165.,x))
    new=io.Surface(); railCheck=io.Surface();frameCheck=io.Surface()
    hems=[]
    def add(f,s,cap=None):
        new.add(f,s)
        if cap is not None and f[:,0].min()>-263.:cap.add(f,s)
    for f,s,l in zip(fs,slots,cc):
        if l==rail and f[:,0].max()>cut:
            for a in bands([f],lambda p:p[:,0],[cut]):
                if a[:,0].mean()<cut:new.add(a,s)
            continue
        if l!=frame or f[:,0].max()<=grid[0] or f[:,2].min()>26.001:
            new.add(f,s);continue
        for a in bands([f],lambda p:p[:,0],grid):
            delta=a[:,2]-limit(a[:,0])
            if delta.min()>=0:
                add(a,s,frameCheck);continue
            if delta.max()<=0:continue
            kept=[];edge=[]
            for i,pt in enumerate(a):
                j=i-1
                if delta[i]*delta[j]<0:
                    v=a[j]+(pt-a[j])*(delta[j]/(delta[j]-delta[i]))
                    kept.append(v);edge.append(v)
                if delta[i]>=0:kept.append(pt)
                if delta[i]==0:edge.append(pt)
            add(np.array(kept),s,frameCheck)
            if len(edge)==2:hems.append((np.array(edge),s))
    boundary=[]
    for e,s in hems:
        x=e[:,0];h=e[:,2];z=toe(x);r=np.minimum(1.3,np.maximum(0.,h-z)*.32)
        n=e[:,3:6].copy();n[:,2]=0
        magnitude=np.linalg.norm(n,axis=1);n[magnitude<1.e-8]=[0,1.,0];n=io.norm(n)
        last=e
        for deg in (0,18,36,54,72,90):
            th=np.deg2rad(deg);b=e.copy()
            b[:,2]=z+r*(1-np.sin(th));b[:,1]-=r*(1-np.cos(th))
            b[:,3:6]=io.norm(n*np.cos(th)+np.array([0.,0.,-1.])*np.sin(th))
            q=np.stack((last[0],last[1],b[1],b[0]))
            if np.dot(np.cross(q[1,:3]-q[0,:3],q[2,:3]-q[0,:3]),q[:,3:6].sum(0))<0:q=q[::-1]
            add(q,s,frameCheck);last=b
        boundary.append(last)
    # This open-backed pressing seats on the solid carrier skin. Extend the
    # bottom flange from the outermost rim to a short buried edge. The
    # original inboard walls have partial open boundaries.
    ee=np.array(boundary);xs=np.unique(ee[:,:,0].round(4))
    for a,b in zip(xs,xs[1:]):
        x=(a+b)*.5
        seg=ee[(ee[:,:,0].min(1)<x)&(ee[:,:,0].max(1)>x)]
        if not len(seg):continue
        dx=seg[:,1,0]-seg[:,0,0]
        def at(v):return seg[:,0]+(seg[:,1]-seg[:,0])*((v-seg[:,0,0])/dx)[:,None]
        i=at(x)[:,1].argmax();left,right=at(a)[i],at(b)[i]
        inward=np.stack((left,right))
        inward[:,1]=np.minimum(inward[:,1]-.25,np.interp(inward[:,0],xx,yy)-2.2)
        q=np.stack((left,right,inward[1],inward[0]));q[:,3:6]=[0,0,-1]
        add(q,3,frameCheck)
    cap=[]
    for tri,s in zip(fs[cc==rail],slots[cc==rail]):
        for edge in edges_at(tri[None,:,:],cut):
            rings=[]
            for x in stations:
                a=edge.copy();a[:,:3]=form(edge,x);rings.append(a)
            # Transport the cross-section normals along the loft. The profile
            # and UVs start exactly on the cut edge of the installed mesh.
            for i,(x,a) in enumerate(zip(stations,rings)):
                if i==0:continue
                tang=form(edge,x+.002)-form(edge,x-.002)
                dy=form(edge+np.eye(edge.shape[1])[1]*.001,x)-form(edge-np.eye(edge.shape[1])[1]*.001,x)
                dz=form(edge+np.eye(edge.shape[1])[2]*.001,x)-form(edge-np.eye(edge.shape[1])[2]*.001,x)
                jac=np.stack((tang/.004,dy/.002,dz/.002),axis=2)
                base_norm=edge[:,3:6].copy()
                base_norm[:,0]=-base_norm[:,1]*(np.interp(cut+.05,xx,yy)-np.interp(cut-.05,xx,yy))/.1
                a[:,3:6]=io.norm(np.linalg.solve(jac.transpose(0,2,1),base_norm[:,:,None])[:,:,0])
            for a,b in zip(rings,rings[1:]):
                q=np.asarray([a[0],a[1],b[1],b[0]])
                if np.dot(np.cross(q[1,:3]-q[0,:3],q[2,:3]-q[0,:3]),q[:,3:6].sum(0))<0:q=q[::-1]
                add(q,s,railCheck)
            cap.append(rings[-1])
    # Fan from an interior point of this single convex section. Average the
    # planar end normal with its perimeter normals to continue the small roll.
    middle=np.vstack(cap).mean(0);middle[3:6]=[1,0,0]
    for e in cap:
        q=np.stack((middle,*e));q[1:,3:6]=io.norm(q[1:,3:6]*.22+[1,0,0])
        if np.cross(q[1,:3]-q[0,:3],q[2,:3]-q[0,:3])[0]<0:q=q[[0,2,1]]
        add(q,6,railCheck)
    pairs=tree(railCheck).overlap(tree(frameCheck))
    assert not pairs,("rail/frame overlap",len(pairs))
    io.HERE=out/"model";io.HERE.mkdir(parents=True,exist_ok=True)
    io.ASSET=row["asset"].split("/Meshes/")[0];io.ORIGINS[k]=np.array(row["pivotCm"])
    built=io.register(k,new,row["slotAssets"],list(raw["UV"]),row["sha256"],dict(railFrameIntersections=len(pairs),checkedForwardOfX=-263.))
    (io.HERE/"manifest.json").write_text(json.dumps({"parts":{k:built}},indent=2))
if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True);main()
