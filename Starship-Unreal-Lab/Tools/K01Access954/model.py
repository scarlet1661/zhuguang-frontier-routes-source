"""Profile the exposed components of both K-01 stair flights within their swept boxes."""
from pathlib import Path
import hashlib
import json
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB/"Tools"))
from K01Access953 import model as hinge

io = hinge.io
OUT = LAB/"Automation/Evidence/K01Access954/model"
GROUPS = {
    "stringer": (328,348,409,429),
    "grip": (345,365,426,446,474),
    "upright": (332,339,352,359,413,420,433,440,477,480),
    "insert": (297,304,311,318,325,378,385,392,399,406),
    "shoe": (368,371),
    "knee": (449,452),
    "ram": (455,458,461,464,467,470),
    "drawer": (284,287),
    "grip_gate": (547,550),
    "gate_upright": (553,556),
    "sleeve": (560,563,566,569,572,575),
}

def section(width,height,cut):
    w,h = width,height
    return np.array([[-w+cut,-h],[w-cut,-h],[w,-h+cut],[w,h-cut],
                     [w-cut,h],[-w+cut,h],[-w,h-cut],[-w,-h+cut]])

def frame(v,group):
    _, vec = np.linalg.eigh(v.T @ v)
    axis = vec[:,-1]
    if group=="shoe":
        axis=np.array([0.,0.,1.])
    if axis[np.argmax(abs(axis))]<0:
        axis=-axis
    u=np.array([0.,1.,0.]) if abs(axis[1])<.5 else np.array([-1.,0.,0.])
    if group=="shoe":u=np.array([1.,0.,0.])
    v_axis=np.cross(axis,u)
    basis=np.array([axis,u,v_axis])
    assert np.allclose(basis @ basis.T,np.eye(3),atol=1e-5)
    return basis,np.max(abs(v@basis.T),axis=0)

class Form:
    def __init__(self, origin, basis):
        self.origin=origin
        self.basis=basis
        self.mesh=io.Surface()

    def loft(self,stations,profiles,bands,round_surface=False):
        rings=[]
        for s,xy in zip(stations,profiles,strict=True):
            local=np.column_stack((np.full(len(xy),s),xy))
            rings.append(local @ self.basis+self.origin)
        for a,b,slot in zip(rings[:-1],rings[1:],bands,strict=True):
            edge=np.roll(a,-1,axis=0)-a
            faces=np.cross(edge,b-a)
            faces/=np.maximum(np.linalg.norm(faces,axis=1)[:,None],1e-10)
            normals=faces+np.roll(faces,1,axis=0)
            normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-10)
            for j in range(len(a)):
                k=(j+1)%len(a)
                q=np.array([a[j],a[k],b[k],b[j]])
                if round_surface:
                    uv=q[:,[0,2]]/60
                    self.mesh.add(np.column_stack([q,normals[[j,k,k,j]],uv,uv]),slot)
                else:
                    io.stern.facet(self.mesh,q,faces[j],slot)
        for r,profile,sign,slot in [(rings[0],profiles[0],-1,bands[0]),
                                     (rings[-1],profiles[-1],1,bands[-1])]:
            for tri in tessellate_polygon([[Vector(tuple(p)) for p in profile]]):
                io.stern.facet(self.mesh,r[list(tri)],self.basis[0]*sign,slot)

def cylinder(form,L,W,H,design):
    angle=np.linspace(0,2*np.pi,32,endpoint=False)
    oval=np.column_stack([W*np.cos(angle),H*np.sin(angle)])
    form.loft([s for s,_,_ in design],[r*oval for _,r,_ in design],
              [slot for _,_,slot in design[:-1]],round_surface=True)

