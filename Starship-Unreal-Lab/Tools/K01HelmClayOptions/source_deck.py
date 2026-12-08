"""Fit the MIT HALCYON VII reference deck in the existing K-01 seat/window study."""
from pathlib import Path
import json
import math
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview as p

src = p.OUT / "halcyon-source"
fit_e2 = "--e2" in sys.argv
capture_revision = "--capture" in sys.argv
round_controls = "--round-controls" in sys.argv
out = p.OUT / (("capture-deck" if capture_revision else "source-deck") + ("-e2" if fit_e2 else "") + ("-r2" if round_controls else ""))
out.mkdir(exist_ok=True)
scene = p.scene
revision = "fc049633b00e5e95c8bdb8e6646a80817f08a23b" if capture_revision else "ece82b10581b7f9127aa76983f29eb41da39b0a2"
source_url = "https://github.com/Eray114514/Deep-Space/tree/" + revision
scene["source"] = source_url
license_note = bpy.data.texts.new("Reference asset - MIT")
license_note.write(source_url + "\n\n" + (src / "LICENSE.txt").read_text(encoding="utf-8"))

imported_before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(src / ("halcyon-capture-revision.glb" if capture_revision else "halcyon.glb")))
imported = set(bpy.data.objects) - imported_before
fixed = bpy.data.objects["cockpit"]
names = ["flight-cassette", "mfd-0-attitude", "mfd-1-systems", "mfd-2-nav", "stick", "throttle"]
moving = [bpy.data.objects[n] for n in names]
bpy.context.view_layer.update()
original_poses = {obj: obj.matrix_world.copy() for obj in [fixed, *moving]}
for obj, original in original_poses.items():
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    obj.parent = None
    obj.matrix_world = Matrix.Identity(4)
    obj.data.transform(original)
for obj in imported - {fixed, *moving}:
    bpy.data.objects.remove(obj, do_unlink=True)

original_corners=np.array([tuple(v.co) for v in moving[1].data.vertices])
glass_center=original_corners.mean(axis=0)
short=min((v-original_corners[0] for v in original_corners[1:]),key=np.linalg.norm)
native_height=float(np.linalg.norm(short))
up=short * np.sign(short[2]) / native_height
def cockpit_fit(points, expand):
    result=points.copy()
    if expand and round_controls:
        # Carry both pillars, the full sidebands and the transverse bearings at
        # the same similarity scale as the glass. The E2 glass alone needs an
        # extra 2.6 cm at either edge; do that in the optical area. Small knobs
        # on either side then keep a circular cross-section.
        scale=1.18/.78
        v=(points-glass_center) @ up
        height_weight=np.clip((points[:,2]-1.13)/.40,0,1)
        result[:,0]=points[:,0]*scale
        result[:,1:]+=(points[:,1:]-glass_center[1:])*(scale-1)*height_weight[:,None]
        side_band=np.clip((np.abs(points[:,0])-.397)/.030,0,1)
        extra=np.clip(v/(native_height/2),-1,1) * (1-side_band)
        # Move each bolt-on pod as a unit. The bearing head terminates on the
        # same axis on both sides of the case.
        rigid_rows=np.sign(v)*np.clip((np.abs(v)-.043)/.035,0,1)
        extra+=side_band*rigid_rows
        result+=np.outer(extra*height_weight*(.536-native_height*scale)/2,up)
        # The wider outer bearings otherwise rise above the original silhouette
        # at the two ends of the windshield sill.
        result[:,2]-=.121*height_weight
    elif expand:
        # Width and height are measured on the inclined glass, not its projection.
        v=(points-glass_center) @ up
        result[:,0]+=np.clip(points[:,0]/.39,-1,1)*.20
        side_mount=np.clip((np.abs(points[:,0])-.55)/.04,0,1)
        optical_stretch=np.clip(v/(native_height/2),-1,1)
        cheek_stretch=np.clip((v+.060)/.10,-1,1)
        lift=((1-side_mount)*optical_stretch+side_mount*cheek_stretch)*(.536-native_height)/2
        floor_weight=np.clip((points[:,2]-1.13)/.30,0,1)
        result+=np.outer(lift*floor_weight,up)
        result[:,2]-=.032*floor_weight
    # Place the instrument rack ahead of the K-01 driver's knees and on the
    # cabin side of part_02287. Side stations and hand controls stay independent.
    result[:,1]-=.36
    return result

