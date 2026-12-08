"""K-01 transverse instrument bank. Dimensions are ship centimetres; renders are offline."""
import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preview as p
from sections import mesh_object, rod

out = p.OUT / "reference-bank/r1"
out.mkdir(parents=True,exist_ok=True)
scene = p.scene
source = p.OUT / "e2-code/K01-E2-packaging.blend"
carry = ("part_", "Studio floor", "Throttle bearing housing", "Throttle quadrant slot",
         "Throttle lever", "Split throttle grip", "Stick bolted flange", "Socket head",
         "Moulded stick", "Moulded handgrip", "Thumb trim hat")
with bpy.data.libraries.load(str(source)) as (src, picked):
    picked.objects = [k for k in src.objects if k.startswith(carry) or k == "Aft overview"]
for ob in picked.objects:
    scene.collection.objects.link(ob)
rear = bpy.data.objects["Aft overview"]
fixed = [ob for ob in picked.objects if ob.name.startswith(("part_", "Studio floor"))]
assert {"part_00064", "part_01838", "part_01839"} <= {ob.name for ob in fixed}

cast = p.mat("Graphite enamel casting", .094, .39, .35)
case = p.mat("Folded warm-grey instrument shell", .145, .42, .32)
lining = p.mat("Liner under rolled flanges", .053, .61)
panel = p.mat("Charcoal integral faceplate", .037, .46, .12)
seal = p.mat("Black elastomer", .012, .81)
metal = p.mat("Machined pivot shoulder", .265, .30, .77)
metal_dark = p.mat("Axle oxide", .083, .31, .72)
cap = p.mat("Rotary grip compound", .054, .51)
glass = p.mat("Switched-off instrument glass", .008, .29, .03)
glass.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .20
lens = p.mat("Unlit smoked lenses", .079, .25)

def bevel(ob, width):
    b = ob.modifiers.new("Formed corner radius", "BEVEL")
    b.width, b.segments, b.limit_method = width, 3, "ANGLE"
    normals = ob.modifiers.new("Flat sheet normals", "WEIGHTED_NORMAL")
    normals.keep_sharp = True
    return ob

def transverse(name, stations, mat, radius=.55):
    """Closed member. Each station has y plus an ordered x-z profile."""
    return bevel(mesh_object(name, [[(x,y,z) for x,z in section] for y,section in stations],mat),radius)

def surround(face,name,w,h,inner_w,inner_h,centre_v,outer_r,depth,mat):
    """Open through the centre: rolled outer lip and recessed glass seat in one casting."""
    contours = [(w-1,h-1,outer_r-.4,0,-4.5), (w,h,outer_r,0,-3.8),
                (w,h,outer_r,0,.1),(w-.7,h-.7,outer_r-.3,0,.55),
                (inner_w+2.2,inner_h+2.2,1.8,centre_v,.55),
                (inner_w+.65,inner_h+.65,1.4,centre_v,-.15),
                (inner_w,inner_h,1.15,centre_v,-depth)]
    rings=[[face.point(i,v+j,d) for i,j in p.rounded_loop(cw,ch,r)] for cw,ch,r,v,d in contours]
    return mesh_object(name,rings,mat,False,False)

def fastener(f,u,v,d):
    f.turn("Captive flush screw",u,v,.73,[(d-.06,1),(d+.08,1),(d+.19,.82)],metal_dark,24)
    f.tile("Recess in head",u,v,.78,.19,.09,d+.17,d+.205,seal,.013)

def knob(f,u,v):
    f.turn("Encoder bearing and trim ring",u,v,5.2,[(.28,.9),(.59,1),(.94,1),(1.03,.92)],metal)
    f.turn("Grip on shaft",u,v,4.32,[(.95,.88),(1.4,1),(4.0,1),(4.65,.87)],cap,80,True)
    f.turn("Dish on encoder",u,v,3.43,[(4.61,1),(4.77,.96)],panel)
    f.tile("Rotary index",u,v+2.05,.5,1.75,.16,4.74,4.88,p.trim,.045)

# Lower structural rail remains against the foot of the original canopy. The bearing
# carriers bolt into this rail; the glass and side instruments sit in front of it.
rail=[(0,904,137,22,38),(73,902,136,24,37),(116,893,127,27,32),
      (161,877,117,29,23),(207,855,110,31,20),(236,841,101,22,15)]