def sleeve(form,L,R,stage):
    # Three moving members share one centreline. The first two are bored through,
    # including their collars, so the next stage has a real opening to slide into.
    inner=[4.41,3.61,0.][stage]
    if not inner:
        cylinder(form,L,R,R,[(-L,.88,0),(-L+.55,.96,0),(L-1.,.96,0),(L,.85,0)])
        return
    section=[(-L,R*.94),(-L+.48,R*.985),(-L+5.,R*.985),(-L+5.5,R*.948),
             (L-6.,R*.948),(L-5.4,R*.99),(L-.55,R*.99),(L,R*.95),
             (L,inner+.13),(L-.31,inner),(-L+.31,inner),(-L,inner+.13)]
    angle=np.arange(32)*2*np.pi/32
    radial=np.column_stack((np.zeros(32),np.cos(angle),np.sin(angle))) @ form.basis
    rings=[form.origin+h*form.basis[0]+r*radial for h,r in section]
    for i,a in enumerate(rings):
        b=rings[(i+1)%len(rings)]
        for j in range(32):
            k=(j+1)%32
            q=np.array([a[j],a[k],b[k],b[j]])
            n=np.cross(q[1]-q[0],q[2]-q[0])
            if i in (1,3,5,9):
                norms=radial[[j,k,k,j]]*(1 if i!=9 else -1)
                uv=q[:,[0,2]]/60
                form.mesh.add(np.column_stack([q,norms,uv,uv]),0)
            else:
                io.stern.facet(form.mesh,q,n,1 if i in (4,6,7,8) else 0)

