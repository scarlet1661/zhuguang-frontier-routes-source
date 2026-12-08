"""Apply the seat work to a copy of the complete field cockpit. Keep its original camera and light."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import seat_running_gear
import seat_upholstery
import seat_restraints


def surface_z(obj,x,y,down):
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inv=evaluated.matrix_world.inverted()
    start=Vector((x,y,240 if down else -20))
    direction=Vector((0,0,-1 if down else 1))
    ok,hit,_,_=evaluated.ray_cast(inv@start,inv.to_3x3()@direction)
    if not ok:
        raise ValueError((obj.name,x,y,down))
    return (evaluated.matrix_world@hit).z


parser=argparse.ArgumentParser()
parser.add_argument("--out",required=True,type=Path)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
args.out.mkdir(exist_ok=True,parents=True)
scene=bpy.context.scene
old_eye=list(bpy.data.objects["K01 normal seated view"].matrix_world.translation)
source=Path(bpy.data.filepath)
groups=[seat_upholstery.build(),seat_running_gear.build(),seat_restraints.build()]
# Gemini's controlled raking-light bake showed less error on this particular
# curved lip when shading the evaluated mesh directly. Keep its measured paint.
pan=bpy.data.objects["Seat base | formed cushion pan"]
coating=pan.data.materials[0].copy();coating.name="K01 | seat pan enamel on geometric normals"
pan.data.materials[0]=coating
surface=next(n for n in coating.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
for link in list(surface.inputs["Normal"].links):
    coating.node_tree.links.remove(link)
for g in groups:
    if isinstance(g,bpy.types.Collection):
        g["seat_workshop_part"]=True
bpy.context.view_layer.update()
checks={}
for side in (-1,1):
    def find(prefix,x,y):
        def dist(o):
            center=o.matrix_world@(sum((Vector(v) for v in o.bound_box),Vector())/8)
            return (center.x-x)**2+(center.y-y)**2
        return min([o for o in scene.objects if o.name.startswith(prefix) and not o.hide_render],key=dist)
    for x in (695,738):
        roller=find("Seat works | captive runner",x,side*29)
        rail=find("Seat rail | extruded floor track",x,side*29)
        gap=surface_z(roller,x,side*29,False)-surface_z(rail,x,side*29,True)
        if abs(gap)>.03:
            raise ValueError(("wheel to track",roller.name,gap))
        checks[roller.name+" to track cm"]=round(gap,4)
        y=side*32.6
        hook=find("Seat works | under-flange carriage hook",x,side*33.2)
        hook_top=surface_z(hook,x,y,True)
        rail_m=rail.matrix_world
        ok,p,_,_=rail.ray_cast(rail_m.inverted()@Vector((x,y,39.92)),rail_m.inverted().to_3x3()@Vector((0,0,1)))
        under_gap=(rail_m@p).z-hook_top if ok else -1
        if not .35<under_gap<.62:
            raise ValueError(("under-flange keeper clearance",hook.name,under_gap))
        checks[hook.name+" flange clearance cm"]=round(under_gap,4)
    rack=find("Seat works | fixed carriage index rack",734.1,side*36.16)
    through=lambda y:rack.ray_cast(Vector((734.1,y,36.5)),Vector((0,0,1)))[0]
    if through(side*36.16) or not through(side*36.96):
        raise ValueError("Release pin aperture is blind or rack sidewall missing")
    pan=find("Seat base | formed cushion pan",720,0)
    beam=find("Seat works | carriage underpan beam",720,side*29)
    engagement=surface_z(beam,719,side*29,True)-surface_z(pan,719,side*29,False)
    if not .03<engagement<4:
        raise ValueError(("frame to pan",engagement))
    checks[beam.name+" into pan cm"]=round(engagement,4)
new_eye=list(bpy.data.objects["K01 normal seated view"].matrix_world.translation)
assert old_eye==new_eye
checks["driverEyeCm"]=new_eye
checks["baseline"]=source.name
bpy.context.preferences.filepaths.save_version=0
output=args.out/"K01-pilot-seat.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()),compress=True)
(args.out/"seat-contact.json").write_text(json.dumps(checks,indent=2),encoding="utf8")
