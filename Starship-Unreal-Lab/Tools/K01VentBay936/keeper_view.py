"""Detail of the hidden keeper from the real isolated mesh, for checking the undercut."""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent))
from scan import g,out
import bpy,json,numpy as np
from mathutils import Vector
from math import sin,radians
mroot=out
review=out.parent/'review';review.mkdir(exist_ok=True)
rows=json.loads((out/'manifest.json').read_bytes())['parts']
def src(name):
    k='SM_K01_Vent936'+name;r=rows[k]
    return np.array(g.io.read_surface(g.io.source.batch_models(out/r['fbx'],{k})[k],100,np.array(r['pivotCm'])).faces)[:,:,:3]
def make(name,tris,color):
    me=bpy.data.meshes.new(name);v=tris.reshape(-1,3);me.from_pydata(v.tolist(),[],np.arange(len(v)).reshape(-1,3).tolist());me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,1.);ob.data.materials.append(mat)
    return ob
s=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
tray=src('Tray');dogs=src('Dogs')
def select(a,x0,x1,y0,y1,z0,z1):
    return a[((a.min(1)>=[x0,y0,z0])&(a.max(1)<=[x1,y1,z1])).all(1)]
# Cut away the camera-side cheek. Cap the transverse spindle at the section.
ear=select(tray,-113.5,-111,-255,-248,310,321)
hook=select(dogs,-111.5,-106.5,-254,-242,311,322)
hook=hook[np.isclose(np.abs(hook[:,:,0]+109),2.15,atol=.002).all(1)]
assert len(ear)>70 and len(hook)>10
make('Fixed keeper cheek',ear,(.35,.37,.32))
ob=make('Sliding catch',hook,(.74,.69,.51))
crosspin=select(tray,-113.6,-104.4,-252,-249,312,320)
sel=(crosspin[:,:,0].max(1)-crosspin[:,:,0].min(1)>7)|(np.ptp(crosspin[:,:,0],axis=1)<.001)
crosspin=crosspin[sel & ((crosspin[:,:,0].min(1)<-113.4)|(crosspin[:,:,0].max(1)>-104.6))]
assert len(crosspin)>16
make('Keeper pin',crosspin,(.40,.51,.55))
cd=bpy.data.cameras.new('Section camera');cam=bpy.data.objects.new('Section camera',cd);s.collection.objects.link(cam);s.camera=cam
target=Vector((-109,-248.3,315.4));cam.location=target+Vector((31.,-12.,6.));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cd.type='ORTHO';cd.ortho_scale=21;s.render.engine='BLENDER_WORKBENCH'
s.display.shading.light='STUDIO';s.display.shading.color_type='MATERIAL';s.display.shading.show_shadows=True
s.display.shading.show_cavity=True;s.display.shading.cavity_type='WORLD';s.display.shading.background_type='WORLD'
s.world=bpy.data.worlds.new('Slate');s.world.color=(.052,.06,.066)
s.render.resolution_x=550;s.render.resolution_y=340;s.render.resolution_percentage=100
for name,travel in (('seated',0),('released',7.2*sin(radians(50)))):
    ob.location.y=travel;s.render.filepath=str(review/(name+'.png'));bpy.ops.render.render(write_still=True)

