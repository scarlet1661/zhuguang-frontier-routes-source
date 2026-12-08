"""Fixed platform forks and travelling stair journals, in deployed ship cm."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB / "Tools"))
from K01Nozzle832.model import build as io

OUT = LAB / "Automation/Evidence/K01Access953/model"
OUT.mkdir(parents=True, exist_ok=True)
landing_tread = "/Game/K01HullSkin947/MI_LandingTread"
material = lambda n: f"/Game/Wayfarer/Materials/Instances/MI_mat_{n:04d}"
facet = io.stern.facet
CIRCLE = np.arange(32)*2*np.pi/32


def hull(points):
    # Convex support contour for the complete travelling pivot, in ship XZ.
    pts=sorted(set(map(tuple,points)))
    def half(sequence):
        chain=[]
        for p in sequence:
            while len(chain)>=2:
                a,b=chain[-2:]
                if (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>1e-7:break
                chain.pop()
            chain.append(p)
        return chain
    return np.array(half(pts)[:-1]+half(pts[::-1])[:-1])


def fixed_fork(mesh,y,side):
    # The original upper hinge moves 12 cm longitudinally while it swings.
    # Keep the two load-bearing cheeks fixed to the platform. Their guides
    # carry a journal with an exterior washer throughout the original travel.
    angles=np.arange(32)*2*np.pi/32
    circle=np.column_stack([np.cos(angles),np.sin(angles)])
    path=[]
    for t in np.linspace(0,1,25):
        u=np.clip((t-.65)/.35,0,1);u=u*u*(3-2*u)
        path.append([100+12*np.sin(np.pi*t),-11+11*u+2*np.sin(np.pi*t)])
    cloud=np.array(path)[:,None,:]
    hole=hull((cloud+3.32*circle).reshape(-1,2))
    outer=hull([*(cloud+6.3*circle).reshape(-1,2),(72,-2.8),(72,-5.9),(74,-7.0)])
    # Near the drawer crossmember keep a slim top web until its forward edge.
    # The envelope is concave underneath. Clip only the tail below the beam.
    outer=list(outer)
    idx=next(i for i,(x,z) in enumerate(outer) if x<76 and z < -6.5)
    outer.insert(idx+1,np.array([89.8,-7.0]))
    outer=np.array(outer)
    outer_lip=io.stern.inset(outer,.32)
    for u,v in [(6,8.1),(13.9,16)]:
        xyz=lambda k,depth:[k[0],y+side*depth,k[1]]
        for w,sg in [(u,-1),(v,1)]:
            for tri in io.stern.tessellate(outer_lip,[hole],None):
                facet(mesh,[xyz(q,w) for q in tri],[0,sg*side,0],1)
        for P,Q,m,n,inside in [(outer_lip,outer,u,u+.32,False),
                                 (outer,outer,u+.32,v-.32,False),
                                 (outer,outer_lip,v-.32,v,False),
                                 (hole,hole,u,v,True)]:
            for i,q in enumerate(P):
                j=(i+1)%len(P);vtx=np.array([xyz(q,m),xyz(P[j],m),xyz(Q[j],n),xyz(Q[i],n)])
                normal=np.cross(vtx[1]-vtx[0],vtx[3]-vtx[0])*side*(1 if inside else -1)
                facet(mesh,vtx,normal,1)
    # Bent return under the deck ties both leaves to the platform edge.
    solid(mesh,[(69,-1.0),(72,-.65),(82,-1.1),(82,-3.5),(72,-3.75),(69,-3.2)],
          lambda p,i:[p[0],y+side*(-1 if i==0 else 15.3),p[1]],1)


def solid(mesh,profile,project,slot):
    lo=np.asarray([project(p,0) for p in profile]); hi=np.asarray([project(p,1) for p in profile])
    center=(hi.mean(0)+lo.mean(0))*.5
    for j in range(len(lo)):
        k=(j+1)%len(lo)
        q=np.array([lo[j],lo[k],hi[k],hi[j]])
        facet(mesh,q,q.mean(0)-center,slot)
    for ring in (lo,hi):
        for tri in tessellate_polygon([[Vector(tuple(p)) for p in profile]]):
            facet(mesh,ring[list(tri)],ring.mean(0)-center,slot)


def journal(mesh,y,side):
    # The stringer rotates around this real pin independently of the jack.
    # The raised washer hides the end of the shaft; the tool recess is blind.
    profile=[(4.82,4.1),(5.65,4.1),(5.65,2.82),(8.38,2.82),
             (8.38,4.55),(13.62,4.55),(13.62,2.82),(16.38,2.82),
             (16.38,4.72),(17.12,4.72),(17.55,4.18),(17.55,2.15),
             (17.16,1.85),(16.65,1.85)]
    rings=[np.array([[100+r*np.cos(t),y+side*u,r*np.sin(t)] for t in CIRCLE]) for u,r in profile]
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        for j in range(len(a)):
            k=(j+1)%len(a); q=np.array([a[j],a[k],b[k],b[j]])
            n=-side*np.cross(a[k]-a[j],b[j]-a[j])
            facet(mesh,q,n,1 if i in (8,9,10,11) else 0)
    for ring,sg in [(rings[0],-1),(rings[-1],1)]:
        facet(mesh,ring,[0,sg*side,0],0)


def foot(mesh,x,y,z):
    # The stock upright folds almost flat on the stringer. Machine the
    # spigot and shoulder inside its existing section instead of adding a cuff.
    levels=[(0,2.64),(.32,2.745),(5.8,2.745),(6.25,2.62),(6.55,2.36),
            (7.45,2.36),(7.78,2.60),(8.05,2.72),(79.75,2.72),(80,2.58)]
    rings=[]
    for h,r in levels:
        d=.42; loop=[(-r+d,-r),(r-d,-r),(r,-r+d),(r,r-d),(r-d,r),(-r+d,r),(-r,r-d),(-r,-r+d)]
        rings.append(np.array([[x+a,y+b,z+h] for a,b in loop]))
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        for j in range(8):
            k=(j+1)%8
            facet(mesh,[a[j],a[k],b[k],b[j]],np.cross(a[k]-a[j],b[j]-a[j]),1 if i <= 5 else 0)
    for ring,sign in [(rings[0],-1),(rings[-1],1)]:
        facet(mesh,ring,[0,0,sign],0)



def landing(mesh):
    # Local pocket behind the inboard stringer. All 120 cm of tread stay available.
    layers=[]
    for d,z in [(1.1,-5),(0,-4.15),(0,-.65),(.7,0),(3.4,0),(4.15,-.46),(5.1,-.46)]:
        r=100-d;start=76-d;lo=395-d;hi=417+d
        plan=[(-r,348+d),(r,348+d),(r,lo),(start+2,lo),(start,lo+2),
              (start,hi-2),(start+2,hi),(r,hi),(r,545-d),(-r,545-d)]
        layers.append(np.array([[x,y,z] for x,y in plan]))
    for i,(a,b) in enumerate(zip(layers,layers[1:])):
        for j in range(len(a)):
            k=(j+1)%len(a)
            q=[a[j],a[k],b[k],b[j]]
            facet(mesh,q,np.cross(a[k]-a[j],b[j]-a[j]),1 if i in (2,3) else 0)
    for ring,n in [(layers[0],-1),(layers[-1],1)]:
        for tri in tessellate_polygon([[Vector((x,y)) for x,y,z in ring]]):
            facet(mesh,ring[list(tri)],[0,0,n],0)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ids=[281,409,429,413,433]
    batch=LAB/"SourceData/FBX/batch_002.fbx"
    keys={f"part_{n:05d}" for n in ids}
    raw=io.source.batch_models(batch,keys)
    stockhash=hashlib.sha256(batch.read_bytes()).hexdigest()
    io.HERE=OUT
    io.ASSET="/Game/Wayfarer"
    rows={}
    for n in ids:
        key=f"part_{n:05d}"; asset="batch_002_"+key; src=raw[key]
        side=-1 if n in (409,413,461) else 1
        y=415 if side<0 else 545
        origin=io.ORIGINS[key]
        mats={s:material(int(s[-4:])) for s in src["slots"]}
        mesh=io.read_surface(src,100,origin)
        if n==281:
            mesh=io.Surface();landing(mesh)
            for y,s in [(415,-1),(545,1)]:fixed_fork(mesh,y,s)
            mats={"mat_0031":landing_tread,"mat_0032":material(32)}
        elif n in (409,429):
            mats["mat_0032"]=material(32)
            journal(mesh,y,side)
        elif n in (413,433):
            mats["mat_0034"]=material(34)
            mesh=io.Surface()
            foot(mesh,origin[0],origin[1],origin[2]-40.)
        io.ORIGINS[asset]=origin
        row=io.register(asset,mesh,mats,list(src["UV"]),stockhash,{})
        row["sourcePivotCm"]=row["pivotCm"]
        rows[asset]=row
    (OUT/"manifest.json").write_text(json.dumps({"parts":rows},indent=2),encoding="utf-8")


if __name__=="__main__":main()
