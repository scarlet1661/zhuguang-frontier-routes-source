"""Render the unchanged archive GLB from the eye documented in ship-exterior-compare.js."""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01HelmClayOptions"
out=root/"halcyon-source"
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(out/"halcyon-capture-revision.glb"))
keep={"cockpit","flight-cassette","mfd-0-attitude","mfd-1-systems","mfd-2-nav","stick","throttle","pilot-seat"}
for ob in s.objects:
    if ob.type=="MESH":
        ob.hide_render=ob.name not in keep
tones={"panelGrey":.22,"panelDark":.07,"cap":.085,"rubber":.023,"trim":.13,"metal":.27,
       "metalDark":.10,"chrome":.49,"decalLight":.47,"screen":.011}
for m in {sl.material for o in s.objects if o.type=="MESH" and not o.hide_render for sl in o.material_slots if sl.material}:
    bs=next((n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None) if m.node_tree else None
    if not bs:
        continue
    value=tones.get(m.name,.16)
    for k,val in (("Base Color",(value,value,value,1)),("Emission Strength",0),("Roughness",.52)):
        socket=bs.inputs[k]
        for link in list(socket.links):
            m.node_tree.links.remove(link)
        socket.default_value=val
def camera(name,pos,target,deg):
    c=bpy.data.cameras.new(name)
    c.sensor_fit="HORIZONTAL"
    c.angle=math.radians(deg)
    c.clip_start=.01
    o=bpy.data.objects.new(name,c)
    s.collection.objects.link(o)
    o.location=pos
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    return o
for index,(pos,power,size) in enumerate([((0,7.64,2.72),31,1.5),((-.65,8.15,2.65),13,.8)]):
    lamp=bpy.data.lights.new("Study light","AREA")
    lamp.energy,lamp.size=power,size
    o=bpy.data.objects.new("Study light "+str(index),lamp)
    s.collection.objects.link(o)
    o.location=pos
    o.rotation_euler=(Vector((0,8.82,1.84))-o.location).to_track_quat("-Z","Y").to_euler()
s.world=bpy.data.worlds.new("Neutral studio")
s.world.use_nodes=True
s.world.node_tree.nodes["Background"].inputs[0].default_value=(.35,.35,.35,1)
s.world.node_tree.nodes["Background"].inputs[1].default_value=.7
s.render.engine="CYCLES"
s.cycles.samples=12
s.cycles.use_denoising=True
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=1440,810,100
glass=bpy.data.objects["mfd-0-attitude"]
quad=[glass.matrix_world@v.co for v in glass.data.vertices]
target=sum(quad,Vector())/len(quad)
s.camera=camera("Published seated eye; lens for the comparison",(0,7.42,2.54),target,104)
bpy.context.view_layer.update()
uv=[world_to_camera_view(s,s.camera,p) for p in quad]
(out/"original-camera.json").write_text(json.dumps({"captureNativeEye":[0,2.54,-7.42],
    "framing":"Lens and aim for matching the cropped reference; the eye is from the archived capture script.",
    "xy":[[q.x*1440,(1-q.y)*810] for q in uv]}))
s.render.filepath=str(out/"original-from-published-eye.png")
bpy.ops.render.render(write_still=True)
