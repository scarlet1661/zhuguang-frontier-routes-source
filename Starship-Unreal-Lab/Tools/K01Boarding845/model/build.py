"""Form a continuous painted shoulder around the recessed boarding seal (ship cm)."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01Boarding844.model import build as old

prior,io,base,frame=old.prior,old.io,old.base,old.frame
old_model=TOOLS/"K01Boarding844/model"
body_model=TOOLS/"K01Boarding843/model"


def cut_and_finish(mesh, spec):
    """Cut the sheet behind the recessed bevel, refinish only the exposed door bay."""
    ivory=spec["slots"].index("K01_Ivory")
    old_finish=spec["slots"].index("mat_0239")
    bay=np.array([[-187,-27],[154,-27],[154,289],[145,308],[-187,308]],float)
    cut=np.array([[-139,-26],[136,-26],[136,249],[125,267],[114,276],
                  [-113,276],[-127,268],[-139,251]],float)
    result=io.Surface()
    for face,slot in zip(mesh.faces,mesh.slots):
        pos=face[:,:3]
        if (pos[:,0].min()>155 or pos[:,0].max()<-188 or pos[:,1].max()<330 or
            pos[:,2].min()>309 or pos[:,2].max()<-28 or face[:,4].mean()<.40):
            result.faces.append(face)
            result.slots.append(slot)
            continue
        inside,outside=prior.clip(face,bay,True)
        if inside is None or len(inside)<3:
            result.faces.append(face)
            result.slots.append(slot)
            continue
        for p in outside:
            result.add(p,slot)
        _,remaining=prior.clip(inside,cut,True)
        for p in remaining:
            result.add(p,ivory if slot==old_finish else slot)
    return result


def surround(body):
    part=base.Forward.__new__(base.Forward)
    part.mesh=io.Surface()
    # A wide diagonal spans each upper corner. The outer foot follows the
    # neighbouring lower shell, while the seal turns inward at floor level.
    inner=[(112,-11),(112,-4),(112,4),(112,20),(112,110),(112,218),
           (112,235),(111,239),(97,254),(92,257),(79,257),(0,257)]
    outer=[(160,-25),(168,-21),(171,-10),(173,15),(173,110),(173,218),
           (173,241),(170,247),(136,281),(126,290),(102,291),(0,291)]
    levels=[(0,-12),(0,-9.7),(.105,-9.7),(.13,-9.2),(.16,-5.0),(.19,-3.9),
            (.245,-3.9),(.265,-4.8),(.295,-4.8),(.32,-3.9),(.47,2.8),(.55,4.6),
            (.68,5.),(.87,2.9),(1,-.68)]
    slots=[frame.PRESS,frame.SEAL,frame.SEAL,frame.PRESS,base.PAINT,base.PAINT,
           frame.PRESS,frame.PRESS,base.PAINT,base.PAINT,base.PAINT,base.PAINT,base.PAINT,base.PAINT]
    stations=[]
    for side,indices in [(-1,range(len(inner))),(1,range(len(inner)-2,-1,-1))]:
        for i in indices:
            x,z=inner[i]
            ox,oz=outer[i]
            if side>0:
                ox=min(ox,156)
            stations.append((side*x,z,side*ox,oz))
    rings=[]
    for x,z,ox,oz in stations:
        row=[]
        for t,offset in levels:
            xx,zz=x+t*(ox-x),z+t*(oz-z)
            ref=old.face_height(body,xx,zz)
            row.append([xx,ref+offset,zz])
        rings.append(np.array(row))
    # Shade the press along each length as a strip. Its diagonal tessellation
    # is not a manufactured crease; keep the creases across the section.
    directions=[]
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        dx,dz=np.subtract(stations[i+1][:2],stations[i][:2])
        normals=[]
        for j,slot in enumerate(slots):
            n=[dz,0,-dx] if j==0 else [0,1,0]
            q=io.norm(np.cross(b[j+1]-a[j],b[j]-a[j+1]))
            normals.append(q if np.dot(n,q)>=0 else -q)
        directions.append(normals)
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        for j,slot in enumerate(slots):
            n=directions[i][j]
            ends=[]
            for other in (i-1,i+1):
                adjacent=directions[other][j] if 0<=other<len(directions) else n
                ends.append(io.norm(n+adjacent) if np.dot(n,adjacent)>.86 else n)
            pts=np.array([a[j],a[j+1],b[j+1],b[j]])
            uv=pts[:,[axis for axis in range(3) if axis!=np.argmax(abs(n))]]/70
            part.mesh.add(np.column_stack([pts,[ends[0],ends[0],ends[1],ends[1]],uv,uv]),slot)
    for ring in [rings[0],rings[-1]]:
        for ids in tessellate_polygon([[Vector((p[0],p[1],0)) for p in ring]]):
            part.facet(ring[list(ids)],base.SKIRT,[0,0,-1])
    # The legacy throat has square corners at its inboard edge (y=335).
    # Close both diagonals back to that throat rather than leaving hollow
    # bevel ends which show from the boarding platform.
    for side in (-1,1):
        corners=inner[6:10]
        rear=[(112,235),(112,255),(112,276),(92,276)]
        for k in range(len(corners)-1):
            pts=[]
            for x,z in corners[k:k+2]:
                pts.append((side*x,old.face_height(body,side*x,z)-12,z))
            pts.extend((side*x,335,z) for x,z in reversed(rear[k:k+2]))
            part.facet(pts,base.GRAPHITE,[-side,0,-1])
    for s in (-1,1):
        profile=[(100.65,-1.2),(101.7,0),(114,0),(119,-3),(116,-10),(100.65,-10)]
        part.sweep([[(s*x,y,z) for x,z in profile] for y in (337,357.7)],
                   [base.FOOT,base.SKIRT,base.PAINT,base.GRAPHITE,base.DARK,base.DARK],(0,2),base.SKIRT)
    return part.mesh


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE=HERE
    body_skin=old.skin_for([body_model/"part_02484.fbx"])
    body,spec,uv,_=prior.load_mesh(body_model,prior.BODY,io.ORIGINS[prior.BODY])
    formed=cut_and_finish(body,spec)
    io.ASSET="/Game/K01Cowl834"
    plate=io.register(prior.BODY,formed,spec["slotAssets"],uv,spec["sha256"],{})
    shell,spec,uv,meta=prior.load_mesh(old_model,prior.FORWARD,np.zeros(3))
    start=meta["doorStart"]
    stop=start+meta["doorFrameAdded"]
    revised=surround(body_skin)
    shell.faces[start:stop]=revised.faces
    shell.slots[start:stop]=revised.slots
    io.ASSET="/Game/K01Windshield831"
    io.ORIGINS[prior.FORWARD]=np.zeros(3)
    casing=io.register(prior.FORWARD,shell,spec["slotAssets"],uv,spec["sha256"],{})
    parts={prior.FORWARD:casing,prior.BODY:plate}
    io.ASSET="/Game/Wayfarer"
    for short in old.return_ids:
        name="batch_005_"+short
        mesh,spec,uv,_=prior.load_mesh(old_model,name,np.zeros(3))
        for f in mesh.faces:
            # The existing liners already share their outside vertices;
            # carrying those same vertices back 10 cm keeps the mitres closed.
            f[f[:,1]>345,1]-=10
            n=io.norm(np.cross(f[1,:3]-f[0,:3],f[2,:3]-f[0,:3]))
            f[:,3:6]=n if np.dot(n,f[0,3:6])>=0 else -n
        io.ORIGINS[name]=np.zeros(3)
        parts[name]=io.register(name,mesh,spec["slotAssets"],uv,spec["sha256"],{})
    for row in parts.values():
        row["sourcePivotCm"]=row["pivotCm"]
    # The body cut must remain backed by visible paint all the way down the
    # jamb, including the last few cm above the original platform.
    skin=old.Skin(np.concatenate([np.asarray(x.faces)[:,:,:3] for x in (formed,revised)]),1)
    samples=[(x,z) for x in range(-165,-112,2) for z in range(-7,279,3)
             if z>=2 or x>=-143]
    assert all(skin.outer(x,z,1) is not None for x,z in samples)
    report=dict(doorStart=start,doorFrameAdded=len(revised.faces),doorFrameRemoved=stop-start,
                leftJambCoverageSamples=len(samples),sealSetbackCm=9.7,nominalCrownCm=5.0,
                parts=parts)
    (HERE/"manifest.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("Boarding845",len(samples),casing["triangles"],plate["triangles"],flush=True)


if __name__=="__main__": main()
