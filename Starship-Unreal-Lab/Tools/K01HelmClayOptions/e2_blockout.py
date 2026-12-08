"""Reproducible K-01 cockpit packaging study in ship centimetres. Run in Blender."""
import importlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview as p
from sections import rod, rounded_block, mesh_object

out = p.OUT / "e2-code"
out.mkdir(exist_ok=True)
scene = p.scene
seat_dir = p.LAB / "Automation/Evidence/K01PilotSeatStudy/open-frame-b2/shoulder-fit"
rows = {r["id"]: r for r in json.loads((p.LAB / "SourceData/import-manifest.json").read_bytes())["parts"]}
stock_seat = json.loads((seat_dir / "geometry.json").read_bytes())["stockContext"]
context = set(stock_seat) | {"part_01838", "part_01839", "part_02287"}
seat_mat = p.mat("Seat and upholstery", .115, .82)
wall = p.mat("Cabin liner", .175, .74)
fabric = p.mat("Soft palm rest", .075, .87)

# Use the same forward frame, seal, chair and chair position in every camera.
for batch in sorted({rows[k]["fbx"] for k in context}):
    importlib.reload(p.fbx2json)
    tree, _ = p.fbx2json.parse(str(p.LAB / "SourceData/FBX" / batch), use_namedtuple=True)
    for geo in next(o for o in tree.elems if o.id == b"Objects").elems:
        if geo.id != b"Geometry":
            continue
        name = geo.props[1].split(b"\0")[0].decode()
        if name not in context:
            continue
        coords = np.array(next(e for e in geo.elems if e.id == b"Vertices").props[0]).reshape(-1, 3)
        coords = coords * 100 + np.array(rows[name]["origin"]) * (1, -1, 1)
        indices = np.array(next(e for e in geo.elems if e.id == b"PolygonVertexIndex").props[0])
        faces = np.where(indices < 0, -1 - indices, indices).reshape(-1, 3)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(coords.tolist(), [], faces.tolist())
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        mesh.materials.append(p.well if name == "part_01839" else wall if name == "part_01838" else seat_mat)

with bpy.data.libraries.load(str(seat_dir / "K01-PilotSeat-B2.blend")) as (src, dst):
    dst.objects = [name for name in ("part_00064", "part_00069") if name in src.objects]
assert len(dst.objects) == 2
for obj in dst.objects:
    scene.collection.objects.link(obj)
    obj.data.materials.clear()
    obj.data.materials.append(seat_mat)
    for poly in obj.data.polygons:
        poly.material_index = 0

def folded(name, rings, material, radius=.55):
    obj = mesh_object(name, rings, material)
    bev = obj.modifiers.new("Sheet bend radius", "BEVEL")
    bev.width, bev.segments, bev.limit_method = radius, 3, "ANGLE"
    bev.angle_limit = math.radians(18)
    n = obj.modifiers.new("Flat faces and rolled corners", "WEIGHTED_NORMAL")
    n.keep_sharp = True
    return obj

# A crossmember lands against the inside of the original lower windshield frame.
# Each outer end is swept forward to follow the transverse frame in plan.
stations = [(0,897,150,24,26),(60,895,150,24,26),(94,890,145,26,22),
            (145,884,143,28,20),(192,876,139,27,18),(221,870,133,24,17)]
p.fair("Windshield lower structural rail",
       [(-y,x,z,d,h) for y,x,z,d,h in stations[:0:-1]] + stations, wall, 1.8)

main = p.Face((848,0,128), 0, 21)
main.tile("Single cast display surround",0,0,126,60,4.1,-7.4,0,p.shell,1)
main.tile("Main display bonded seal",0,0,119.4,55,2.65,0,.5,p.well,.19)
main.tile("Main display off",0,0,118,53.6,2.0,.48,.69,p.screen,.09)
# A returned lower bezel carries the screen electronics. Its feet bear on the forward sill.
main.tile("Lower folded bezel apron",0,-32.6,124,9.2,2.2,-5.8,.3,p.body,.7)
main.tile("Recessed bezel key strip",0,-32.35,56,4.5,.9,.29,.60,p.well)
for u in (-20,-12,-4,4,12,20):
    main.tile("Display softkey",u,-32.3,4.8,2.4,.6,.56,1.17,p.key,.32)