def shape(form,kind,n,L,W,H):
    if kind in ("stringer","drawer"):
        # A continuous solid web with folded upper/lower flanges and solid end bosses.
        def web(depth):
            a,b=W,H
            y=.64*b
            half=np.array([[a-.42,-b],[a,-b+.42],[a,-y],[a-depth,-y+.53],
                           [a-depth,y-.53],[a,y],[a,b-.42],[a-.42,b]])
            return np.vstack((half,half[::-1]*[-1,1]))
        stations=[-L,-L+.55,-L+12,-L+18,L-18,L-12,L-.55,L]
        relief=[.08,.08,.08,W*.57,W*.57,.08,.08,.08]
        profiles=[web(d)*(.94 if i in (0,7) else 1) for i,d in enumerate(relief)]
        form.loft(stations,profiles,[0]*7)
    elif kind in ("grip","grip_gate"):
        # Constant rounded gripping section, with metal terminals and a recessed grip sleeve.
        length=L-8
        design=[(-L,.76,0),(-L+.6,.94,0),(-L+1.2,.99,0),(-length,.99,0),
                (-length+.5,.87,1),(-length+1,.94,1),(length-1,.94,1),
                (length-.5,.87,0),(length,.99,0),(L-1.2,.99,0),(L-.6,.94,0),(L,.76,0)]
        cylinder(form,L,W,H,design)
    elif kind in ("upright","gate_upright"):
        # Swaged tube with a wide knuckle at the bottom and a saddle under the grip.
        design=[(-L,.96,1),(-L+.35,1,1),(-L+5.9,1,1),(-L+6.4,.91,1),
                (-L+7.2,.91,0),(-L+8.2,.78,0),(L-4.8,.78,0),
                (L-3.8,.90,0),(L-.45,.90,0),(L,.77,0)]
        cylinder(form,L,W,H,design)
    elif kind=="sleeve":
        sleeve(form,L,W,((n-560)//3)%3)
    elif kind=="ram":
        size=(n-455)//3%3
        long_radius=[.94,.91,.86][size]
        design=[(-L,.79,0),(-L+.42,long_radius,0),(L-2.0,long_radius,0),
                (L-1.65,.98,1),(L-.40,.98,1),(L,.84,0)]
        cylinder(form,L,W,H,design)
    elif kind=="insert":
        # Formed anti-slip strip with shallow transverse drains and unbroken amber top lands.
        stations=[-L,-L+1.4]
        levels=[(.46,-.22),(.98,H)]
        for mid in np.arange(-42.,43.,14.):
            stations.extend([mid-1.05,mid-.62,mid+.62,mid+1.05])
            levels.extend([(.98,H),(.98,.02),(.98,.02),(.98,H)])
        stations.extend([L-1.4,L]);levels.extend([(.98,H),(.46,-.22)])
        profiles=[]
        for width,top in levels:
            w=W*width
            profiles.append(np.array([[-w+.14,-H],[w-.14,-H],[w,-H+.09],
                                      [w,top-.07],[w-.13,top],[-w+.13,top],
                                      [-w,top-.07],[-w,-H+.09]]))
        form.loft(stations,profiles,[0]*(len(stations)-1))
    elif kind=="shoe":
        design=[(-L,1,.97),(-L+.5,1,1),(-L+1.55,.99,1),(-L+1.85,.93,.94),
                (-L+2.25,.95,.96),(L-1.1,.74,.82),(L,.62,.74)]
        form.loft([s for s,_,_ in design],
                  [section(W*a,H*b,1.8) for _,a,b in design],[1,1,1,0,0,0])
    elif kind=="knee":
        # Forged link: broad centres around the two pin seats, necked between them.
        steps=[(-L,.51),(-L+1.3,.82),(-L+3.8,1),(-L+5.8,1),
               (-L+9,.76),(L-9,.76),(L-5.8,1),(L-3.8,1),(L-1.3,.82),(L,.51)]
        form.loft([s for s,_ in steps],[section(W*.98,H*r,.65) for _,r in steps],[0]*9)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    OUT.mkdir(parents=True,exist_ok=True)
    io.HERE=OUT
    io.ASSET="/Game/Wayfarer"
    base=LAB/"Automation/Evidence/K01Access953/model"
    previous=json.loads((base/"manifest.json").read_bytes())["parts"]
    ids={n:k for k,nums in GROUPS.items() for n in nums}
    index={p["id"]:p["fbx"] for p in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    keys={f"part_{n:05d}" for n in ids}
    stock={};hashes={}
    for name in {index[k] for k in keys}:
        source=LAB/"SourceData/FBX"/name
        hashes[name]=hashlib.sha256(source.read_bytes()).hexdigest()
        stock.update(io.source.batch_models(source,{k for k in keys if index[k]==name}))
    rows={}
    for n,kind in ids.items():
        key=f"part_{n:05d}"
        asset=Path(index[key]).stem+"_"+key
        origin=io.ORIGINS[key]
        raw=stock[key]
        vertices=np.unique(np.round(raw["V"]*[100,-100,100],5),axis=0)
        assert len(vertices)==8
        basis,half=frame(vertices,kind)
        assert np.allclose(np.abs(vertices@basis.T),half,atol=.002),(key,basis,half)
        form=Form(origin,basis)
        shape(form,kind,n,*half)
        vs=np.asarray(form.mesh.faces)[:,:,:3].reshape(-1,3)
        surplus=(np.abs((vs-origin)@basis.T)-half).max()
        assert surplus<.003,(n,surplus)
        slots=list(raw["slots"])
        if kind in ("upright","grip","gate_upright","grip_gate","ram","shoe") or (kind=="sleeve" and n not in (566,575)):
            slots.append("mat_0034" if slots[0]=="mat_0032" else "mat_0032")
        original_hash=hashes[index[key]]
        if n in (409,429):
            # Carry every MAIN953 journal triangle and its material directly from the selected FBX.
            r=previous[asset]
            src=io.source.batch_models(base/r["fbx"],{asset})[asset]
            old=io.read_surface(src,100,origin)
            points=np.asarray(old.faces)[:,:,:3]-origin
            stock_verts={tuple(v) for v in vertices.round(2)}
            saved=[i for i,tri in enumerate(points) if not all(tuple(v) in stock_verts for v in tri.round(2))]
            assert len(saved)==r["triangles"]-12
            form.mesh.faces.extend(old.faces[i] for i in saved)
            form.mesh.slots.extend(old.slots[i] for i in saved)
            slots=r["slots"]
        if asset in previous:original_hash=previous[asset]["sha256"]
        mats={s:hinge.material(int(s[-4:])) for s in slots}
        io.ORIGINS[asset]=origin
        data=io.register(asset,form.mesh,mats,list(raw["UV"]),original_hash,
                         {"family":kind,"positiveEnvelopeErrorCm":round(max(float(surplus),0.),6)})
        data["sourcePivotCm"]=origin.tolist()
        rows[asset]=data
    (OUT/"manifest.json").write_text(json.dumps({"parts":rows},indent=2),encoding="utf-8")
    print("Exported",len(rows),"parts",sum(r["triangles"] for r in rows.values()),"triangles")

if __name__=="__main__":
    main()
