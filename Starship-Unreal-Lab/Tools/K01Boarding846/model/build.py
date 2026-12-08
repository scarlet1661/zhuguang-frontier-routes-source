"""Re-form the fixed starboard drive shoulder and its joint to the entry casting."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01Boarding845.model import build as door
from K01Shoulder836.model import build as shoulder

io,prior=door.io,door.prior
S=shoulder.s
OLD=TOOLS/"K01Boarding845/model"
DRIVE=TOOLS/"K01Service838/model"
KEY="part_02488"


def ease(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2*t)


def header(mesh, start, count):
    """Widen the upper painted splay in the plane of the roof, keeping the throat."""
    def warp(p):
        q=p.copy()
        rise=np.clip((q[:,2]-257.)/34,0,1)
        dx=np.sign(q[:,0])*4.5*ease((abs(q[:,0])-84)/42)*ease((q[:,2]-242)/32)
        dz=13.5*rise
        # The upper side sheet tips back to the roof along its actual chine.
        profile=lambda z: np.interp(z,[255,285.8,304,318],[360.2,360.,339.1,323.])
        q[:,0]+=dx
        q[:,1]+=profile(q[:,2]+dz)-profile(q[:,2])
        q[:,2]+=dz
        return q
    for f in mesh.faces[start:start+count]:
        if f[:,2].max()<=242: continue
        xyz=f[:,:3].copy()
        jac=np.stack([(warp(xyz+v*.005)-warp(xyz-v*.005))/.01 for v in np.eye(3)],axis=2)
        f[:,3:6]=io.norm(np.linalg.solve(jac.transpose(0,2,1),f[:,3:6,None])[:,:,0])
        f[:,:3]=warp(xyz)


def clip_half(poly,axis,value):
    """Split a triangle with its UVs and split normals, keeping both sides."""
    hi,lo=[],[]
    for a,b in zip(np.roll(poly,1,axis=0),poly):
        u,v=a[axis]-value,b[axis]-value
        if u*v<0:
            q=a+(b-a)*(u/(u-v))
            hi.append(q);lo.append(q)
        if v>=0: hi.append(b)
        if v<=0: lo.append(b)
    return np.array(hi),np.array(lo)


class FrontRim(shoulder.Form):
    def place(self,x,v,d):
        # Move the inspection panel and all its captive details as one piece.
        advance=24*ease((x+437)/32)
        xx=x+advance
        y=self.base(xx)-13*ease((xx+260)/90)+d
        return np.array([xx,y,S.height(x,v)])

    def punch(self,pattern):
        outline=np.array([self.place(x,v,0)[[0,2]] for x,v in pattern])
        sheet=io.Surface()
        for tri,slot in zip(self.sheet.faces,self.sheet.slots):
            inside,rest=prior.clip(tri,outline,True)
            if inside is None or len(inside)<3:
                sheet.faces.append(tri);sheet.slots.append(slot)
            else:
                for p in rest: sheet.add(p,slot)
        self.sheet=sheet


def make_drive(mesh,spec,body,frame,old_apron,starts):
    rim_start,apron_start,lid_start=starts
    result=io.Surface()
    def keep(lo,hi):
        result.faces.extend(mesh.faces[lo:hi])
        result.slots.extend(mesh.slots[lo:hi])
    # Pump, vanes, and the existing lower rail precede the station stock.
    checks=json.loads((DRIVE/"geometry.json").read_bytes())[KEY]
    station_start=checks["newEquipmentTriangles"]+json.loads(
        (TOOLS/"K01Shoulder836/model/manifest.json").read_bytes())["parts"][KEY]["equipmentAndSillTriangles"]-checks["oldEquipmentTriangles"]
    keep(0,station_start)
    for i in [*range(station_start,rim_start),*range(apron_start,lid_start)]:
        f,slot=mesh.faces[i],mesh.slots[i]
        if f[:,0].max()<=-432.001 or (i<apron_start and (f[:,1].max()<=329.2 or f[:,2].max()<=-3)):
            result.faces.append(f);result.slots.append(slot)
            continue
        cut=f
        planes=[(0,-432.)] if i>=apron_start else [(0,-432.),(1,329.2),(2,-3.)]
        for axis,value in planes:
            if len(cut)<3: break
            cut,outside=clip_half(cut,axis,value)
            if len(outside)>=3: result.add(outside,slot)
    keep(lid_start,len(mesh.faces))
    # A single continuous frame retains the equipment aperture and the captive
    # service hatch. Its nose terminates at the new ivory shoulder fold.
    face=shoulder.face_shape.copy()
    face[1:5]=[[-255,-3],[-208,18],[-208,202],[-233,226]]
    previous=shoulder.face_shape
    try:
        shoulder.face_shape=face
        rim=FrontRim(1,spec["slots"])
        rim.rim();rim.small_door()
    finally:
        shoulder.face_shape=previous
    result.faces.extend(rim.sheet.faces);result.slots.extend(rim.sheet.slots)
    delta_start=len(result.faces)-len(rim.sheet.faces)
    # The apron has a vertical painted cheek, a narrow rolled shoulder, one
    # broad bevel and a roof landing. It lands on the measured entry surface.
    stock=door.old.Skin(np.asarray(old_apron)[:,:,:3],1)
    wall=door.old.Skin(np.asarray(body.faces)[:,:,:3],1)
    target=door.old.Skin(np.concatenate([np.asarray(body.faces)[:,:,:3],
                                         np.asarray(frame.faces)[:,:,:3]]),1)
    sections=[]
    xs=np.unique(np.r_[np.linspace(-432,-140,56),[-405,-306,-257,-209,-184,-170,-154,-146]])
    for x in xs:
        lip=np.interp(x,[-432,-392,-260,-210,-180,-140],[256,261,255,248,238,245])
        rail=rim.base(x)-13*ease((x+260)/90)+1.8
        # Tangent landings separate the large tooling flats from the radii.
        points=[(rail,-16),(rail,-3),(rail,18),(rail,80),(rail,160),(rail,lip-4),
                (rail-.5,lip-1),(rail-1.8,lip+1.8),(rail-4.0,lip+3.7),
                (rail-9,lip+6.0),(rail-16,lip+9.0)]
        shoulder_width=rail-329.2
        points.extend([(329.2+.29*shoulder_width,298),(329.2+.24*shoulder_width,301.2),
                       (329.2+.20*shoulder_width,303.5),(329.2+.15*shoulder_width,306.),
                       (329.2,316.)])
        # The hull turns sharply between the top two tooling flats. Conform
        # the sheet along the fold, including between its defining stations.
        profile=[]
        subdivisions={4:8,10:23,11:2,12:2,13:2,14:5}
        for j,(a,b) in enumerate(zip(points,points[1:])):
            count=subdivisions.get(j,1)
            for u in np.arange(count)/count:
                profile.append((a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u))
        points=profile+[points[-1]]
        blend=ease((x+212)/72)
        tail=ease((x+432)/58)
        # Carry the diagonal fold up into the header. Blending entire depth
        # profiles here used to leave a vertical, triangular flat mid-bevel.
        toward_door=ease((x+284)/144)
        fold_height=250.+38.*toward_door
        lower=rail*(1-blend)+blend*(target.outer(max(x,-163),180,1)-.65) if blend else rail
        roof=335.+1.2*toward_door
        fold_slope=(lower-roof)/(316.-fold_height)
        formed=ease((x+325)/53)*(1-ease((x+155)/15))
        row=[]
        for y,z in points:
            if tail<1:
                original=stock.outer(x,z,1)
                if original is None: original=rim.base(x)-3
                y=original*(1-tail)+y*tail
            if blend:
                tx=max(x,-163)
                a=target.outer(tx,z,1)
                if a is None: a=target.outer(tx,2,1)
                y=(1-blend)*y+blend*(a-.65)
            if formed and z>=160:
                rise=z-fold_height
                rounded_rise=(rise+np.hypot(rise,2.5))*.5
                y+=(lower-fold_slope*rounded_rise-y)*formed
            if z>175 and tail:
                behind=wall.outer(x,z,1)
                if behind is not None and 315<behind<410:
                    limit=behind+2.4
                    fitted=max(y,limit)+max(0.,7.-abs(y-limit))**2/28.
                    y+=tail*(1-ease((x+155)/15))*(fitted-y)
            row.append((x,y,z))
        sections.append(row)
    grid=np.array(sections)
    piece=shoulder.Form(1,spec["slots"])
    dx=np.gradient(grid,axis=0)
    dz=np.gradient(grid,axis=1)
    norms=io.norm(np.cross(dz,dx))
    for i in range(len(xs)-1):
        for j in range(len(points)-1):
            corners=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            ns=np.array([norms[idx] for idx in corners])
            piece.facet([grid[idx] for idx in corners],S.IVORY,ns.mean(0),smooth=ns)
    result.faces.extend(piece.sheet.faces);result.slots.extend(piece.sheet.slots)
    return result,delta_start,grid


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE=HERE
    io.ORIGINS[prior.FORWARD]=np.zeros(3)
    frame,fs,uv,log=prior.load_mesh(OLD,prior.FORWARD,np.zeros(3))
    body,_,_,_=prior.load_mesh(OLD,prior.BODY,io.ORIGINS[prior.BODY])
    header(frame,log["doorStart"],log["doorFrameAdded"])
    io.ASSET="/Game/K01Windshield831"
    entry=io.register(prior.FORWARD,frame,fs["slotAssets"],uv,fs["sha256"],{})
    mesh,spec,uv,_=prior.load_mesh(DRIVE,KEY,io.ORIGINS[KEY])
    check=json.loads((DRIVE/"geometry.json").read_bytes())[KEY]
    base=json.loads((TOOLS/"K01Shoulder837/model/manifest.json").read_bytes())["parts"][KEY]
    apron_start=base["preservedPrefixTriangles"]+check["newEquipmentTriangles"]-check["oldEquipmentTriangles"]
    orig=shoulder.Form(1,spec["slots"]);orig.rim();orig.small_door()
    rim_start=apron_start-len(orig.sheet.faces)
    assert np.allclose(np.sort(mesh.faces[rim_start][:,:3],axis=0),
                       np.sort(orig.sheet.faces[0][:,:3],axis=0),atol=.003)
    ivory=spec["slots"].index(S.IVORY)
    lid_start=next(i for i in range(apron_start,len(mesh.slots)) if mesh.slots[i]!=ivory)
    drive,first,grid=make_drive(mesh,spec,body,frame,mesh.faces[apron_start:lid_start],
                                (rim_start,apron_start,lid_start))
    io.ASSET="/Game/K01ShellMatch830"
    cast=io.register(KEY,drive,spec["slotAssets"],uv,spec["sha256"],{})
    for row in (entry,cast): row["sourcePivotCm"]=row["pivotCm"]
    report=dict(parts={KEY:cast,prior.FORWARD:entry},doorStart=log["doorStart"],
                doorFrameAdded=log["doorFrameAdded"],driveJointStart=first,
                servicePanelAdvanceCm=24,upperPaintRiseCm=13.5,doorLapCm=.65)
    (HERE/"manifest.json").write_text(json.dumps(report,indent=2),encoding="utf8")


if __name__=="__main__": main()