def turn_side_station(points, side):
    # Keep the hand end in reach; swing the complete rigid station out at
    # the display end so its hood clears the pivot of the larger E2 screen.
    points=points.copy()
    if capture_revision:
        # The primary opening grows from 78 to 118 cm. Widen the sloped front of
        # each original console with its glass, hood and fixings; the throttle
        # and key panel stay at their published hardware sizes.
        front=np.clip((points[:,1]-7.85)/.32,0,1)
        growth=front*(1.18/.78-1)
        points[:,0]+=(points[:,0]-side*.70)*growth
        points[:,1]+=(points[:,1]-8.35)*growth
        floor_weight=np.clip((points[:,2]-1.12)/.38,0,1)
        points[:,2]+=(points[:,2]-1.91)*growth*floor_weight
    pivot=np.array([side*.95,7.40])
    angle=math.radians(-side*25)
    rot=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]])
    result=points.copy()
    result[:,:2]=(points[:,:2]-pivot) @ rot.T + pivot
    return result

if fit_e2:
    for o in moving:
        mesh=o.data
        points=np.array([tuple(v.co) for v in mesh.vertices])
        if o in moving[:2]:
            fitted=cockpit_fit(points,True)
        elif o.name=="stick":
            continue  # original seat-mounted hand grip
        else:
            fitted=turn_side_station(points,np.sign(points[:,0].mean()))
        mesh.vertices.foreach_set("co",fitted.astype(np.float32).ravel())
        mesh.update()

# The export batches all fixed interior geometry into one mesh. Keep complete
# face-connected islands in the instrument rack, footwell and side pedestals.
# World positions are now metres in Blender: lateral X, forward Y, height Z.
bm = bmesh.new()
bm.from_mesh(fixed.data)
for v in bm.verts:
    v.tag = False
discard = []
kept = 0
for seed in bm.verts:
    if seed.tag:
        continue
    stack = [seed]
    seed.tag = True
    island = []
    while stack:
        v = stack.pop()
        island.append(v)
        for edge in v.link_edges:
            nxt = edge.other_vert(v)
            if not nxt.tag:
                nxt.tag = True
                stack.append(nxt)
    points = np.array([tuple(v.co) for v in island])
    lo, hi = points.min(axis=0), points.max(axis=0)
    x,y,z = (lo+hi)*.5
    centre_bank = abs(x)<.846 and 7.94<y<9.50 and 1.032<z<2.23
    consoles = .635<abs(x)<1.30 and 7.04<y<8.82 and 1.045<z<2.35
    controls = .24<abs(x)<.76 and 7.23<y<7.95 and 1.48<z<2
    if ((centre_bank or consoles or controls)
            and lo[2]>.99 and hi[2]<2.44 and lo[1]>6.96 and hi[1]<9.65
            and max(abs(lo[0]),abs(hi[0]))<1.42):
        kept += 1
        fixed_rack = abs(x)<.846 and y>8.78
        pedal_box = abs(x)<.625 and 7.94<y<=8.78
        if fit_e2 and (fixed_rack or pedal_box):
            for v, co in zip(island,cockpit_fit(points,fixed_rack)):
                v.co=co
        elif fit_e2 and (consoles or (controls and x<-.55)):
            for v,co in zip(island,turn_side_station(points,np.sign(x))):
                v.co=co
    else:
        discard.extend(island)
bmesh.ops.delete(bm, geom=discard, context="VERTS")
bm.to_mesh(fixed.data)
bm.free()
fixed.data.update()
fixed.name = "Reference rack, pedal shaft and side stations"

source_glass = np.array([tuple(v.co) for v in moving[1].data.vertices])
glass_m = sorted([float(np.linalg.norm(q-source_glass[0])) for q in source_glass[1:]])[:2]
assert np.allclose(glass_m,[.536,1.18] if fit_e2 else [native_height,.78],atol=.002),glass_m

with bpy.data.libraries.load(str(p.OUT / "e2-code/K01-E2-packaging.blend")) as (lib, pick):
    pick.objects = [n for n in lib.objects if n.startswith(("part_", "Studio floor")) or n=="Aft overview"]
for ob in pick.objects:
    scene.collection.objects.link(ob)
context_objects = [o for o in pick.objects if o.type=="MESH"]
rear = bpy.data.objects["Aft overview"]

def camera(name, pos, target, hfov):
    d=bpy.data.cameras.new(name)
    d.sensor_fit="HORIZONTAL"
    d.angle=math.radians(hfov)
    d.clip_end=3000
    o=bpy.data.objects.new(name,d)
    scene.collection.objects.link(o)
    o.location=pos
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    return o