for u in (-47,47):
    for offset in (-4,-2,0,2,4):
        main.tile("Cooling aperture",u+offset,-32.4,.78,3.8,.36,.31,.44,p.well,.07)
for sign in (-1,1):
    p.fair("Screen cradle into crossmember", [(sign*y,x,z,d,h) for y,x,z,d,h in
           [(45,875,139,44,13),(60,880,139,44,15),(71,881,136,44,15)]],p.body,1.2)
    for v in (-23,23):
        main.turn("Recessed bezel fastener",sign*61.0,v,.53,[(.01,1),(.19,.86)],p.trim,20)
    # The removable side cheek houses the encoder axle and protects the glass edge.
    u=sign*64.8
    main.tile("Side control cheek",u,.4,9.2,49,2.4,-6.2,1.35,p.body,.7)
    for v in (11.0,-7.0):
        main.turn("Rotary cup",u,v,3.3,[(1.3,1),(1.85,1),(2.04,.94)],p.well)
        main.turn("Encoder",u,v,2.45,[(1.99,.91),(2.26,1),(3.88,1),(4.20,.86)],p.key,64,True)
        main.tile("Pointer",u,v+1.45,.48,1.1,.17,4.17,4.31,p.trim)
    rings=[]
    for x,y,z,w,h in [(832,47,92,8,8),(840,48,88,8,8),(861,49,86,7,9),(885,50,94,10,12),(902,50,96,13,12)]:
        rings.append([(x,sign*(y+a),z+b) for a,b in p.rounded_loop(w,h,1.1)])
    folded("Bent screen mounting foot to sill",rings,p.shell,.4)
    f=p.Face((837,sign*47,93),0,28)
    f.turn("Mounting foot shoulder bolt",0,0,2.1,[(-1.8,1),(0,1),(.4,.82)],p.trim,32)

# The same folded section forms the lower return, rim, recessed centre and both side walls.
# The grip wells therefore read as part of each console even with the equipment removed.
wing = [(743,45.0,13,97,4.8),(753,46.5,21,100,6.8),(766,51,29,103,9),
        (781,56,30,105,10),(804,65,32,110,13),(829,76,36,120,18),
        (847,82,39,128,20),(864,87,43,135,21),(888,92,40,140,22)]
def workface(x, side):
    # Local surface directions include both the sweep in plan and the rise in elevation.
    a,b=next((a,b) for a,b in zip(wing,wing[1:]) if a[0]<=x<=b[0])
    t=(x-a[0])/(b[0]-a[0])
    y=a[1]+t*(b[1]-a[1])
    z=a[3]+t*(b[3]-a[3])-1.2
    f=p.Face((x,side*y,z))
    slope=(b[3]-a[3])/(b[0]-a[0])
    f.n=np.array([-slope,0,1.])/math.hypot(slope,1)
    f.v=np.array([b[0]-a[0],side*(b[1]-a[1]),b[3]-a[3]],dtype=float)
    f.v/=np.linalg.norm(f.v)
    f.u=np.cross(f.n,f.v)
    return f

