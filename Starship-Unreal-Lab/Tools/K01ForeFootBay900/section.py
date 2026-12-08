"""Cut a starboard section through the measured belly and the exact exported parts."""
from pathlib import Path
import sys
import bpy,numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from sweep import OUT,motion,surroundings
REV=OUT/'review';REV.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True
s.render.resolution_x=1024;s.render.resolution_y=552;s.render.resolution_percentage=100
s.world=bpy.data.worlds.new('Neutral shop');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.40,.45,.49,1)
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.72
def material(name,c,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1)
    p.inputs['Roughness'].default_value=.40;p.inputs['Metallic'].default_value=metal
    return m
shell=material('Belly section',(.48,.51,.48));deck=material('Floor above well',(.30,.33,.32))
mount=material('Ceiling trunnions',(.15,.18,.19),.35)
silver=material('Sliding jackets',(.40,.44,.44),.6);grey=material('Dark jackets',(.19,.23,.24),.55)
sole=material('Laminated shoe',(.19,.20,.18),.25);door=material('Door inside',(.48,.50,.45),.28)
def world(p):return (np.asarray(p)-[525,180,-95])*[.01,-.01,.01]
def crop(src,planes):
    polys=list(src)
    for axis,limit,sgn in planes:
        buf=[]
        for poly in polys:
            q=(poly[:,axis]-limit)*sgn
            if np.all(q>=0):buf.append(poly);continue
            if np.all(q<0):continue
            r=[]
            for i,b in enumerate(poly):
                a=poly[i-1];aa,bb=q[i-1],q[i]
                if (aa>=0)!=(bb>=0):r.append(a+aa/(aa-bb)*(b-a))
                if bb>=0:r.append(b)
            if len(r)>2:buf.append(np.array(r))
        polys=buf
    return polys
def draw(name,t,mat,planes):
    polys=crop(t,planes)
    if not polys:return
    vs=[];faces=[]
    for p in polys:
        faces.append(list(range(len(vs),len(vs)+len(p)))[::-1]);vs.extend(world(p))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],faces);mesh.update()
    ob=bpy.data.objects.new(name,mesh);s.collection.objects.link(ob);ob.data.materials.append(mat);return ob
def light(name,p,power,size):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size
    o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=p
    o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
light('Raking softbox',(1,-3,3),230,2.8);light('Fill',(-2,-1,-1),100,2.2)
cam=bpy.data.objects.new('Side section',bpy.data.cameras.new('Side section'));s.collection.objects.link(cam);s.camera=cam
cam.data.type='ORTHO'
if __name__=='__main__':
    region=[(0,383,1),(0,634,-1),(1,178,-1),(1,125,1),(2,-85,1),(2,-32,-1)]
    for k,t in surroundings().items():
        if k in ('part_02484','part_00726','part_00735'):draw(k,t,shell if k=='part_02484' else deck,region)
    meshes=dict(np.load(OUT/'groups.npz'))
    for land,name in [(1.,'ground'),(.64,'moving'),(0.,'inside')]:
        objs=[];poses=motion(land)
        for key,t in meshes.items():
            r,p=poses[key];col=mount if key=='Mount' else door if key.startswith('Door') else sole if key=='Shoe' else grey if int(key[-1])%2 else silver
            ob=draw(key,t@r.T+p,col,[(1,178,-1)])
            if ob:objs.append(ob)
        aim=Vector(world([512,163,-97] if land else [560,167,-50]))
        cam.location=aim+Vector((.13,-1,.055))*4
        cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=2.76 if land else 1.38
        s.render.filepath=str(REV/('section-'+name+'.png'));bpy.ops.render.render(write_still=True)
        for ob in objs:bpy.data.objects.remove(ob,do_unlink=True)

