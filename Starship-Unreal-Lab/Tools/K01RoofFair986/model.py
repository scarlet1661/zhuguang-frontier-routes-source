"""Reform the painted ramp on the near roof hatch, leaving the nozzle mouth in place."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01FlushRoof985 import model as previous

base = previous.evidence/"K01FlushRoof985/model"
out = previous.evidence/here.name/"model"
row = json.loads((base/"hatches.json").read_bytes())
src = base/row["fbx"]
assert sha256(src.read_bytes()).hexdigest()==row["sha256"]
raw = previous.io.source.batch_models(src,{row["part"]})[row["part"]]
faces = raw["corners"].reshape(-1,3)
points = (raw["V"]*previous.axis+previous.pivot)[faces]
centre = np.array([397.,282.])
paint_mouth = np.array([25.85,15.65])
outer_lip = np.array([30.25,19.95])
extent = np.array([120.,66.])
shift = np.array([-20.,-26.55])

def radius_at(direction):
    # One tilted ellipse, aligned to the long outboard edge of the door. Its
    # centre is inboard so the long run dies out before the latch or the kerf.
    axis = np.array([direction[0],direction[1]+.0584*direction[0]])/extent
    offset = shift/extent
    aa = axis@axis
    bb = axis@offset
    return (bb+np.sqrt(bb*bb+aa*(1-offset@offset)))/aa

def linear_ease(u):
    # A straight middle run with smoothly rounded ends. Integrating the
    # smoothstep velocity gives zero curvature at the two tangent joins.
    end=.17
    def toe(t):
        t=t/end
        return end*(t**3-.5*t**4)/(1-end)
    if u<end:return toe(u)
    if u>1-end:return 1-toe(1-u)
    return (u-.5*end)/(1-end)

@lru_cache(maxsize=100000)
def height(x,y):
    delta=np.array([x,y])-centre
    distance=np.linalg.norm(delta)
    mouth=previous.crown(x,y)
    if distance<1.e-8:return mouth
    direction=delta/distance
    inner=1./np.linalg.norm(direction/paint_mouth)
    if distance<=inner:return mouth
    outer=radius_at(direction)
    roof=previous.deck(x,y)
    if distance>=outer:return roof
    return mouth+(roof-mouth)*linear_ease((distance-inner)/(outer-inner))

def sheet_height(x,y):
    # At the fixed paint return use its real edge height. Away from that
    # edge keep MAIN985's half-millimetre inset from the surrounding skin.
    r=np.linalg.norm((np.array([x,y])-centre)/outer_lip)
    t=np.clip((r-1.)/.12,0.,1.)
    return height(x,y)-.05*t*t*(3-2*t)

def grad(fn,x,y):
    step=.06
    return np.array([fn(x+step,y)-fn(x-step,y),fn(x,y+step)-fn(x,y-step)])/(2*step)

def profile(surface):
    # Actual mesh section straight from the outermost point of the metal
    # bore towards the deck seam. Filter the hit to the exposed upper skin.
    tri=surface[(surface[:,:,0].min(1)<=397.17)&(surface[:,:,0].max(1)>=397.17)&
                (surface[:,:,1].max(1)>297)&(surface[:,:,1].min(1)<322)&(surface[:,:,2].min(1)>290)]
    aa,bb,cc=tri.transpose(1,0,2);b=bb-aa;c=cc-aa
    denom=b[:,0]*c[:,1]-c[:,0]*b[:,1]
    denom[np.abs(denom)<1e-9]=np.nan
    z=[]
    for y in np.arange(297.9,321.31,.25):
        x=397.17-aa[:,0];v=y-aa[:,1]
        s=(x*c[:,1]-v*c[:,0])/denom;t=(b[:,0]*v-b[:,1]*x)/denom
        good=(s>=-1.e-7)&(t>=-1.e-7)&(s+t<=1.0000001)
        z.append(max((aa[:,2]+s*b[:,2]+t*c[:,2])[good]))
    slopes=np.diff(z)/.25
    return dict(peakDegrees=round(float(np.degrees(np.arctan(-min(slopes)))),2),
                zCm=[round(float(v),3) for v in z])

def contours(domain, xy):
    boundary={}
    for face in domain:
        for a,b in zip(face,np.roll(face,-1)):
            if (b,a) in boundary:del boundary[b,a]
            else:boundary[a,b]=True
    following={a:b for a,b in boundary}
    assert len(following)==len(boundary)
    loops=[]
    while following:
        start=next(iter(following));idx=start;loop=[]
        while True:
            loop.append(idx);idx=following.pop(idx)
            if idx==start:break
        p=xy[loop]
        winding=np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))
        loops.append((winding,loop if winding>0 else loop[::-1]))
    assert sum(w>0 for w,loop in loops)==1
    return [loop for _,loop in sorted(loops,key=lambda item:-item[0])]

def main():
    span=json.loads((base/"fit.json").read_bytes())["sides"]["1"]["doorTrianglesWithLatches"]
    locks=sum(s["triangles"] for name,s in previous.features.items() if name.startswith("starboard") and "latch" in name)
    top=np.arange(len(faces)-span,len(faces)-locks)
    assert np.all(raw["mat"][top]==previous.ivory)
    assert np.max(abs(next(iter(raw["UV"].values())).reshape(-1,3,2)[top]-points[top,:,:2]/70.))<.00001
    # The ring and revised field are both inside this neighbourhood. Keep
    # boundary vertices explicit to prevent introducing T-junctions.
    xy=points[top,:,:2]-centre
    local=top[(xy[:,:,0].max(1)>-144)&(xy[:,:,0].min(1)<104)&
              (xy[:,:,1].max(1)>-98)&(xy[:,:,1].min(1)<42)]
    v,inv=np.unique(points[local,:,:2].reshape(-1,2).round(6),axis=0,return_inverse=True)
    domain=inv.reshape(-1,3).copy()
    edges=v[domain[:,1:]]-v[domain[:,:1]]
    clockwise=edges[:,0,0]*edges[:,1,1]-edges[:,0,1]*edges[:,1,0]<0
    domain[clockwise]=domain[clockwise,::-1]
    loops=contours(domain,v)
    rim_indices=set().union(*map(set,loops))
    # Retire the old Cartesian grid inside the rolled field; locking its
    # diagonals made distant vertices cut across the shallow return.
    retained=[]
    for i,q in enumerate(v):
        d=q-centre;r=np.linalg.norm(d)
        if i in rim_indices or (r>0 and r>=radius_at(d/r)+2.):
            retained.append(i)
    remap={old:new for new,old in enumerate(retained)}
    loops=[[remap[i] for i in loop] for loop in loops]
    seeds=v[retained].tolist()
    angles=np.linspace(0,2*np.pi,96,endpoint=False)
    rays=np.column_stack((np.cos(angles),np.sin(angles)))
    lip_r=1./np.linalg.norm(rays/outer_lip,axis=1)
    edge_r=np.array([radius_at(ray) for ray in rays])
    edges=[]
    for t in (.025,.065,.11,.17,.24,.34,.45,.57,.70,.81,.89,.95,1.):
        start=len(seeds);count=len(rays)
        seeds.extend((centre+rays*(lip_r+t*(edge_r-lip_r))[:,None]).tolist())
        edges.extend((start+i,start+(i+1)%count) for i in range(count))
    verts,_,tris,_,_,regions=delaunay_2d_cdt([Vector(p) for p in seeds],edges,loops,0,1e-5)
    extra=previous.io.Surface();keep=np.ones(len(faces),bool);keep[local]=False
    saved_area=0.
    for ids,owners in zip(tris,regions):
        if owners!=[0]:continue
        p=np.array([list(verts[i]) for i in ids])
        ab,ac=p[1:]-p[0]
        saved_area+=abs(ab[0]*ac[1]-ab[1]*ac[0])*.5
        tri=[]
        for x,y in p:
            n=previous.io.norm(np.r_[-grad(sheet_height,x,y),1.])
            tri.append([x,y,sheet_height(x,y),*n,x/70.,y/70.,x/70.,y/70.])
        extra.add(np.array(tri),previous.ivory)
    edges=points[local,1:,:2]-points[local,:1,:2]
    native_area=abs(edges[:,0,0]*edges[:,1,1]-edges[:,0,1]*edges[:,1,0]).sum()*.5
    assert abs(native_area-saved_area)<.05
    # The surrounding rolled paint belongs to the hull, not to the nozzle.
    # Move only its outer skirt. Keep the bright lip and its axial return.
    r=np.linalg.norm((points[:,:,:2]-centre)/outer_lip,axis=2)
    metal_r=np.linalg.norm((points[:,:,:2]-centre)/paint_mouth,axis=2)
    h=points[:,:,2]-previous.crown(points[:,:,0],points[:,:,1])
    skirt=(r.max(1)<1.0002)&(metal_r.max(1)>1.00001)&(raw["mat"]==previous.ivory)&(h.min(1)>-.02)&(h.max(1)<.90)
    skirt &= np.arange(len(faces))<json.loads((base/"fit.json").read_bytes())["retainedTriangles"]
    assert skirt.sum()>200
    keep[skirt]=False
    normals=raw["N"].reshape(-1,3,3)*[1,-1,1]
    uvs=[uv.reshape(-1,3,2) for uv in raw["UV"].values()]
    def change(x,y):return height(x,y)-previous.crown(x,y)
    for idx in np.flatnonzero(skirt):
        tri=np.column_stack((points[idx],normals[idx],*[uv[idx] for uv in uvs]))
        for corner in tri:
            x,y=corner[:2]
            if np.linalg.norm((corner[:2]-centre)/paint_mouth)>1.:
                corner[2]+=change(x,y)
                corner[3:5]-=corner[5]*grad(change,x,y)
                corner[3:6]=previous.io.norm(corner[3:6])
        extra.add(tri,previous.ivory)
    assert keep[-locks:].all() and (points[~keep,:,1]>0).all()
    previous.write_mesh(keep,extra,src=src,raw=raw,faces=faces,row=row,out=out)
    new=previous.io.source.batch_models(out/row["fbx"],{row["part"]})[row["part"]]
    new_pts=(new["V"]*previous.axis+previous.pivot)[new["corners"].reshape(-1,3)]
    before,after=profile(points),profile(new_pts)
    assert after["peakDegrees"]<before["peakDegrees"],(before["peakDegrees"],after["peakDegrees"])
    report=dict(base=row["sha256"],unchangedTriangles=int(keep.sum()),changedPaintedSkirtTriangles=int(skirt.sum()),
                section=dict(xCm=397.17,yStartCm=297.9,yStepCm=.25,before=before,after=after),
                fixedApertureCentreCm=centre.tolist(),baseOverlay="K01FlushRoof985")
    (out/"fit.json").write_text(json.dumps(report,indent=2))
    print("Outboard section, steepest slope before and after:",before["peakDegrees"],after["peakDegrees"])

if __name__=="__main__":main()
