"""Two close views per assembly from the FBX meshes, with stationary hardware for context."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from math import radians,sin
from mathutils import Vector,Matrix
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
from K01ServiceLadder930.geometry import io
ev=here.parents[1]/'Automation/Evidence';out=ev/here.name;dest=out/'review';dest.mkdir(exist_ok=True)
dirs=[ev/k/'model' for k in ('K01RoofService935','K01VentBay936','K01VentService937',here.name)]
rows={k:(d,r) for d in dirs for k,r in json.loads((d/'manifest.json').read_bytes())['parts'].items()}
def load(n):
    key='SM_K01_'+n
    d,r=rows[key];m=io.read_surface(io.source.batch_models(d/r['fbx'],{key})[key],100,np.array(r['pivotCm']))
    return np.array(m.faces)[:,:,:3]
def cut(a,lo,hi):
    return a[((a.min(1)>lo)&(a.max(1)<hi)).all(1)]
def rot(a,c,axis,deg): return (a-c)@np.array(Matrix.Rotation(radians(deg),3,Vector(axis))).T+c
r=json.loads((dirs[1]/'rig.json').read_bytes());O,A,B,P,H,C=[np.array(r[k]) for k in ('shaft','shaftAxis','rodPin','motorPin','hinge','latch')]
pan=load('Vent936Tray');cart=load('Vent937Cartridge')
def view(name,pieces,target,delta,size):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    for i,(vertices,tone) in enumerate(pieces):
        m=bpy.data.meshes.new(str(i));p=vertices.reshape(-1,3);m.from_pydata(p.tolist(),[],np.arange(len(p)).reshape(-1,3).tolist());m.update()
        o=bpy.data.objects.new(str(i),m);s.collection.objects.link(o);o.color=(tone,tone,tone,1)
    cd=bpy.data.cameras.new('view');cam=bpy.data.objects.new('view',cd);s.collection.objects.link(cam);s.camera=cam
    cam.location=Vector(target)+Vector(delta);cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cd.type='ORTHO';cd.ortho_scale=size
    s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='STUDIO';s.display.shading.color_type='OBJECT'
    s.display.shading.show_shadows=True;s.display.shading.show_cavity=True;s.display.shading.cavity_type='WORLD';s.display.shading.background_type='WORLD'
    s.world=bpy.data.worlds.new('slate');s.world.color=(.055,.062,.067)
    s.render.resolution_x=520;s.render.resolution_y=360;s.render.resolution_percentage=100
    s.render.filepath=str(dest/(name+'.png'));bpy.ops.render.render(write_still=True)

lparts=[(load('Roof935Cover'),.50),(load('Vent936Dogs'),.74),(load('Vent936Cam'),.56),(load('Vent936Pinion'),.36),(load('Vent936Guides'),.42)]
view('grey-lid',lparts,(-85,-216,322),(-7,-24,-130),96)
view('grey-cam',lparts,(-85,-242,317),(14,-19,-23),25)
for stage,degrees in [('rest',0),('turned',-14.5)]:
    pin=rot(B,O,A,degrees);align=np.array(Vector(B-P).rotation_difference(Vector(pin-P)).to_matrix()).T
    rocker=cut(load('Vent936Rotor'),[-130,-231,300],[-103,-205,325])
    fixed=cut(pan,[-130,-230,303],[-119,-209,323])
    items=[(rot(rocker,O,A,degrees),.37),((load('Vent936Rod')-B)@align+pin,.70),((load('Vent936Motor')-P)@align+P,.5),(fixed,.60)]
    view('grey-'+stage,items,(-111,-225,313),(46,-18,20),49)
socket=cut(pan,[-75.5,-231,308],[-56.4,-212.5,315])
view('grey-grip',[(cart,.55)],(-66,-222,314),(17,-35,18),23)
view('grey-socket',[(socket,.42),(cart+[0,0,10],.65)],(-66,-222,319),(-25,-40,17),43)

