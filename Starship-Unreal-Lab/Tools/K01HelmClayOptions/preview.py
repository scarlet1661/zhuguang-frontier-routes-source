"""Four design-study foregrounds, in K01 ship centimetres and the recorded pilot camera."""
from pathlib import Path
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Vector

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01HelmClayOptions"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(LAB / "Tools/PilotSeat756"))
from sections import mesh_object
sys.path.insert(0, str(Path(bpy.utils.resource_path("LOCAL")) / "scripts/addons_core/io_scene_fbx"))
import fbx2json

capture = LAB / "Automation/Evidence/K01PilotSeatStudy/open-frame-b2/shipping/after/1080"
sample = next(s for s in json.loads((capture / "captures.json").read_bytes())["samples"] if s["file"] == "pilot-eye.png")
assert sample["cameraLocal"] == "X=725.000 Y=0.000 Z=187.000" and sample["seated"] and sample["fov"] == 76
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 18
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1440, 810
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.world = bpy.data.worlds.new("Grey studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.42,.42,.42,1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = .5

def mat(name, tone, rough=.55, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes.get("Principled BSDF")
    n.inputs["Base Color"].default_value = (tone,tone,tone,1)
    n.inputs["Roughness"].default_value = rough
    n.inputs["Metallic"].default_value = metal
    return m

shell, trim, body, well = mat("Folded shell",.28),mat("Machined edge",.37,.38,.25),mat("Equipment enclosure",.12),mat("Dark socket",.045)
rubber, screen, key = mat("Button rubber",.078),mat("Switched-off screen",.019,.33),mat("Switch cap",.22)

def light(name, pos, target, power, size):
    d = bpy.data.lights.new(name,"AREA")
    d.energy,d.shape,d.size = power,"DISK",size
    o = bpy.data.objects.new(name,d)
    scene.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()

light("Port roof softbox",(735,98,290),(843,0,145),330000,140)
light("Starboard fill",(780,-136,230),(850,0,148),115000,100)
light("Reflected sill light",(930,34,220),(852,0,143),165000,85)
d = bpy.data.cameras.new("Logged pilot eye")
d.type,d.sensor_fit,d.angle = "PERSP","HORIZONTAL",math.radians(sample["fov"])
d.clip_end = 2000
cam = bpy.data.objects.new("K01 normal seated view",d)
scene.collection.objects.link(cam)
cam.location=(725,0,187)
cam.rotation_euler=Vector((1,0,0)).to_track_quat("-Z","Y").to_euler()
scene.camera=cam

def rounded_loop(w,h,r):
    loop=[]
    for su,sv,start in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)]:
        for a in np.linspace(start,start+90,7):
            rad=math.radians(a)
            loop.append((su*(w/2-r)+r*math.cos(rad),sv*(h/2-r)+r*math.sin(rad)))
    return loop

class Face:
    def __init__(self, centre, yaw=0, slope=15):
        y,t=np.deg2rad([yaw,slope])
        self.c=np.array(centre)
        self.u=np.array([np.sin(y),np.cos(y),0])
        self.v=np.array([np.cos(y)*np.sin(t),-np.sin(y)*np.sin(t),np.cos(t)])
        self.n=-np.cross(self.u,self.v)
    def point(self,u,v,depth):
        return self.c + self.u*u + self.v*v + self.n*depth
    def tile(self,name,u,v,w,h,r,d0,d1,m,bev=.23):
        b=min(bev,(d1-d0)*.45,r*.6)
        rings=[[self.point(u+i,v+j,depth) for i,j in rounded_loop(w-2*sh,h-2*sh,max(.04,r-sh))]
               for sh,depth in ((b,d0),(0,d0+b),(0,d1-b),(b,d1))]
        return mesh_object(name,rings,m,True)
    def turn(self,name,u,v,r,levels,m,sides=48,knurl=False):
        rings=[]
        for depth,ratio in levels:
            ring=[]
            for i in range(sides):
                a=i*math.tau/sides
                rr=r*ratio*(.95 if knurl and i%2 else 1)
                ring.append(self.point(u+rr*math.cos(a),v+rr*math.sin(a),depth))
            rings.append(ring)
        return mesh_object(name,rings,m,not knurl)

def fair(name, stations, m, radius=.7):
    # Each station is a transverse section of the same rolled or folded skin.
    rings=[]
    for y,x,z,depth,height in stations:
        section=rounded_loop(depth,height,min(radius,height*.42,depth*.42))
        rings.append([(x+u,y,z+v-height/2) for u,v in section])
    return mesh_object(name,rings,m,True)

def wings(name, profile, m, radius):
    for sign in (-1,1):
        fair(name,[(sign*y,x,z,d,h) for y,x,z,d,h in profile],m,radius)