for s in (-1,1):
    rings=[]
    for x,y,w,z,h in wing:
        lip = min(2.6,w*.13)
        section = [(-w*.5,0),(-w*.5+lip,.35),(-w*.5+lip+1,-1.2),
                   (w*.5-lip-1,-1.2),(w*.5-lip,.35),(w*.5,0),
                   (w*.5-.35,-h*.55),(w*.5-3,-h),(-w*.5+4,-h),(-w*.5+.45,-h*.57)]
        rings.append([(x,s*(y+dy),z+dz) for dy,dz in section])
    folded("Swept console with lowered working channel",rings,p.shell)
    # Inboard flange ties the rising forward end to the display cradle.
    p.fair("Wing root folded gusset",[(s*y,x,z,d,h) for y,x,z,d,h in
           [(57,880,129,48,12),(63,880,133,48,13),(74,883,132,45,14)]],p.body,1.0)
    # The folded console ribs grow from the forward sill and disappear into the tray hem.
    for x1,y1,z1,x2,y2,z2 in [(773,52,95,837,75,103),(815,70,103,893,93,96)]:
        rings=[]
        for t,w,h in [(0,3,3),(.22,4,6),(.74,4.8,6),(1,6,8)]:
            x=x1+t*(x2-x1)
            y=y1+t*(y2-y1)
            z=z1+t*(z2-z1)-4*math.sin(t*math.pi)
            rings.append([(x,s*(y+a),z+b) for a,b in p.rounded_loop(w,h,.65)])
        folded("Underslung load rib",rings,p.body,.3)
    f=p.Face((849,s*86,133), -s*19, 36)
    f.tile("Canted removable instrument case",0,0,32.5,18.8,2.2,-7,.2,p.body,.65)
    if s<0:
        f.tile("Auxiliary glass seal",0,1,27,12,1.25,.16,.48,p.well)
        f.tile("Auxiliary glass off",0,1,26.2,11.25,1,.46,.63,p.screen)
    else:
        f.tile("Inset systems instrument",-2,1,21,11.5,1.1,.17,.49,p.well)
        f.tile("Systems glass off",-2,1,20.2,10.65,.8,.46,.59,p.screen)
        for v in (-2.2,3.8):
            f.turn("Knurled selector",12,v,1.65,[(.18,1.08),(.6,1.08),(.8,1),(2.1,1),(2.3,.9)],p.key,48,True)
    # Short palm rest seated between the formed lips. The toe narrows to clear the armrest.
    wrist=workface(752,s)
    wrist.tile("Palm pad seat",0,0,11.8,10.7,2.5,-1.25,.3,p.body,.45)
    wrist.tile("Tapered palm landing",0,0,11,10.1,2.55,.23,1.75,fabric,.69)
    # A lined well, its sloping lip and the smaller faceplates share the same sheet datums.
    # Tie the outlines to the changing width of the actual tray.
    liner=[]
    for x,w in [(781.2,15.4),(784,20),(804,23.2),(824,25),(827,21.5)]:
        base=workface(x,s)
        y,z=base.c[1:]
        liner.append([(x,y+s*dy,z+dz) for dy,dz in
            [(-w/2,.85),(-w/2+1,.85),(-w/2+1.4,.38),(w/2-1.4,.38),
             (w/2-1,.85),(w/2,.85),(w/2,-.45),(-w/2,-.45)]])
    folded("Pressed tray insert with rolled sides",liner,p.body,.15)
    panel=workface(813,s)
    panel.tile("Switch block",0,0,18.4,12,1.1,.37,.94,p.well)
    for u in (-5.1,0,5.1):
        panel.tile("Seated switch sleeve",u,.4,3.1,4.4,.48,.92,1.25,p.body)
        panel.tile("Rocking key",u,.4,2.0,3.2,.43,1.22,2.0,p.key)
        panel.tile("Tactile ridge",u,-.65,1.3,.3,.12,1.98,2.15,p.trim,.08)
    trimface=workface(792,s)
    if s<0:
        trimface.turn("Counterbored trim socket",-2,0,4.2,[(.35,1),(.72,1)],p.well)
        trimface.turn("Fluted trim wheel",-2,0,3.15,[(.70,.93),(.92,1),(2.1,1),(2.4,.88)],p.key,64,True)
        trimface.tile("Rotary index",-2,2.05,.46,1.0,.14,2.36,2.51,p.trim)
    else:
        for u in (-3.7,3.7):
            trimface.tile("Guarded switch recess",u,0,4.8,8,.84,.36,.83,p.well)
            for edge in (-2.1,2.1):
                trimface.tile("Finger guard",u+edge,0,.56,6,.24,.78,2.0,p.trim)
            trimface.tile("Guarded switch paddle",u,0,2.4,3.3,.62,.82,1.82,p.key)

# Twin split throttle on the left: arcuate bearing housing, lever arms, separate finger bars.
q=workface(770,-1)
q.tile("Throttle bearing housing",0,0,20,20,3,-2,2.55,p.body,.9)
for u in (-4.15,4.15):
    q.tile("Throttle quadrant slot",u,0,3.5,15,1.7,2.52,2.72,p.well)
    axle=q.point(u,.6,2.6)
    heel=q.point(u,.6,5.3)
    head=q.point(u,-1.65,10.4)
    rod("Throttle lever",[axle,heel,head],[1.28,1.23,1.08],p.trim,28)
    rod("Split throttle grip",[head+q.u*off for off in (-3.85,-3.15,2.95,3.8)],
        [1.72,2.22,2.22,1.68],p.key,40)

