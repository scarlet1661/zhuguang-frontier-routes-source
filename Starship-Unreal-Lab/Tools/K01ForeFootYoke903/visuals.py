"""Render on the actual previous studio, persistent articulated source and comparison cameras."""
import bpy,sys,math
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from assembly import OUT,build,motion,bay
s=bpy.context.scene; REV=OUT/'review';REV.mkdir(exist_ok=True,parents=True)
cam=s.camera
old=bpy.data.collections['901 · folding fork'];old.hide_render=True;old.hide_viewport=True
for ob in list(old.objects):bpy.data.objects.remove(ob,do_unlink=True)
old.name='A · load yoke'
old.hide_render=False;old.hide_viewport=False
D=np.diag([1.,-1.,1.])
def world(p):return (np.array(p)-[525,180,-95])*[.01,-.01,.01]
def add(k,t,slots):
    loc=(t.reshape(-1,3)*[.01,-.01,.01]).round(7)
    vs,fx=np.unique(loc,axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new(k+' · A');mesh.from_pydata(vs.tolist(),[],fx.reshape(-1,3)[:,::-1].tolist());mesh.update()
    ob=bpy.data.objects.new(k,mesh);old.objects.link(ob)
    for nm in ['Blade · satin coated alloy','Sliding jackets','Dark jackets','Laminated shoe','Door inside']:
        mesh.materials.append(bpy.data.materials[nm])
    mesh.polygons.foreach_set('material_index',slots.astype(np.int32))
    ob.rotation_mode='QUATERNION';return ob
group={k:add(k,t,slots) for k,(t,slots) in build().items()}
for n in range(81):
    for k,(r,x) in motion(n/80).items():
        o=group[k];q=Matrix((D@r@D).tolist()).to_quaternion();q.make_compatible(o.rotation_quaternion)
        o.rotation_quaternion=q;o.location=world(x)
        o.keyframe_insert(data_path='rotation_quaternion',frame=n+1);o.keyframe_insert(data_path='location',frame=n+1)
def view(target,vec,width):
    aim=Vector(world(target));cam.location=aim+Vector(vec).normalized()*4.5;cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width
def setshow(coll,on):c=bpy.data.collections[coll];c.hide_render=not on;c.hide_viewport=not on
def context(mode,ground):
    setshow('Installed shell around well',mode=='full');setshow('Section through far half of well',mode=='cut')
    setshow('Hangar floor datum',ground)
    for k in ['DoorOut','DoorIn']:group[k].hide_render=mode=='isolated';group[k].hide_viewport=mode=='isolated'
def shot(name):
    s.render.filepath=str(REV/(name+'.png'));bpy.ops.render.render(write_still=True)
s.cycles.samples=18
s.frame_set(81);context('full',True)
cam.data.type='PERSP';cam.data.sensor_fit='HORIZONTAL';cam.data.lens=36/(2*math.tan(math.radians(19)))
p,y=map(math.radians,[3.877082,-118.699002]);cam.location=world([730,655,-118])
cam.rotation_euler=Vector([math.cos(p)*math.cos(y),-math.cos(p)*math.sin(y),math.sin(p)]).to_track_quat('-Z','Y').to_euler()
shot('side')
context('isolated',True);view([516,180,-100],[.05,-1,.12],2.92);shot('mechanism')
view([513,180,-103],[-.65,.93,.25],3.04);shot('back')
view([514,180,-103],[-.57,-1,.19],3.0);shot('concept-angle')
context('cut',False);s.frame_set(1);view([561,180,-50],[.35,-.62,.92],2.14);shot('stowed')
context('full',False);view([561,180,-60],[.3,-.43,-1],2.2);shot('closed')
context('cut',False);s.frame_set(81);view([516,180,-95],[.18,-1,.27],3.15)
s.render.filepath='//review/';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'K01-Forefoot-A.blend'))