def display(f,w,h,fr=2.2,kind="flat"):
    # Three solids share a tilted layout plane: chassis, front seal and glass.
    f.tile("Display chassis",0,0,w,h,3.0,-7.0,0,body,1.1)
    f.tile("Glazing gasket",0,.3,w-2*fr,h-2*fr,1.75,0,.45,well,.16)
    f.tile("Unlit glass",0,.3,w-2*fr-1.15,h-2*fr-1.15,1.35,.42,.62,screen,.07)
    if kind=="pinned":
        for side in (-1,1):
            for sy in (-1,1):
                f.turn("Flush screen retainer",side*(w/2-1.7),sy*(h/2-1.7),.72,
                       [(0,1),(.25,1),(.36,.8)],trim)

def controls(f,kind):
    if kind=="dial":
        f.tile("Instrument inset",0,0,22,17,2.5,-3,.25,well,.7)
        f.turn("Encoder socket",-2,0,6.3,[(.22,1),(.7,1),(1,.95)],trim)
        f.turn("Fluted trim wheel",-2,0,5.5,[(.8,.92),(1.3,1),(2.8,1),(3.3,.9)],body,96,True)
        f.turn("Wheel cap",-2,0,4.6,[(3.25,1),(3.52,.96)],key)
        f.tile("Thumb index",-2,3.1,.8,1.8,.28,3.49,3.66,trim)
        for v in (-3,3): f.turn("Small side keys",7,v,1.25,[(.25,1),(.75,.9)],key)
    elif kind=="keys":
        f.tile("Recessed keywell",0,0,22,12,1.5,-3,.4,well)
        for u in (-6.1,0,6.1):
            f.tile("Protected rocker",u,0,4.5,6,.65,.35,1.75,key,.42)
            f.tile("Lip on rocker",u,-1.8,3.1,.56,.22,1.73,1.95,trim)
    else:
        f.tile("Return display",0,0,29,16,1.8,-3,.25,body)
        f.tile("Unlit secondary",0,0,25.7,12.6,1.0,.24,.53,screen,.08)

def stock():
    manifest=json.loads((LAB/"SourceData/import-manifest.json").read_bytes())
    rows={r["id"]:r for r in manifest["parts"] if 76<=int(r["id"][5:])<=145}
    tree,_=fbx2json.parse(str(LAB/"SourceData/FBX/batch_000.fbx"),use_namedtuple=True)
    for g in next(o for o in tree.elems if o.id==b"Objects").elems:
        if g.id!=b"Geometry":continue
        name=g.props[1].split(b"\0")[0].decode()
        if name not in rows:continue
        row=rows[name]
        v=np.asarray(next(e for e in g.elems if e.id==b"Vertices").props[0]).reshape(-1,3)*100+np.array(row["origin"])*(1,-1,1)
        raw=np.asarray(next(e for e in g.elems if e.id==b"PolygonVertexIndex").props[0])
        faces=np.where(raw<0,-1-raw,raw).reshape(-1,3)
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(v.tolist(),[],faces.tolist())
        mesh.update()
        ob=bpy.data.objects.new(name,mesh)
        scene.collection.objects.link(ob)
        idx=int(name[5:])
        mesh.materials.append(screen if idx in (88,121) else (trim if idx in (87,120) else (shell if idx in (76,89,95,100,106) else body)))

def trunnion():
    display(Face((850,0,134),0,16),90,58,2.8,"pinned")
    fair("Recessed cable well behind screen",[(-52,877,164.8,5,26),(52,877,164.8,5,26)],well,1)
    # Each shell grows inward from the side sill and cups the main display end.
    wings("Cast trunnion cheek",[(42,863,158,14,32),(47,861,165,19,42),(53,858,165.3,22,48),
          (61,857,161,26,44),(74,862,153,24,40),(100,876,146,24,40),(171,890,144,30,40)],shell,3.0)
    wings("Rolled sill",[(0,876,165.5,10,3),(41,876,165.5,10,3),(55,875,165.2,10,4),
          (75,878,151,12,4),(116,889,148,13,4),(184,897,146,13,4)],body,1.3)
    for side in (-1,1):
        # Canted bearing covers are visible just outside the display.
        f=Face((843,side*53.8,153.4),-side*12,15)
        f.turn("Cast bearing boss",0,0,8.15,[(-11,.85),(-3,1),(-1.8,1)],shell)
        f.turn("Fixed bearing housing",0,0,7.8,[(-4,.88),(-1,1),(1,1),(1.5,.92)],trim)
        f.turn("Bearing ring",0,0,6.45,[(1.48,1),(2.05,.98)],well)
        f.turn("Pivot end",0,0,4.7,[(2,.97),(2.6,1),(3,.87)],body)
        f.turn("Axle cap",0,0,1.9,[(2.95,1),(3.15,.95)],trim)
        for angle in (40,160,280):
            a=math.radians(angle)
            f.turn("Bearing retainer screw",6.95*math.cos(a),6.95*math.sin(a),.44,
                   [(1.45,1),(1.58,.98)],well,16)
        panel=Face((839,side*77,143),-side*24,32)
        panel.tile("Recessed side control box",0,0,37,26,2.9,-9,0,body,.9)
        controls(panel,"keys" if side<0 else "dial")