p.fair("Main lower sill channel",[(-y,x,z,d,h) for y,x,z,d,h in rail[:0:-1]]+rail,case,1.6)
main=p.Face((847,0,118),0,17)
main.tile("Sealed instrument body",0,0,174.8,77.2,2.9,-10.5,-3.8,cast,1.2)
surround(main,"Removable instrument front",176,77.5,118.7,54.3,-.4,2.55,1.5,panel)
main.tile("Perimeter glass bond",0,-.4,119.1,54.7,1.3,-2.05,-1.51,seal)
main.tile("Primary optical glass",0,-.4,118,53.6,1.13,-1.52,-1.36,glass,.06)
wing_glass=[]
for s in (-1,1):
    for v in (18,-1,-20):
        knob(main,s*72.1,v)
    for v in (-34.7,34.7):
        fastener(main,s*83.6,v,.53)
main.tile("Recess for annunciator lenses",0,32.5,98,4.55,.88,.49,.72,seal)
for u in (-38,-22,-6,10,26,42):
    main.tile("Annunciator pocket",u,32.5,7.65,3.5,.51,.70,.86,cast)
    main.tile("Lens with power off",u,32.5,6.65,2.55,.4,.82,.99,lens,.07)
for i in range(5):
    u=(i-2)*15
    main.tile("Lower softkey seal",u,-32.5,10,3.15,.65,.5,.84,seal)
    main.tile("Lower softkey cap",u,-32.5,8.95,2.5,.45,.8,1.23,cap)
main.tile("Dark return below glare lip",0,39.5,173,3.5,.88,-11,3.1,seal,.38)
main.tile("Upper glare lip",0,41.65,174,5.3,1.28,-11.5,4.75,cast,.85)

# Real gaps between the fins articulate how the instrument is supported and cooled.
main.tile("Electronics tray below glass",0,-45.1,115,15.5,1.7,-12,-5.2,lining,.64)
for i in range(17):
    main.tile("Exposed heat sink fin",-51+3.55*i,-45.1,.92,13.8,.36,-5.3,.30,metal_dark,.21)
main.tile("Connector bay lid",34,-45,32,11,1.15,-5.25,-3.88,case)
for u in (21.3,46.7):
    fastener(main,u,-45,-3.89)