# Gaiter sections converge onto the wrist of the handpiece; its top carries one thumb hat.
q=workface(767,1)
q.tile("Stick bolted flange",0,0,14.8,17.3,3.4,-1.6,.45,p.body,.6)
for u in (-5.7,5.7):
    for v in (-6.8,6.8):
        q.turn("Socket head",u,v,.41,[(.39,1),(.61,.94)],p.trim,16)
boot=[]
for z,w,h in [(102,12,14),(103.7,11.9,14),(104.6,9,10),(105.8,10.2,11.2),
              (106.8,7.7,8.2),(107.8,8.5,9),(109,5.6,6.1),(110,4,4.3)]:
    boot.append([(767+a,51.3+b,z) for a,b in p.rounded_loop(w,h,min(w,h)*.29)])
mesh_object("Moulded stick gaiter",boot,p.rubber,True)
grip=[]
for x,y,z,w,h in [(767,47.3,108.7,2.8,3),(766,47.4,111,3.2,3.7),(764.4,47.1,114,3.8,4.1),
                    (763.6,46.7,117.2,3.8,4.3),(763.9,46.3,120,4.1,4.5),(764.4,46.1,121.2,3.6,4.0)]:
    grip.append([(x+a,y+4+b,z) for a,b in p.rounded_loop(w,h,1.05)])
mesh_object("Moulded handgrip",grip,p.key,True)
rod("Thumb trim hat",[(764,49.5,121),(764,49.5,122)], [1.0,.85],p.well,24)

# The deck under the chair is context only. No new part closes the side access or knee space.
rounded_block("Studio floor at cockpit deck", (400,-345,32),(932,345,36),wall,.65)
scene.render.film_transparent=False
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.21,.235,.25,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value=.7
p.light("Aft bounce",(651,-62,212),(805,0,114),330000,100)
scene.render.resolution_x,scene.render.resolution_y=1280,800
scene.cycles.samples=12
bpy.context.preferences.filepaths.save_version=0

def camera(name,pos,target,fov):
    data=bpy.data.cameras.new(name)
    data.sensor_fit="HORIZONTAL"
    data.angle=math.radians(fov)
    data.clip_end=2000
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    obj.location=pos
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    return obj

rear=camera("Aft overview",(638,0,252),(822,0,128),73)
side=camera("Starboard rear quarter",(682,-136,180),(803,0,125),70)
scene.camera=rear
bpy.ops.wm.save_as_mainfile(filepath=str(out/"K01-E2-packaging.blend"))
for name,cam in (("rear",rear),("quarter",side),("pilot",p.cam)):
    scene.camera=cam
    scene.render.resolution_y=720 if name=="pilot" else 800
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)

# A tablet-sized tilted display may look right in the overview yet intersect
# its cradles. Trace both views to the actual glass at evenly spaced targets.
deps=bpy.context.evaluated_depsgraph_get()
glass_checks={}
for cam in (rear,p.cam):
    covered=[]
    for u in range(-55,56,5):
        for v in range(-24,25,4):
            goal=Vector(main.point(u,v,.69)*[1,-1,1])
            delta=goal-cam.location
            hit,_,_,_,obj,_=scene.ray_cast(deps,cam.location,delta.normalized(),distance=delta.length+.2)
            if not hit or obj.name!="Main display off":
                covered.append([u,v,obj.name if hit else None])
    glass_checks[cam.name]={"blocked":covered,"sampleCount":23*13}

scene.camera=p.cam
scene.render.film_transparent=True
scene.render.resolution_x,scene.render.resolution_y=1440,810
for obj in scene.objects:
    if obj.name in context or obj.name in ("part_00064","part_00069","Studio floor at cockpit deck"):
        obj.hide_render=True
scene.cycles.samples=3
scene.render.filepath=str(out/"pilot-console-mask.png")
bpy.ops.render.render(write_still=True)
(out/"projection-checks.json").write_text(json.dumps({"glassSight":glass_checks,
    "glassCm":[118,53.6],"views":{cam.name:list(cam.location) for cam in (rear,side,p.cam)}},indent=2))
