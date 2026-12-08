"""Form the rolled B column and seat the real picture and downlight on its face."""
from pathlib import Path
from math import pi, sin, cos
import json
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo
from berth_fold_a import offset

REVISION = "--rolled-foot" in sys.argv
OUT = geo.STUDY / "berth-reading-zone-b/left" / ("r2" if REVISION else "")
CARD = geo.STUDY / "berth-postcard-c"
LAMP = geo.STUDY / "berth-reading-lamp-c/reference-fit"
PAPER_MOVE = (-.5, 8.63, -15.2 if REVISION else -9.7)
LIGHT_MOVE = (-40.35, 10.72, -54.75)


def load_parts(directory, names):
    blend, = directory.glob("*.blend")
    doc = json.loads((directory / "geometry.json").read_bytes())
    if doc.get("blendSha256"):
        assert geo.digest(blend) == doc["blendSha256"]
    with bpy.data.libraries.load(str(blend), link=False) as (source, dest):
        assert set(names).issubset(source.objects)
        dest.objects = names
    for obj in dest.objects:
        bpy.context.scene.collection.objects.link(obj)
        # Blender appends a suffix when the two source blends contain a namesake material.
        for slot in obj.material_slots:
            base = slot.name.split(".")[0]
            if base != slot.name:
                slot.material = bpy.data.materials[base]
    return {o.name: o for o in dest.objects}, doc


def folded_column():
    sheet = geo.Part("part_00156")
    # Section is a single bent sheet. Each wall return rolls into the broad face;
    # there is real thickness at the top/bottom, with the end flanges tucked behind the wall.
    along = []
    for t in np.linspace(0, pi/2, 16):
        if REVISION:
            along.append((64.6+18.2*(1-cos(t)), -298.+2.25*(1-sin(t))))
        else:
            along.append((65.75 + 8.85*(1-cos(t)), -305.95 + 7.95*sin(t)))
    along.extend([(95, -298.), (118,-298.), (150,-298.), (184.5,-298.)])
    for t in np.linspace(0, pi/2, 16)[1:]:
        along.append((184.5+11.3*sin(t), -298.-7.95*(1-cos(t))))
    rings=[]
    x0,x1=88.8,143.0
    for z,y in along:
        back=-307.42
        radius=min(.83, (y-back)*.47)
        def contour(left,right,front,r):
            p=[(left,back+.05)]
            for a in np.linspace(0,pi/2,7):
                p.append((left+r*(1-cos(a)), front-r+r*sin(a)))
            if REVISION:
                p.extend((x,front) for x in (96.,98.,99.4,100.4,101.4,102.4,103.4,104.4,106.))
            for a in np.linspace(pi/2,0,7):
                p.append((right-r*(1-cos(a)),front-r+r*sin(a)))
            p.append((right,back+.05))
            if REVISION and z<82.8:
                # The open end turns toward the mattress. Ease it back before X102.6,
                # the near head corner of the existing mattress, keeping a rear reveal.
                spread=max(0.,(y+298.)/2.25)
                def extra(x,yy):
                    t=np.clip((x-96.)/6.4,0.,1.)
                    return (1-t*t*(3-2*t))*16.2*spread*np.clip((yy-back)/(front-back),0.,1.)
                return [(x,yy+extra(x,yy)) for x,yy in p]
            return p
        outside=contour(x0,x1,y,radius)
        inside=contour(x0+.18,x1-.18,y-.18,radius-.18)
        rings.append([(x,yy,z) for x,yy in outside+inside[::-1]])
    # The end faces terminate inside the rear plate, so the hem never floats above the liner.
    for last, sign in ((False,-1),(True,1)):
        end=rings[-1] if last else rings[0]
        folded=[(x,-307.40+(yy+307.40)*.045, z+sign*.09) for x,yy,z in end]
        if REVISION and not last:
            # A short turned-under nose reads edge-on above the head end of the bed.
            rings.insert(0,[(x, yy-.18, z-1.15) for x,yy,z in end])
            folded=[(x, yy-.62, z-1.32) for x,yy,z in end]
        if last:
            rings.append(folded)
        else:
            rings.insert(0,folded)
    sheet.loft(rings, "mat_0132" if REVISION else "mat_0018",False,True)
    obj=sheet.object()
    for face in obj.data.polygons:
        face.use_smooth=len(face.vertices)==4
    return obj


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    picture,card=load_parts(CARD,["part_00156","part_00157"])
    lamp,light=load_parts(LAMP,["part_00158","part_00159","part_01314"])
    for obj in picture.values():
        offset(obj,PAPER_MOVE)
    for obj in lamp.values():
        offset(obj,LIGHT_MOVE)
    panel=folded_column()
    frame=picture["part_00156"]
    bpy.ops.object.select_all(action="DESELECT")
    panel.select_set(True)
    frame.select_set(True)
    bpy.context.view_layer.objects.active=frame
    bpy.ops.object.join()
    source=OUT/"K01-Berth-B-Reading-Column.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(source))
    geo.OUT=OUT
    assets=geo.export(list(picture.values()) if REVISION else [*picture.values(),*lamp.values()])
    for name,row in assets.items():
        prev=card["assets"].get(name) or light["assets"][name]
        row["bindings"]=dict(prev.get("bindings",{}))
        if name=="part_00159":
            row["bindings"]["mat_0022"]="/Game/Wayfarer/K01BerthReadingColumn/MI_K01_ReadingOpal"
        row["sha256"]=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
        assert row["pivot"]==prev["pivot"] and row["uvChannels"]==2
    report=dict(assets=assets,blendSha256=geo.digest(source),testOnly=True,desktopInstalled=False,
        lampOffsetCm=LIGHT_MOVE,pictureOffsetCm=PAPER_MOVE,wallFrontYcm=-298.,wallSeatYcm=-307.42,
        columnXcm=[88.8,143.0],columnZcm=[63.28 if REVISION else 65.66,195.89],adjoiningPadLeftXcm=142.8,
        lampLensShipCm=(np.array(light["geometry"]["lensCentre"])+LIGHT_MOVE).tolist())
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