for s in (-1,1):
    # Pinned cheeks with a narrower foot and a broad head. Lathed shaft spans the
    # working gap between the display tongue and the outer fixed bearing.
    cheeks=[]
    for z,x,y,w,dep in [(59,838,119,19,21),(68,839,118,19.5,23),(91,843,116,19.5,24),
                          (123,848,110,20,25),(137,851,107,20.4,25),(146,852,105.4,20.5,24),
                          (150,853,104.8,20,21.8),(153,853.7,104.3,19.25,19),
                          (154.7,854,104,18.4,16),(155.5,854,104,18,13)]:
        cheeks.append([(x+a,s*(y+b),z) for a,b in p.rounded_loop(dep,w,3.25)])
    bevel(mesh_object("Cast bearing upright",cheeks,cast,False),.36)
    # Roll turned into the back face of the cheek, visible in the three-quarter view.
    section=[(832,59),(847,57),(899,78),(905,91),(896,99),(879,90),(843,72),(832,71)]
    transverse("Sill mounting shoe",[(s*112,section),(s*124,section)],case,1.0)
    px,pz=851.5,138
    for name,levels,mat in [
        ("Journal emerging from instrument",[(84,5.6),(85,7.0),(87.7,7.0),(88.1,6.8)],metal_dark),
        ("Bright machined bearing shoulder",[(88,6.8),(88.3,7),(90.7,7),(91,6.8)],metal),
        ("Pivot spindle",[(90.9,6.2),(95.2,6.2),(96.5,7.0),(100.2,7.0)],metal_dark),
        ("Outboard axle plug",[(115,5.4),(116.2,5.4),(116.6,4.9)],metal_dark)]:
        rod(name,[(px,s*y,pz) for y,r in levels],[r for y,r in levels],mat,56)
    # A radial clevis on the back of the faceplate actually contacts the planned journal.
    # A vertical split clamp bridges the display tongue to the turned journal.
    # The two machined shoulders sit proud of the sleeve, which reads end-on at the shoulder.
    cx,cy=849.2,s*89.5
    for name,levels,mat in [
        ("Lower clamp shoulder",[(124.0,3.6),(125.1,4.65),(127.1,4.65),(127.6,4.25)],metal_dark),
        ("Upright barrel clamp",[(127.2,4.1),(127.8,4.6),(148.1,4.6),(148.8,4.05)],metal_dark),
        ("Upper clamp shoulder",[(146.4,4.55),(147.1,4.85),(149.1,4.85),(150.2,3.7)],metal)]:
        rod(name,[(cx,cy,z) for z,r in levels],[r for z,r in levels],mat,48)
    tab=p.Face((854,s*86.8,138),0,17)
    tab.tile("Instrument side mounting tongue",0,0,6,21,1.6,-4.2,1.8,cast)
    for z,x,y in [(65,840,118),(77,841,117)]:
        rod("Flanged shoe retainer",[(x,s*(y+8.7),z),(x,s*(y+10.5),z)],[2.15,1.95],metal_dark,24)

    f=p.Face((839,s*180,104.5),-s*20,41)
    # Form the bay around its instrument opening. The forward folded flange and the
    # tray share the lower edge of the aperture, so the deck cannot pass through glass.
    surround(f,"Formed side bay around equipment opening",112,48.5,100.8,40.5,0,3.15,2.2,case)
    rings=[]
    for u,reach in [(-55.5*s,8),(-51*s,13),(-34*s,19),(29*s,18),(50*s,12),(55.5*s,7)]:
        sill=f.point(u,-23,0)
        fore=f.point(u,-23,0)
        fore[0]-=reach
        fore[2]-=reach*.17
        base=f.point(u,8,-13)
        outer=[sill, fore+[0,0,.2], fore+[-1,0,-.9], fore+[0,0,-2.8],
               fore+[4.2,0,-6.3],base+[0,0,-6],base,f.point(u,-22,-5)]
        rings.append(outer)
    bevel(mesh_object("Folded lower ledge of side bay",rings,case),.42)
    f.tile("Secondary equipment chassis",0,0,100,39.5,2.25,-9.2,-3.7,cast,.9)
    surround(f,"Secondary display rebated frame",100.5,40,90.7,30.3,-.3,2.0,1.15,cast)
    f.tile("Secondary glass seal",0,-.3,91,30.7,1.2,-1.6,-1.14,seal)
    wing_obj=f.tile("Secondary optical glass",0,-.3,90,29.6,.95,-1.16,-1.02,glass,.06)
    wing_glass.append((f,wing_obj.name))
    f.tile("Formed upper edge of display",0,19.8,101.7,3.1,.8,-8.9,2.3,case,.46)
    for u in (-47.5,47.5):
        fastener(f,u,-17.2,.5)
    for u in (-35,35):
        anchor=f.point(u,-6,-11)
        x,y,z=anchor
        profile=[(x-2,z+2),(x+9,z+5),(892,z+3),(895,z-4),(x+18,z-7),(x,z-6)]
        transverse("Side display saddle to sill",[(y-2,profile),(y+2,profile)],cast,.55)
    for u in (-22,22):
        pos=f.point(u,-23,0)
        pos[0]-=8
        pos[2]-=1.35
        deck=p.Face(pos,0,80)
        deck.tile("Flush switch insert",0,0,19,7,.8,-.75,.35,panel)
        for button in (-5.7,0,5.7):
            deck.tile("Switch lip",button,0,3.9,3.8,.44,.34,.65,lining)
            deck.tile("Finger key",button,0,3.15,3.05,.45,.63,1.12,cap)

    # The original E2 hand controllers retain their position. Their support is now a
    # short pod on a low, dog-legged bulkhead outrigger, separate from the screen bank.
    pod=[]
    for x,y,w,z,h in [(742,46,14,97,5),(750,47.4,21,99,7.8),(766,51,26,101.7,11),
                       (781,56,29,105.7,13),(790,62,27,106,15),(795,66,21,104,13)]:
        lip=min(2.1,w*.14)
        sec=[(-w/2,0),(-w/2+lip,.22),(-w/2+lip+.8,-.7),(w/2-lip-.8,-.7),
             (w/2-lip,.22),(w/2,0),(w/2,-h*.55),(w/2-3,-h),(-w/2+3,-h),(-w/2,-h*.6)]
        pod.append([(x,s*(y+dy),z+dz) for dy,dz in sec])
    bevel(mesh_object("Hand controller pocket",pod,case),.62)
    support=[]
    for y,x,z,d,h in [(50,765,92,20,6),(60,771,87,24,7),(70,785,77,22,8),
                       (84,803,71,22,9),(106,822,67,20,10),(130,837,71,18,9),(153,846,80,17,6)]:
        support.append((s*y,[(x+a,z+b) for a,b in p.rounded_loop(d,h,1.8)]))
    transverse("Return beam beneath hand controller",support,cast,.52)
    rest=p.Face((751,s*47,98.4),-s*19,77)
    rest.tile("Inset wrist support",0,0,12,9.5,2.5,-1.4,1.45,p.rubber,.85)
    switch=p.Face((783,s*57.7,106),-s*16,76)
    switch.tile("Removable guarded switch insert",0,0,15.5,6.8,.95,-1,.65,panel)
    for u in (-4.4,0,4.4):
        switch.tile("Rocker seating",u,0,2.9,4.45,.5,.62,.92,seal)
        switch.tile("Rocker cap",u,0,2.1,3.35,.45,.9,1.64,cap)