def render(name, cam, samples=10):
    scene.camera=cam
    scene.cycles.samples=samples
    scene.render.filepath=str(out / (name+".png"))
    bpy.ops.render.render(write_still=True)

bank = [fixed, *moving]
palette={"panelGrey":(.24,.49,.26),"panelDark":(.075,.53,.22),"metalDark":(.12,.46,.55),
         "metal":(.34,.40,.68),"chrome":(.40,.32,.77),"heat":(.25,.44,.62),
         "rubber":(.027,.74,0),"cap":(.13,.52,.18),"trim":(.22,.46,.48),
         "deckTread":(.10,.62,.25),"decalLight":(.45,.58,0)}
for m in {slot.material for o in bank for slot in o.material_slots if slot.material}:
    if m.name=="avionics-print":
        node=m.node_tree.nodes.get("Principled BSDF")
        tex=next((n for n in m.node_tree.nodes if n.type=="TEX_IMAGE"),None)
        if node and tex:
            m.node_tree.links.new(tex.outputs["Color"],node.inputs["Base Color"])
        continue
    # The engine decodes packed vertex channels itself; feeding the red channel
    # straight to Blender as paint makes the entire bank look brick-red.
    val,rough,metal=palette.get(m.name,(.22,.52,.22))
    node=m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
    if node:
        for key,color in [("Base Color",(val,val,val,1)),("Emission Color",(0,0,0,1)),
                          ("Metallic",metal),("Roughness",rough),("Emission Strength",0)]:
            inp=node.inputs[key]
            for link in list(inp.links):
                m.node_tree.links.remove(link)
            inp.default_value=color
p.light("Diffuse face illumination",(719,11,246),(855,0,117),275000,112)
p.light("Axial rim",(880,0,239),(862,12,124),146000,68)
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.30,.32,.34,1)
scene.render.film_transparent=False
off=p.mat("Unpowered optical glass",.012,.34,.09)
for o in moving[1:4]:
    o.data.materials.clear()
    o.data.materials.append(off)

# Native 1:1 assemblies retain the original mechanical and hand-control sizes.
# Match the native deck level to the existing K-01 floor and align the HOTAS
# beside the original chair. One rigid similarity transform for every part.
similarity = Matrix.Translation((9,0,-68.8)) @ Matrix.Rotation(-math.pi/2,4,"Z") @ Matrix.Scale(100,4)
for ob in bank:
    ob.matrix_world=similarity
    ob["referenceSource"]=source_url
bpy.context.view_layer.update()
wide=camera("Above and behind original seat",(605,-3,269),(831,0,113),80)
close=camera("Pilot looking down toward instrument mount",(731,-6,189),(900,0,123),67)
side=camera("Right shoulder looking into left console",(696,-34,204),(810,81,117),64)
scene.camera=rear
bpy.context.preferences.filepaths.save_version=0
bpy.ops.outliner.orphans_purge(do_recursive=True)
filename = "K01-E2-source-fit.blend" if fit_e2 else "K01-Halcyon-native-study.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(out / filename),compress=True)
for name,cam in [("pilot",p.cam),("rear",rear),("console",side),("mount",close),("whole",wide)]:
    render(name,cam)

deps=bpy.context.evaluated_depsgraph_get()
def visible_samples(obj,cam):
    coords=[obj.matrix_world@v.co for v in obj.data.vertices]
    # Export may contain two triangles. Pick the two shorter edges of the quad.
    start=coords[0]
    edges=sorted([q-start for q in coords[1:]],key=lambda v:v.length)[:2]
    passed=0
    for u in np.linspace(.03,.97,23):
        for v in np.linspace(.03,.97,13):
            pt=start+edges[0]*float(u)+edges[1]*float(v)
            ray=pt-cam.location
            hit,_,_,_,other,_=scene.ray_cast(deps,cam.location,ray.normalized(),distance=ray.length+.12)
            passed+=bool(hit and other==obj)
    return passed
report={"source":source_url,"fixedIslands":kept,"fixedTriangles":len(fixed.data.polygons),
        "mainGlassCm":[round(100*d,2) for d in reversed(glass_m)],
        "pilotRayVisibleOf299":{o.name:visible_samples(o,p.cam) for o in moving[1:4]}}
(out/"fit.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
for obj in context_objects:
    obj.hide_render=True
scene.render.film_transparent=True
render("native-mask",p.cam,3)
