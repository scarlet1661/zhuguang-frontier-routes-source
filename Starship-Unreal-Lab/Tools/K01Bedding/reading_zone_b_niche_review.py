"""Review the B nook's exported geometry and render its accessible surfaces from two sides."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).parent))
import reading_zone_b_niche as build
import berth_fold_clearance as rays

out=build.OUT
addon=next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py"))
sys.path.insert(0,str(addon.parent))
parts={}
for f in sorted((out/"fbx").glob("*.fbx")):
    parts.update(rays.raw_fbx(f,build.geo.rows))
scene=rays.Scene(parts)
metrics={}
for i in (1307,1308,1309,1310):
    ident=f"part_{i:05d}"
    v=parts[ident][0]
    lo,hi=v.min(0),v.max(0)
    assert abs(lo[2]-build.TRAY_Z-.016)<.003
    assert lo[1]>build.LINER_Y and hi[2]<build.TOP-1.98
    metrics[ident]=dict(bottomClearanceCm=float(lo[2]-build.TRAY_Z),
                        linerBackClearanceCm=float(lo[1]-build.LINER_Y),
                        topClearanceCm=float(build.TOP-1.98-hi[2]))
eye=np.array([0.,15.,160.])
targets={"frontUpholstery":("part_00153",(216,-289,124)),
         "spine1":("part_01310",(306.,-282,113)),
         "spine2":("part_01309",(315.35,-282,113)),
         "spine3":("part_01308",(325.05,-282,113)),
         "spine4":("part_01307",(335.,-282,113)),
         "projector":("part_02638",build.LENS+np.array([0.,0.,-.6])),
         "bottomLip":("part_00155",(308,-264.8,105.45)),
         "backOfPocket":("part_00155",(368,build.LINER_Y,117))}
for label,(expected,pos) in targets.items():
    target=np.array(pos)
    who,dist,hit=scene.cast(eye,target+(target-eye)*.007)
    metrics[label]={"owner":who,"expected":expected,"hit":None if hit is None else hit.tolist()}
    if label!="backOfPocket":
        assert who==expected,(label,who,pos)
(out/"checks.json").write_text(json.dumps(metrics,indent=2),encoding="utf-8")
bpy.ops.wm.open_mainfile(filepath=str(out/"K01-B-Books-In-Cushion.blend"))
s=bpy.context.scene
for o in s.objects: o.scale=(.01,)*3
for m in bpy.data.materials:
    m.use_nodes=True
    bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not bs: continue
    val={'mat_0017':.40,'mat_0000':.14,'mat_0020':.43,'mat_0128':.64,'mat_0035':.29}.get(m.name,.48)
    bs.inputs['Base Color'].default_value=(val,val,val,1)
    bs.inputs['Roughness'].default_value=.6
def point(x): return Vector(tuple(np.array(x)*[.01,-.01,.01]))
def aim(o,eye,target):
    o.location=point(eye);o.rotation_euler=(point(target)-o.location).to_track_quat('-Z','Y').to_euler()
def area(eye,look,power,size):
    data=bpy.data.lights.new("Review softbox","AREA");data.energy=power;data.size=size
    obj=bpy.data.objects.new(data.name,data);s.collection.objects.link(obj);aim(obj,eye,look)
area((166,-80,233),(256,-282,116),120,2.)
area((355,-204,192),(335,-282,119),46,.9)
s.render.engine="CYCLES"; s.cycles.device="CPU"; s.cycles.samples=14;s.cycles.use_denoising=True
s.render.resolution_x=900;s.render.resolution_y=440;s.render.resolution_percentage=100
s.world=bpy.data.worlds.new('neutral booth');s.world.color=(.17,.17,.17)
data=bpy.data.cameras.new("Form inspection");data.type="ORTHO";data.clip_start=.001
cam=bpy.data.objects.new(data.name,data);s.collection.objects.link(cam);s.camera=cam
(out/"grey").mkdir(exist_ok=True)
for nm,eye,target,width in [
    ('01-pad-and-recess',(219,-32,167),(256,-290,115),2.58),
    ('02-metal-liner-and-books',(288,-97,170),(326,-285,117),1.10),
    ('03-projector-at-sill',(383,-180,166),(347,-279,117),.78)]:
    aim(cam,eye,target);data.ortho_scale=width
    s.render.filepath=str(out/"grey"/(nm+'.png'))
    bpy.ops.render.render(write_still=True)
