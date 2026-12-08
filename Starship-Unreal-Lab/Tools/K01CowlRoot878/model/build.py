"""Turn the exposed hood hem forward into the actual upper tail casing on both sides."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from scene import BASE,BODY,OUT,prior,receiver
from K01EngineShell872.model.build import divide

def ease(u):
    t=np.clip(u,0.,1.)
    return t*t*(3.-2.*t)

def face_key(f):
    return tuple(sorted(tuple(q) for q in np.round(f[:,:3],3)))

def bridge_indices(old,new):
    def possible(f):
        x,y,z=f[:,:,:3].transpose(2,0,1)
        return ((x.min(1)>-1165)&(x.max(1)<-1089)&(abs(y).min(1)>239)&(abs(y).max(1)<318.2)
                &(z.min(1)>186)&(z.max(1)<282))
    original={face_key(t) for t in old[possible(old)]}
    return np.array([i for i in np.flatnonzero(possible(new)) if face_key(new[i]) not in original],int)

class Tail:
    """Interpolated first surface of the receiver, excluding the projecting service bezel."""
    def __init__(self,side):
        tree,_,_=receiver(side)
        self.ys=np.arange(266.,319.,1.)
        self.zs=np.arange(176.,339.,1.)
        values=np.full((len(self.ys),len(self.zs)),np.nan)
        for i,y in enumerate(self.ys):
            for j,z in enumerate(self.zs):
                pt,_,_,_=tree.ray_cast((-1300.,side*y,z),(1.,0.,0.))
                if pt:values[i,j]=pt.x
            valid=np.isfinite(values[i])
            if np.any(valid):
                values[i]=np.interp(self.zs,self.zs[valid],values[i,valid])
        for j in range(len(self.zs)):
            valid=np.isfinite(values[:,j])
            values[:,j]=np.interp(self.ys,self.ys[valid],values[valid,j])
        # Average the tiny triangulation changes, preserving the rake of the wall.
        for axis in (0,1):
            values=np.apply_along_axis(lambda v:np.convolve(np.pad(v,3,mode='reflect',reflect_type='odd'),
                                      np.array([1,4,7,9,7,4,1])/33.,'valid'),axis,values)
        self.field=values
    def sample(self,y,z):
        a=np.clip(y-self.ys[0],0,len(self.ys)-1.00001);b=np.clip(z-self.zs[0],0,len(self.zs)-1.00001)
        i=a.astype(int);j=b.astype(int);u=a-i;v=b-j
        f=self.field
        target=(1-u)*((1-v)*f[i,j]+v*f[i,j+1])+u*((1-v)*f[i+1,j]+v*f[i+1,j+1])
        return target+.18*np.maximum(self.ys[0]-y,0.)

def front_height(y):
    d=315.-y
    return 239.-.394*d+.0040*d*d

def warp(p,side,tail):
    x,y,z=p.T;y=side*y
    d=np.maximum(315.-y,0.)
    level=z-front_height(y)
    lower=ease(-level/12.5)
    root=ease(d/60.)
    # Roll the underside up inside the crown. Contract the entire section
    # against the wall, so its top and bottom taper to the same tangent.
    height=z+4.*root+6.4*lower*root
    back=tail.sample(y,height)
    roll=.94*root+(1.-.94*root)*.68*lower*ease(d/46.)
    oldfront=-1144.-.018*d-.00162*d*d
    aft=x+(back+1.1-oldfront)*roll
    return np.column_stack((aft,side*y,height))

def make():
    original=np.array(prior.load('K01CowlCrown876',BODY)[0].faces)
    mesh,spec,uv=prior.load(BASE,BODY);f=np.asarray(mesh.faces);slots=np.asarray(mesh.slots)
    idx=bridge_indices(original,f);assert 800<=len(idx)<=1000,len(idx)
    select=np.zeros(len(f),bool);select[idx]=True
    out=prior.io.Surface();out.faces=list(f[~select]);out.slots=list(slots[~select])
    stats={}
    for side in (1,-1):
        tail=Tail(side);ids=idx[side*f[idx,:,1].mean(1)>0]
        new=[];materials=[]
        for i in ids:
            # Intermediate stations only on the turning edge. All subdivisions
            # lie on the source face and carry both UV sets through interpolation.
            fragments=[f[i]]
            for level in (-11.,-8.5,-6.,-3.,0.):
                pieces=[]
                for t in fragments:
                    a,b=divide(t,t[:,2]-front_height(side*t[:,1])-level)
                    pieces.extend(q for q in (a,b) if q is not None)
                fragments=pieces
            for poly in fragments:
                for j in range(1,len(poly)-1):
                    tri=poly[[0,j,j+1]]
                    if np.linalg.norm(np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3]))>.008:
                        new.append(tri);materials.append(slots[i])
        triangles=np.array(new);pts=triangles.reshape(-1,10)
        xyz=pts[:,:3].copy()
        jac=np.stack([(warp(xyz+delta,side,tail)-warp(xyz-delta,side,tail))/.10
                      for delta in .05*np.eye(3)],axis=2)
        assert np.linalg.det(jac).min()>.002, "Local section inverted or collapsed"
        pts[:,3:6]=prior.unit(np.linalg.solve(jac.transpose(0,2,1),pts[:,3:6,None])[:,:,0])
        pts[:,:3]=warp(xyz,side,tail)
        # Ease the corner normals into the actual raked receiver at the buried
        # edge. Retain hard folds in the visible hood farther out.
        xx,yy,zz=pts[:,:3].T;station=yy*side
        receiver_x=tail.sample(station,zz)
        dy=tail.sample(station+.5,zz)-tail.sample(station-.5,zz)
        dz=tail.sample(station,zz+.5)-tail.sample(station,zz-.5)
        wall_n=prior.unit(np.column_stack((-np.ones(len(xx)),dy*side,dz)))
        mix=(ease((303.-station)/26.)*ease((13.+xx-receiver_x)/12.))[:,None]
        pts[:,3:6]=prior.unit((1.-mix)*pts[:,3:6]+mix*wall_n)
        for tri,slot in zip(triangles,materials):out.add(tri,slot)
        stats[str(side)]={'affectedTriangles':len(ids),'formedTriangles':len(new)}
    prior.io.HERE=HERE;prior.io.ASSET=spec['asset'].split('/Meshes/')[0];prior.io.ORIGINS[BODY]=np.array(spec['pivotCm'])
    row=prior.io.register(BODY,out,spec['slotAssets'],uv,spec['sha256'],dict(sourcePivotCm=spec['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps({'parts':{BODY:row}},indent=2))
    OUT.mkdir(exist_ok=True,parents=True);(OUT/'forming.json').write_text(json.dumps(stats,indent=2))
    print(stats,flush=True)
if __name__=='__main__':make()
