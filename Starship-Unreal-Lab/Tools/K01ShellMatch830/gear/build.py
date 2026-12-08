"""Replace only the four existing foot upper-shell meshes. Ship-space dimensions are cm."""
from pathlib import Path
import hashlib
import json
import sys
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
sys.path[:0]=[str(LAB/"Tools/Exterior748"),str(HERE.parent/"stern")]
from model import Surface,export_surface,read_surface,source
from build import clipped,inset,cap,loft

KEYS=("part_02190","part_02201","part_02218","part_02229")
SLOTS=("K01_Graphite","K01_FootSteel")


def create(pivot,lower,upper):
    mesh=Surface()
    top=np.array([0.,0.,1.])
    span=upper-lower
    def deck(q,h):
        return np.array([q[0]+pivot[0],q[1]+pivot[1],lower+h*span])
    # The lower lip seats directly on the separate original rubber outsole.
    sole=clipped(-48.7,48.7,-35.7,35.7,8.3,7.)
    bead=clipped(-51.35,51.35,-38.35,38.35,8.9,7.6)
    peak=clipped(-51.3,51.3,-38.3,38.3,10.,8.5)
    shoulder=inset(peak,1.35)
    ramp=inset(peak,2.2)
    # The spindle sits in the forward half of the upper casing, not on a
    # floating, central pedestal. Give its upper bearing broad flat lands.
    flange=clipped(-40.,48.,-30.6,30.6,11.3,9.)
    ledge=inset(flange,1.2)
    barrel=clipped(-32.,46.5,-26.6,26.6,9.,7.)
    cap(mesh,sole,[],deck,0.,-top,0)
    stations=[(sole,0.),(bead,.095),(bead,.17),(peak,.51),
              (shoulder,.60),(ramp,.62),(flange,.94),(ledge,.98),(barrel,1.)]
    mats=[0,1,1,1,0,0,0,0]
    for (a,za),(b,zb),mat in zip(stations,stations[1:],mats):
        loft(mesh,a,b,za,zb,deck,top,mat)
    cap(mesh,barrel,[],deck,1.,top,0)
    return mesh


def containment(stock,new):
    a,b,c=stock.transpose((1,0,2))
    normal=np.cross(b-a,c-a)
    center=stock.reshape(-1,3).mean(0)
    normal[(normal*(center-a)).sum(1)>0]*=-1
    normal/=np.linalg.norm(normal,axis=1)[:,None].clip(1e-10)
    # Convex donor shape: if all new vertices are inside the donor's planes,
    # all triangle interiors are inside too at every rigid deployment pose.
    plane_offsets=(a*normal).sum(1)
    old_worst=np.max(np.unique(stock.reshape(-1,3),axis=0)@normal.T-plane_offsets)
    worst=np.max(np.unique(new.reshape(-1,3),axis=0)@normal.T-plane_offsets)
    assert old_worst<.001 and worst<.001,(old_worst,worst)
    return max(0.,float(worst))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rows={r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    binding=json.loads((LAB/"SourceData/runtime-bindings.json").read_bytes())
    actors={n["actor"]:n for n in binding["actors"]}
    nodes={n["id"]:n for n in binding["nodes"]}
    native=(LAB/"Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerMechanisms.cpp").read_text(encoding="utf8")
    assert "Axis(Leg,(1-Unfold)*PI*.46f)" in native and "SetActorHiddenInGame(Landing<=.15f)" in native
    specs={}
    checks={}
    for key in KEYS:
        row=rows[key];path=LAB/"SourceData/FBX"/row["fbx"]
        pivot=np.array(row["origin"])
        donor=source.batch_models(path,{key})[key]
        original=np.array(read_surface(donor,100,pivot).faces)[:,:,:3]
        lower,upper=original[:,:,2].min(),original[:,:,2].max()
        mesh=create(pivot,lower,upper)
        file=HERE/(key+".fbx")
        result=export_surface(key,mesh,pivot,SLOTS,list(donor["UV"]),file)
        raw=source.batch_models(file,{key})[key];actual=np.array(read_surface(raw,100,pivot).faces)[:,:,:3]
        assert len(actual)==result["triangles"] and len(raw["UV"])==2 and tuple(raw["slots"])==SLOTS
        floor=rows["part_%05d"%(int(key[-5:])+1)]["boundsMax"][2]
        assert abs(lower-floor)<.004
        act=actors[key];node=nodes[act["node"]]
        assert act["kind"]=="visual" and not act["collisionEnabled"] and not act["blocksPawn"]
        side=-1 if pivot[1]<0 else 1
        fore=pivot[0]>0
        swivel=np.array([500. if fore else -770.,side*(150. if fore else 340.),-55. if fore else -90.])
        poses=[]
        for landing in (1.,.75,.5,.25,.15,0.):
            t=np.clip((landing-.15)/.80,0.,1.)
            unfolded=t*t*(3.-2*t)
            theta=-(1.-unfolded)*np.pi*.46
            co,si=np.cos(theta),np.sin(theta)
            rot=np.array([[co,0,si],[0,1,0],[-si,0,co]])
            def posed(tris):
                return ((tris-swivel)@rot.T + swivel + [0.,0.,28.*(1.-unfolded)])
            outside=containment(posed(original),posed(actual))
            poses.append(dict(landing=float(landing),angleDeg=round(float(np.rad2deg(theta)),3),
                              hidden=landing<=.15,excessBeyondExistingShellCm=round(outside,6)))
        result.update(fbx=file.name,pivot=pivot.tolist(),parentRuntimeNode=act["node"],
                      motionSource=node["source"],asset="/Game/K01ShellMatch830/Meshes/"+key,
                      slotAssets={k:"/Game/K01ShellMatch830/Materials/MI_"+k for k in SLOTS})
        specs[key]=result
        checks[key]=dict(stockTriangles=len(original),replacementTriangles=len(actual),sourceParent=act["node"],
                         hinge=swivel.tolist(),deployedUpperFaceCm=upper,outsoleTopCm=floor,
                         bodyBottomCm=lower,unchangedSole="part_%05d"%(int(key[-5:])+1),poseChecks=poses)
    (HERE/"manifest.json").write_text(json.dumps(dict(parts=specs),indent=2),encoding="utf8")
    (HERE/"clearance.json").write_text(json.dumps(checks,indent=2),encoding="utf8")
    print([(k,v["triangles"],v["sha256"][:9]) for k,v in specs.items()])

if __name__=="__main__":main()