def wrap():
    # One continuous deep brow above three inset instruments.
    half=[(0,865,166.8,13,3.2),(35,865,166.8,13,3.2),(49,865,166.3,13,3.3),
          (57,863,164.0,14,3.5),(65,859,160,15,4),(77,851,155.5,16,4.5),
          (94,839,152.2,17,4.7),(116,821,149,18,4.8),(160,809,146,20,5)]
    whole=[(-y,x,z,d,h) for y,x,z,d,h in half[:0:-1]]+half
    fair("One-piece wraparound glare eyebrow",whole,shell,1.35)
    fair("Brow underside shadow reveal",[(y,x+.8,z-h+.3,d-2,2.5) for y,x,z,d,h in whole],well,.78)
    fair("Backplane",[(y,x+6.5,z-1,d+1.0,43) for y,x,z,d,h in whole],body,2.1)
    display(Face((851,0,136.8),0,24),102,49,2.05)
    for side in (-1,1):
        panel=Face((852,side*67.2,143.9),-side*26,33)
        panel.tile("Wrapped instrument cassette",0,0,32,25,2.8,-8,0,shell,.8)
        controls(panel,"secondary" if side>0 else "keys")
        f=Face((837,side*86,138.2),-side*37,45)
        if side>0:
            controls(f,"dial")
        else:
            f.tile("Left wrist landing",0,0,19,8,3.3,-3,.45,rubber,.55)

def cargo():
    # A stepped left-hand loading desk and a taller right-hand navigation stack.
    fair("Lower fixed forward bulkhead", [(-172,893,146,18,45),(-103,883,146,20,45),
         (-67,877,153,20,45),(-26,868,161,18,45),(25,868,161,18,45),
         (65,876,156,20,45),(102,881,146,20,45),(172,894,146,22,45)],shell,2.5)
    display(Face((843,0,130),0,28),79,49,2.4,"pinned")
    fair("Inset main display sill", [(-44,854,156.7,12,5.5),(-36,855,158.5,12,5.5),
         (34,855,158.5,12,5.5),(42,855,157.0,12,5.5)],body,1.25)
    f=Face((844,-62,140),25,48)
    f.tile("Cargo desk casting",0,0,46,33,4.6,-9,0,shell,1.35)
    f.tile("Desk inset plate",0,0,40,26.5,2.5,0,.6,body)
    f.turn("Cargo controller dish",1,2,8,[(.6,1),(1.1,.99)],well)
    f.turn("Cargo controller rolled ball",1,2,5.8,[(1.05,.93),(2.9,1),(4.6,.93),(6,.76),(7.2,.43),(7.45,.09)],trim)
    for u in (-13,14):
        f.tile("Palm rail",u,0,3.7,14,1.72,.5,2.1,rubber,.62)
    nav=Face((847,63,145.1),-28,20)
    nav.tile("Navigation cabinet",0,0,38,33,3.2,-10,0,body,1.3)
    nav.tile("Upper recessed MFD",0,4,31,18,1.35,.05,.42,well)
    nav.tile("Navigation glass",0,4,28.8,15.8,1,.41,.64,screen,.1)
    for u in (-10,-4,2):
        nav.tile("Navigation function key",u,-10,4.4,2.5,.55,0,1,key)
    nav.turn("Range knob",11,-9,3.8,[(.1,.9),(.55,1),(2.3,1),(2.8,.9)],trim,64,True)
    for k,profile in [("Cargo return",[(-150,896,146,15,38),(-89,895,147,14,33),(-72,890,151,14,34),(-48,887,153,14,38)]),
                      ("Navigation return",[(44,888,155,13,38),(63,888,161,13,38),(81,891,158,14,38),(150,897,146,16,38)])]:
        fair(k,profile,shell,2.1)
    for ob in scene.objects:
        if ob.type=="MESH":ob.location.z-=1.4

builders={"stock":stock,"A":trunnion,"B":wrap,"C":cargo}
if __name__ == "__main__":
    for version in (sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else builders):
        for ob in list(scene.objects):
            if ob.type=="MESH":bpy.data.objects.remove(ob,do_unlink=True)
        builders[version]()
        scene.render.filepath=str(OUT/(version+"-foreground.png"))
        bpy.ops.render.render(write_still=True)
