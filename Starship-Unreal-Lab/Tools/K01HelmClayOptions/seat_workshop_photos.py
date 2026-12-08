"""Matched full-chair photographs. Isolate the real cockpit objects for the studio views only."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


p=argparse.ArgumentParser()
p.add_argument("--out",required=True,type=Path)
p.add_argument("--shots",nargs="+",required=True)
p.add_argument("--width",type=int,default=1250)
p.add_argument("--samples",type=int,default=42)
p.add_argument("--editable",type=Path,help="Save the freestanding chair, studio and primary camera.")
args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
args.out.mkdir(exist_ok=True,parents=True)
scene=bpy.context.scene
prefixes={"Back","Back cushion","Harness","Restraint","Tongue","Head","Head restraint","Seat base","Seat trim",
          "Seat pan","Seat cushion","Seat rail","Seat riser","Armrest","Sidestick","Seat works"}
group_prefixes=("K01 | pilot seat carriage", "K01 | removable headrest",
                "Seat workshop", "K01 seat workshop", "K01 | tailored", "K01 | four-point")
extra={"part_00064","part_00069","stick"}
def chair(o):
    return (o.name in extra or o.name.split("|")[0].strip() in prefixes or
            any(c.name.startswith(group_prefixes) or c.get("seat_workshop_part",False) for c in o.users_collection))

discard=[]
for o in scene.objects:
    if o.hide_render or not chair(o):
        discard.append(o)
    if not chair(o):
        o.hide_render=True

# A floor under the genuine four mounting feet makes both foot contact and negative space readable.
feet=[o for o in scene.objects if o.name.startswith("Seat riser | through-deck anchor") and not o.hide_render]
floor=min((o.matrix_world@Vector(c)).z for o in feet for c in o.bound_box)+.09
sections=[(5,floor),(275,floor)]
for i in range(1,49):
    angle=i*math.pi/96
    sections.append((275+140*math.sin(angle),floor+140*(1-math.cos(angle))))
sections.append((415,floor+700))
verts=[(720+r*math.cos(j*math.tau/128),r*math.sin(j*math.tau/128),z) for r,z in sections for j in range(128)]
faces=[tuple(range(128))]
for i in range(len(sections)-1):
    for j in range(128):
        a=i*128+j;b=i*128+(j+1)%128
        faces.append((a,a+128,b+128,b))
cyc=bpy.data.meshes.new("Curved studio cyclorama");cyc.from_pydata(verts,[],faces)
floor_object=bpy.data.objects.new(cyc.name,cyc);scene.collection.objects.link(floor_object)
for face in cyc.polygons:face.use_smooth=True
def matte(name,color,roughness):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    nt=mat.node_tree;nt.nodes.clear()
    bs=nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs[0],nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Roughness"].default_value=roughness
    return mat
mat=matte("Photographic floor",(.095,.099,.10),.91)
floor_object.data.materials.append(mat)
world=bpy.data.worlds.new("Neutral seat workshop")
world.use_nodes=True
world.node_tree.nodes.clear()
bg=world.node_tree.nodes.new("ShaderNodeBackground")
world.node_tree.links.new(bg.outputs[0],world.node_tree.nodes.new("ShaderNodeOutputWorld").inputs[0])
bg.inputs["Color"].default_value=(.43,.49,.54,1)
bg.inputs["Strength"].default_value=.37
scene.world=world
def softbox(name,pos,target,power,size,height,rgb):
    data=bpy.data.lights.new(name,"AREA");data.energy=power;data.shape="RECTANGLE"
    data.size=size;data.size_y=height;data.color=rgb
    lamp=bpy.data.objects.new(name,data);scene.collection.objects.link(lamp)
    lamp.location=pos;lamp.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()

softbox("Tall softbox",(796,-162,240),(706,0,98),460000,130,165,(1,.89,.78))
softbox("Bounce",(807,158,151),(712,0,105),210000,160,150,(.79,.89,1))
softbox("Rear strip",(596,50,199),(709,0,109),400000,35,180,(.85,.92,1))
softbox("Floor return",(800,-14,81),(722,0,44),10500,75,30,(1,.95,.89))
prefs=bpy.context.preferences.addons["cycles"].preferences
if any(d.type=="OPTIX" for d in prefs.get_devices_for_type("OPTIX")):
    prefs.compute_device_type="OPTIX"
    for device in prefs.devices:
        device.use=device.type=="OPTIX"
    scene.cycles.device="GPU"
scene.render.engine="CYCLES";scene.cycles.samples=args.samples
scene.cycles.use_denoising=True
scene.view_settings.exposure=.92
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.film_transparent=False
specs={
    "front":((985,-225,193),(712,0,92),33,.88),
    "rear":((443,207,158),(711,0,92),32,.88),
    "lap":((815,-83,157),(727,-2,78),34,1.37),
    "lap-anchor":((795,49,107),(726,14,66.4),32,1.55),
    "running-gear":((827,-108,75),(722,-16,51),37,1.55),
    "shoulder":((786,-82,170),(706,-3,144),38,1.40),
    "rear-guides":((575,94,205),(697,0,145),38,1.43),
    "weave":((766,46,108),(732,9,74),30,1.52),
    "rail-index":((768,-82,50.8),(731,-32.6,42.2),40,1.55),
    "clay":((978,223,191),(712,0,91),33,.88),
}
clay=matte("Silhouette | single diffuse material",(.38,.40,.40),.64)
camera_record=args.out/"studio-cameras.json"
views=json.loads(camera_record.read_text(encoding="utf8")) if camera_record.is_file() else {}
for name in args.shots:
    eye,target,hfov,aspect=specs[name]
    data=bpy.data.cameras.new("Workshop "+name)
    camera=bpy.data.objects.new(data.name,data);scene.collection.objects.link(camera)
    camera.location=eye;camera.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat("-Z","Y").to_euler()
    data.sensor_fit="HORIZONTAL";data.angle=math.radians(hfov);data.clip_start=.1;data.clip_end=5000
    scene.camera=camera;scene.render.resolution_x=args.width;scene.render.resolution_y=round(args.width/aspect)
    bpy.context.view_layer.material_override=clay if name=="clay" else None
    scene.render.filepath=str((args.out/(name+".png")).resolve())
    if args.editable:
        if args.shots!=["front"]:
            raise ValueError("Use the front camera for the editable studio")
        # Detach kept objects in world space if a cabin-only ancestor is being removed.
        removed=set(discard)
        for obj in list(scene.objects):
            if obj not in removed and obj.parent in removed:
                matrix=obj.matrix_world.copy();obj.parent=None;obj.matrix_world=matrix
        for obj in discard:
            bpy.data.objects.remove(obj,do_unlink=True)
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=="VIEW_3D":
                    space=area.spaces.active
                    space.region_3d.view_location=Vector(target)
                    space.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
                    space.region_3d.view_distance=(Vector(target)-Vector(eye)).length
                    space.region_3d.view_perspective="PERSP"
                    space.clip_end=5000;space.overlay.show_overlays=False
                    space.shading.type="MATERIAL"
        bpy.data.orphans_purge(do_recursive=True)
        bpy.context.preferences.filepaths.save_version=0
        bpy.context.preferences.filepaths.file_preview_type="NONE"
        bpy.ops.wm.save_as_mainfile(filepath=str(args.editable.resolve()),compress=True)
        break
    bpy.ops.render.render(write_still=True)
    views[name]={"eyeCM":eye,"targetCM":target,"horizontalFOV":hfov,"width":args.width}
if views and not args.editable:
    camera_record.write_text(json.dumps(views,indent=2),encoding="utf8")
