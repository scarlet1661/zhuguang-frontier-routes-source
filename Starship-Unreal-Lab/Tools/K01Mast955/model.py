"""Replace both cargo-lift masts in their authored deployed coordinates (UE cm)."""
from pathlib import Path
import hashlib
import json
import sys

import bpy
import numpy as np

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / "Tools"))
from K01Access954 import model as stair

io = stair.io
OUT = LAB / "Automation/Evidence/K01Mast955/model"
X, Y, Z = np.eye(3)
CIRCLE = np.arange(24) * (2*np.pi/24)


def frame(mesh, at, axis, u):
    f = stair.Form(np.array(at), np.array([axis, u, np.cross(axis, u)]))
    f.mesh = mesh
    return f


def boss(mesh, at, radius, half_length, slot):
    f = frame(mesh, at, X, Y)
    land = radius * np.column_stack((np.cos(CIRCLE), np.sin(CIRCLE)))
    edge = min(.24, half_length/3)
    f.loft([-half_length, -half_length+edge, half_length-edge, half_length],
           [land*.91, land, land, land*.91], [slot]*3, round_surface=True)


def mast(mesh, at):
    # Expose the open channel to the outer side; closed webs carry the end pins.
    side=np.sign(at[0])
    f = frame(mesh, at, Z, side*Y)
    def channel(w, h, depth):
        t=1.12
        return np.array([[-w+.55,-h],[-w+t,-h],[-w+t,-h+depth],
                         [w-t,-h+depth],[w-t,-h],[w-.55,-h],[w,-h+.55],
                         [w,h-.55],[w-.55,h],[-w+.55,h],[-w,h-.55],[-w,-h+.55]])
    levels=[(-48,4.45,3.60,.18),(-46,4.85,3.87,.18),(-40,4.85,3.87,.18),
            (-33,4.42,3.80,5.95),(34,4.42,3.80,5.95),(40,4.82,3.87,.18),
            (44,4.82,3.87,.18),(47.7,4.82,2.30,.18)]
    f.loft([p[0] for p in levels],[channel(*p[1:])*[.8,1.25] for p in levels],[0]*(len(levels)-1))
    boss(mesh,at + np.array([0,0,-44.5]),2.65,4.99,1)


def upper_joint(mesh, at):
    # Twin ears carry the transverse pivot across the centre of the outer tube.
    side=np.array([[-9.75,-3.30],[-7.6,-3.95],[-4.,-3.95],[1.4,-2.9],
                   [4.35,-3.45],[7.5,-3.45],[9.5,-1.45],[9.5,1.55],
                   [7.40,3.65],[4.30,3.65],[-4.8,2.90],[-9.75,2.90]])
    for s in (-1,1):
        f=frame(mesh,at,X,Y)
        x=s*5.90
        f.loft([x-.56,x-.38,x+.38,x+.56],[side*.97,side,side,side*.97],[0]*3)
    # Spacer on the mast side; bearing is on the ram side.
    boss(mesh,at+np.array([0,-5.7,-.3]),3.,5.52,0)
    boss(mesh,at+np.array([0,6.,0]),2.28,6.74,1)


def tube(mesh, at, axis, stage):
    u=X
    v=np.cross(axis,u)
    r=5.25-.3*stage
    if stage==7:
        f=frame(mesh,at,axis,u)
        stair.cylinder(f,17.5,r,r,[(-17.5,.77,0),(-17.05,.93,0),(-14.9,.93,1),
                                   (-14.55,.89,1),(16.9,.89,0),(17.5,.82,0)])
        return
    # Smaller stage travels through the mouth at the negative end. Keep a real bore.
    bore=r-.3+.055
    stations=[(-17.50,r-.08),(-17.16,r-.02),(-15.75,r-.02),(-15.48,r-.07),
              (-14.70,r-.07),(-14.44,r-.095),(16.94,r-.095),(17.50,r-.12),
              (17.50,bore+.035),(17.24,bore),(-17.24,bore),(-17.50,bore+.035)]
    angles=np.arange(16)*2*np.pi/16
    radial=np.outer(np.cos(angles),u)+np.outer(np.sin(angles),v)
    rings=[at+axis*t+radial*d for t,d in stations]
    for i,a in enumerate(rings):
        b=rings[(i+1)%len(rings)]
        slot = 1 if i in (0,1,2,3,10,11) else 0
        for j in range(len(a)):
            k=(j+1)%len(a)
            q=np.array([a[j],a[k],b[k],b[j]])
            if i in (1,3,5,9):
                ns=radial[[j,k,k,j]]*(-1 if i==9 else 1)
                uv=q[:,[0,2]]/60
                mesh.add(np.column_stack((q,ns,uv,uv)),slot)
            else:
                io.stern.facet(mesh,q,np.cross(q[1]-q[0],q[2]-q[0]),slot)