def camera(name,pos,target,hfov):
    d=bpy.data.cameras.new(name)
    d.sensor_fit="HORIZONTAL"
    d.angle=math.radians(hfov)
    d.clip_end=2000
    ob=bpy.data.objects.new(name,d)
    scene.collection.objects.link(ob)
    ob.location=pos
    ob.rotation_euler=(Vector(target)-ob.location).to_track_quat("-Z","Y").to_euler()
    return ob

frontal=camera("Reference framing",p.cam.location,(847,0,119),128)
quarter=camera("Elevated oblique",(636,-138,212),(844,0,113),81)
overview=camera("Whole bank aft",rear.location,(823,0,118),96)
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.22,.24,.255,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value=.54
p.light("Overhead strip",(808,-14,271),(843,0,130),260000,120)
p.light("Instrument strip grazing from port",(737,133,175),(853,0,116),105000,95)
scene.render.film_transparent=False
scene.render.resolution_x,scene.render.resolution_y=1440,810
scene.cycles.samples=18
scene.camera=overview
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/"K01-reference-bank.blend"),compress=True)
for name,cam in [("front",frontal),("rear",overview),("quarter",quarter),("pilot",p.cam)]:
    scene.camera=cam
    scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)

def blender_point(v):
    return Vector((v[0],-v[1],v[2]))

def projected(cam,point):
    uv=world_to_camera_view(scene,cam,blender_point(point))
    return [round(1440*uv.x,2),round(810*(1-uv.y),2)]

check={}
deps=bpy.context.evaluated_depsgraph_get()
for cam in (p.cam,overview,frontal):
    blocked=[]
    for u in range(-55,56,5):
        for v in range(-24,25,4):
            ray=blender_point(main.point(u,v-.4,-1.36))-cam.location
            hit,_,_,_,obj,_=scene.ray_cast(deps,cam.location,ray.normalized(),distance=ray.length+.2)
            if not hit or obj.name!="Primary optical glass":
                blocked.append([u,v,obj.name if hit else None])
    wings={}
    for face,ident in wing_glass:
        misses=[]
        for u in range(-42,43,7):
            for v in range(-13,14,2):
                ray=blender_point(face.point(u,v-.3,-1.02))-cam.location
                hit,_,_,_,obj,_=scene.ray_cast(deps,cam.location,ray.normalized(),distance=ray.length+.2)
                if not hit or obj.name!=ident:
                    misses.append([u,v,obj.name if hit else None])
        wings[ident]={"targets":182,"blocked":misses}
    check[cam.name]={"targets":299,"blocked":blocked,"wingGlass":wings}
edges=[projected(frontal,main.point(u,v-.4,-1.36)) for u,v in [(-59,0),(59,0),(0,26.8),(0,-26.8)]]
(out/"framing.json").write_text(json.dumps(dict(glassCm=[118,53.6],frontGlass=edges,sight=check),indent=2))
scene.camera=p.cam
for o in fixed:
    o.hide_render=True
scene.render.film_transparent=True
scene.cycles.samples=3
scene.render.filepath=str(out/"aperture-mask.png")
bpy.ops.render.render(write_still=True)
