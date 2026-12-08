"""Assembled and sectional views of the checked triangles; editable motion in Blender."""
from pathlib import Path
import math,sys
import bpy,numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from model import OUT,bay,gear,pose
import section as st
scene=st.s;cam=st.cam
REV=OUT/'review';REV.mkdir(exist_ok=True)
scene.cycles.samples=12
scene.render.resolution_x=1280;scene.render.resolution_y=720
scene.render.resolution_percentage=100
scene.frame_start=1;scene.frame_end=81;scene.render.fps=24
def coll(name):
    c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
live=coll('901 · folding fork');old=coll('900 · telescoping baseline')
shell=coll('Installed shell around well');cut=coll('Section through far half of well')
mats=[st.material('Blade · satin coated alloy',(.45,.49,.46),.35),st.silver,st.grey,st.sole,st.door]
B=np.diag([1.,-1.,1.])
def newbody(k,t,m,collection):
    local=(t.reshape(-1,3)*[.01,-.01,.01]).round(7)
    vs,ix=np.unique(local,axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new(k);mesh.from_pydata(vs.tolist(),[],ix.reshape(-1,3)[:,::-1].tolist());mesh.update()
    obj=bpy.data.objects.new(k,mesh);collection.objects.link(obj)
    for mat in mats:mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index',np.asarray(m,dtype=np.int32))
    obj.rotation_mode='QUATERNION'
    return obj
def setpose(o,trans,f=None):
    r,p=trans;quat=Matrix((B@r@B).tolist()).to_quaternion()
    quat.make_compatible(o.rotation_quaternion)
    o.rotation_quaternion=quat;o.location=st.world(p)
    if f:
        o.keyframe_insert(data_path='rotation_quaternion',frame=f)
        o.keyframe_insert(data_path='location',frame=f)
data=gear()
objects={k:newbody(k,t,m,live) for k,(t,m) in data.items()}
for f in range(1,82):
    for k,v in pose((f-1)/80).items():setpose(objects[k],v,f)
scene.timeline_markers.new('Belly closed',frame=1);scene.timeline_markers.new('Doors open',frame=19)
scene.timeline_markers.new('Ground contact',frame=81)
base=bay.motion(1)
for k,t in dict(np.load(bay.OUT/'groups.npz')).items():
    idx=4 if k.startswith('Door') else 3 if k=='Shoe' else 2 if k=='Mount' or int(k[-1])%2 else 1
    setpose(newbody('900 '+k,t,np.repeat(idx,len(t)),old),base[k])
def move(ob,c):
    if ob:
        for x in list(ob.users_collection):x.objects.unlink(ob)
        c.objects.link(ob)
sur=bay.surroundings()
for k,t in sur.items():
    planes=[(0,310,1),(0,730,-1),(1,98,1),(1,295,-1),(2,-163.4,1),(2,-18,-1)]
    if k in ('part_02218','part_02219'):continue
    move(st.draw(k,t,st.shell,planes),shell)
    if k=='part_02484':
        move(st.draw('Far lip · cutaway',t,st.shell,[(0,501,1),(0,621,-1),(1,128,1),(1,141,-1),(2,-70,1),(2,-38,-1)]),cut)
floor=coll('Hangar floor datum')
floorpoly=np.array([[[0,-230,-163.51],[1020,-230,-163.51],[1020,800,-163.51],[0,800,-163.51]]])
move(st.draw('Ground datum',floorpoly,st.material('Floor',(.26,.28,.27)),[]),floor)
def show(c,visible):c.hide_render=not visible;c.hide_viewport=not visible
def setup(state,context,on_ground):
    show(live,state=='new');show(old,state=='old')
    show(shell,context=='hull');show(cut,context=='cut');show(floor,on_ground)
    for name in ('DoorIn','DoorOut'):
        objects[name].hide_render=context=='none'
        objects[name].hide_viewport=context=='none'
def clientcam():
    cam.data.type='PERSP';cam.data.sensor_fit='HORIZONTAL';cam.data.lens=36/(2*math.tan(math.radians(19)))
    p,y=map(math.radians,[3.877082,-118.699002])
    direction=Vector([math.cos(p)*math.cos(y),-math.cos(p)*math.sin(y),math.sin(p)])
    cam.location=st.world([730,655,-118]);cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
def ortho(target,ray,width):
    aim=Vector(st.world(target));cam.location=aim+Vector(ray).normalized()*4.5
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width
def shot(name):
    if '--' in sys.argv and name not in sys.argv[sys.argv.index('--')+1:]:return
    scene.render.filepath=str(REV/(name+'.png'));bpy.ops.render.render(write_still=True)
for state in ('old','new'):
    setup(state,'hull',True);scene.frame_set(81);clientcam();shot('side-'+state)
setup('new','none',True);ortho([510,180,-100],[-.76,-1,.14],3.12);shot('three-quarter')
setup('new','cut',False);scene.frame_set(1);ortho([561,180,-50],[.36,-.62,.91],2.14);shot('stowed')
scene.frame_set(52);ortho([532,180,-80],[.25,-1,.35],2.18);shot('moving')
setup('new','hull',False);scene.frame_set(1);ortho([561,180,-60],[.3,-.43,-1],2.20);shot('closed')
setup('new','cut',False);scene.frame_set(81);ortho([510,180,-100],[-.76,-1,.14],3.12)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA'
scene.render.filepath='//review/';bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'K01-wide-arm-grey.blend'))