def platform_saddle(mesh, at, side):
    # Cast arm broadens where the two attachment pads meet the deck, necks down
    # between attachments and forks into the pin housing at the outside end.
    f=frame(mesh,at,side*X,side*Y)
    plan=[(-29.98,7.4,-3.95,1.85),(-28.6,7.86,-3.95,2.70),(-22.,7.86,-3.95,3.72),
          (-17.8,7.20,-3.55,3.72),(-11.0,5.75,-2.20,3.35),(10.2,5.35,-1.92,3.40),
          (18.2,6.8,-3.1,3.93),(26.8,7.3,-3.85,3.93),(29.98,6.65,-3.22,2.55)]
    profiles=[]
    for t,w,b,h in plan:
        # Leave a throat at the outboard end for the moving rod and its clevis.
        throat=np.interp(t,[10.2,18.2,26.8],[0,1.1,1.69])
        w-=throat
        depth=np.interp(t,[-22,-11,10.2,18.2],[.16,1.20,1.20,.16])
        prof=np.array([[-w+.65,b],[w-.65,b],[w,b+.62],[w,b+1.1],
                       [w-depth,b+1.54],[w-depth,h-1.65],[w,h-1.25],[w,h-.58],
                       [w-.65,h],[-w+.65,h],[-w,h-.58],[-w,h-1.25],
                       [-w+depth,h-1.65],[-w+depth,b+1.54],[-w,b+1.1],[-w,b+.62]])
        prof[:,0]+=side*throat
        profiles.append(prof)
    f.loft([a[0] for a in plan],profiles,[0]*8)
    for offset in [-4.3,4.3]:
        loc=at+np.array([side*-25.0,offset,0])
        pad=frame(mesh,loc,Z,X)
        pad.loft([-7.04,-6.6,-3.5],[stair.section(4.4,2.8,.7),stair.section(4.4,2.8,.7),
                                   stair.section(3.85,2.4,.5)],[0,0])
        ring=frame(mesh,loc,Z,X)
        disc=1.54*np.column_stack((np.cos(CIRCLE),np.sin(CIRCLE)))
        ring.loft([2.25,3.0,3.36],[disc,disc,disc*.93],[1,1])
        head=1.14*np.column_stack((np.cos(CIRCLE[::4]),np.sin(CIRCLE[::4])))
        ring.loft([3.32,3.86],[head,head*.93],[1])


def lower_pin(mesh,at):
    cheek=np.array([[-3.7,-2.4],[-2.5,-3.9],[3.1,-3.9],[4.48,-2.65],[4.48,2.6],
                    [2.4,3.3],[.6,3.75],[-1.85,3.75],[-3.7,1.9]])
    f=frame(mesh,at,X,Y)
    for x in (-3.47,3.47):
        f.loft([x-.7,x-.56,x+.56,x+.7],[cheek*.95,cheek,cheek,cheek*.95],[0]*3)
    boss(mesh,at,1.90,4.47,1)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    OUT.mkdir(exist_ok=True,parents=True)
    io.HERE,io.ASSET=OUT,"/Game/Wayfarer"
    parts=json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]
    rows={}
    stock_files={}
    for side,foot,pin,post,cap,first in [(1,534,537,609,612,615),(-1,540,543,652,655,658)]:
        for n in [foot,pin,post,cap,*range(first,first+24,3)]:
            key=f"part_{n:05d}"
            p=next(x for x in parts if x["id"]==key)
            name=p["fbx"]
            if name not in stock_files:
                path=LAB/"SourceData/FBX"/name
                stock_files[name]=(io.source.batch_models(path,{r["id"] for r in parts if r["fbx"]==name}),
                                   hashlib.sha256(path.read_bytes()).hexdigest())
            source,digest=stock_files[name]
            raw=source[key]
            at=io.ORIGINS[key]
            m=io.Surface()
            if n==post:mast(m,at)
            elif n==cap:upper_joint(m,at)
            elif n==foot:platform_saddle(m,at,side)
            elif n==pin:lower_pin(m,at)
            else:
                vs=np.unique(np.round(raw["V"]*[100,-100,100],5),axis=0)
                axis=np.linalg.eigh(vs.T@vs)[1][:,-1]
                if axis[2]<0:axis=-axis
                assert abs(axis[0])<1e-5
                tube(m,at,axis,(n-first)//3)
            points=np.asarray(m.faces)[:,:,:3].reshape(-1,3)
            lo,hi=points.min(0),points.max(0)
            lower=np.asarray(p["boundsMin"]).copy()
            upper=np.asarray(p["boundsMax"]).copy()
            if n==foot:lower[2]=-162.55
            if n==cap:
                lower[0]=at[0]-6.74
                upper[0]=at[0]+6.74
            assert np.all(lo>=lower-.002) and np.all(hi<=upper+.002),(key,lo,hi,lower)
            if n==foot:
                low=points[points[:,2]<p["boundsMin"][2]-.01]
                assert np.all((abs(low[:,0])<85)&(abs(low[:,0])>75)) and abs(lo[2]+162.5)<.06
            slots=list(raw["slots"])
            slots.append("mat_0034" if slots[0]=="mat_0032" else "mat_0032")
            name=Path(name).stem+"_"+key
            io.ORIGINS[name]=at
            rows[name]=io.register(name,m,{s:stair.hinge.material(int(s[-4:])) for s in slots},
                                   list(raw["UV"]),digest,dict(sourcePivotCm=at.tolist(),
                                   modelBoundsCm=[lo.tolist(),hi.tolist()]))
    (OUT/"manifest.json").write_text(json.dumps({"parts":rows},indent=2),encoding="utf8")
    print("Exported",len(rows),"mast parts",sum(r["triangles"] for r in rows.values()),"triangles")

if __name__=="__main__":
    main()
