"""Build and measure two isolated landing-foot motion studies in K-01 ship centimetres."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
LAB = TOOLS.parent
OUT = LAB / 'Automation/Evidence' / HERE.name
BASE = TOOLS / 'K01ForeShoe894'
sys.path.insert(0, str(TOOLS))
from K01ForeShoe893 import check as stock

SCALE = np.array([.01, -.01, .01])
ORIGIN = np.array([445., 180., -163.5])
def world(p):
    return (np.asarray(p) - ORIGIN) * SCALE

def material(name, color, metal=0, rough=.45):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    sh = m.node_tree.nodes['Principled BSDF']
    sh.inputs['Base Color'].default_value = m.diffuse_color
    sh.inputs['Metallic'].default_value = metal
    sh.inputs['Roughness'].default_value = rough
    return m

def place(name, mat, group):
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(mat)
    group.append(ob)
    return ob

def box(name, center, size, mat, group, bevel=.8):
    bpy.ops.mesh.primitive_cube_add(size=1, location=world(center))
    ob = place(name, mat, group)
    ob.dimensions = np.array(size)*.01
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = ob.modifiers.new('formed edge', 'BEVEL')
        mod.width = bevel*.01
        mod.segments = 3
        ob.modifiers.new('face normals', 'WEIGHTED_NORMAL')
    return ob

def pin(name, p, q, r, mat, group, count=32):
    a,b = world(p),world(q)
    bpy.ops.mesh.primitive_cylinder_add(vertices=count, radius=r*.01, depth=np.linalg.norm(b-a), location=(a+b)/2)
    ob = place(name, mat, group)
    ob.rotation_euler = Vector(b-a).to_track_quat('Z','Y').to_euler()
    for f in ob.data.polygons:
        f.use_smooth = len(f.vertices)==4
    return ob

def mesh(name, pts, fs, mat, group):
    m=bpy.data.meshes.new(name)
    m.from_pydata(world(pts).tolist(), [], fs)
    m.update()
    ob=bpy.data.objects.new(name,m)
    bpy.context.collection.objects.link(ob)
    m.materials.append(mat)
    group.append(ob)
    return ob

def rawmesh(name, tri, mat, group):
    v, idx=np.unique(np.round(tri.reshape(-1,3),5),axis=0,return_inverse=True)
    return mesh(name,v,idx.reshape(-1,3)[:,::-1].tolist(),mat,group)

def sleeve(name,p,q,outer,bore,mat,group):
    p,q=np.array(p),np.array(q)
    d=(q-p)/np.linalg.norm(q-p)
    u=np.cross(d,[0.,1.,0.])
    u/=np.linalg.norm(u)
    v=np.cross(d,u)
    n=48
    angle=np.arange(n)*2*math.pi/n
    circles=np.cos(angle)[:,None]*u+np.sin(angle)[:,None]*v
    points=np.vstack([c+r*circles for c,r in [(p,outer),(q,outer),(q,bore),(p,bore)]])
    faces=[[i*n+j,i*n+(j+1)%n,((i+1)%4)*n+(j+1)%n,((i+1)%4)*n+j][::-1]
           for i in range(4) for j in range(n)]
    ob=mesh(name,points,faces,mat,group)
    for f in ob.data.polygons:f.use_smooth=f.index//n in [0,2]
    return ob

def link(name,p,q,thickness,r0,r1,mat,group):
    a,b=np.array(p),np.array(q)
    d=(b-a)/np.linalg.norm(b-a)
    n=np.array([-d[2],0,d[0]])
    outline=[]
    for center,r,sign in [(a,r0,-1),(b,r1,1)]:
        for ang in np.linspace(-math.pi/2,math.pi/2,13):
            outline.append(center + sign*r*(np.cos(ang)*d+np.sin(ang)*n))
    outline=np.array(outline)
    v=np.concatenate([outline+[0,-thickness/2,0],outline+[0,thickness/2,0]])
    k=len(outline)
    faces=[list(range(k-1,-1,-1)),list(range(k,2*k))]
    faces.extend([[i,(i+1)%k,(i+1)%k+k,i+k] for i in range(k)])
    ob=mesh(name,v,faces,mat,group)
    bevel=ob.modifiers.new('machined rim','BEVEL')
    bevel.width=.005
    bevel.segments=2
    ob.modifiers.new('machined normals','WEIGHTED_NORMAL')
    return ob

def rig(variant,t):
    moving=[]
    mounts=[]
    # Two transverse hardpoints bear on the stationary outboard hull, outside
    # the moving doors. Crossheads below the shutter carry the load inboard.
    xs=(405,459) if variant=='A' else (416,474)
    for x in xs:
        box('Hull mounting flange',(x,249,-68),(21,28,7),paint,mounts)
        box('Mount web',(x,248,-76.0),(15,21,15),gun,mounts)
        box('Cantilever crosshead',(x,202,-83.5),(16,104,11),paint,mounts,1.3)
        for y in [241,256]:
            pin('Retainer',(x,y,-71.5),(x,y,-73),1.85,steel,mounts,6)
    box('Cassette spine',(sum(xs)/2,241,-83.5),(xs[1]-xs[0]+15,14,11),paint,mounts,1.2)
    if variant=='A':
        dx0, dz0 = 15, -54.5
        initial=math.atan2(dz0,dx0)
        angle=initial+(math.radians(-17)-initial)*t
        length=math.hypot(dx0,dz0)
        dx,dz=length*math.cos(angle),length*math.sin(angle)
        shift=np.array([dx-dx0,0,dz-dz0])
        for i,(x,ys) in enumerate(zip(xs,[(155,205),(168,192)])):
            # Offset each fork along the pin axis so the links can nest.
            for y in ys:
                a=np.array([x,y,-87.]); b=a+[dx,0,dz]
                link('Forged parallel arm',a,b,5.6,6.0,4.7,gun,moving)
                for end,pivot in [('upper',a),('lower',b)]:
                    group=mounts if end=='upper' else moving
                    if end=='lower':
                        for sign in [-1,1]:
                            box('Sole clevis',pivot+[0,sign*4.1,-4.1],(11,2.2,16),paint,group,1.1)
                    pin('Bushed through-pin',pivot+[0,-6,0],pivot+[0,6,0],2.85,steel,group)
                    pin('Axle cap',pivot+[0,6,0],pivot+[0,6.8,0],3.5,brass,group,12)
        # In-plane ram between the arms; the moving crosspin passes through
        # the two aft cheeks rather than stopping in mid air.
        rod_base=np.array([382.,180.,-94.])
        tie=np.array([405+.67*dx,180.,-87+.67*dz])
        box('Ram anchor on crosshead',(393,180,-89.5),(34,12,10),paint,mounts,1.8)
        for y in (174,186):
            box('Ram upper eye ear',(382,y,-91),(10,3,13),gun,mounts)
        pin('Ram anchor pin',rod_base-[0,9,0],rod_base+[0,9,0],2.8,steel,mounts)
        pin('Link synchronizer',tie-[0,26,0],tie+[0,26,0],2.6,steel,moving)
        axis=(tie-rod_base)/np.linalg.norm(tie-rod_base)
        sleeve('Ram barrel',rod_base,rod_base+axis*27,4.5,2.8,gun,moving)
        sleeve('Wiper',rod_base+axis*25,rod_base+axis*27.6,4.8,2.65,brass,moving)
        pin('Ram rod',tie-axis*39,tie,2.55,steel,moving)
        pin('Ram eye',tie-[0,4.5,0],tie+[0,4.5,0],4.2,gun,moving)
    else:
        shift=np.array([0,0,34*t])
        for x in xs:
            p=np.array([x,180,0])
            def barrel(name,z0,z1,r,mat,group):
                pin(name,p+[0,0,z0],p+[0,0,z1],r,mat,group,48)
            def guide(name,z0,z1,outer,bore,mat,group):
                sleeve(name,p+[0,0,z0],p+[0,0,z1],outer,bore,mat,group)
            guide('Main guide',-114,-85,10.4,8.75,paint,mounts)
            guide('Outer guide collar',-115,-112,11.5,8.75,gun,mounts)
            guide('First slide',-127+17*t,-103+17*t,7.9,5.25,gun,moving)
            guide('First wiper',-128+17*t,-124+17*t,8.5,5.2,brass,moving)
            barrel('Chromed final stage',-146+34*t,-120+34*t,5,steel,moving)
            barrel('Sole socket',-151+34*t,-143+34*t,8,gun,moving)
    # Original soles are translated as rigid bodies; neither option tilts the pad.
    sole=rawmesh('Original rubber outsole',pad+shift,rubber,moving)
    rawmesh('Original lower steel shoe',cap+shift,shoe,moving)
    return mounts,moving,sole,shift

def tri_world(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=ev.to_mesh()
    m.calc_loop_triangles()
    v=np.array([ev.matrix_world@v.co for v in m.vertices])/SCALE+ORIGIN
    tr=v[[tuple(f.vertices) for f in m.loop_triangles]]
    ev.to_mesh_clear()
    return tr

def dispose(group):
    for ob in group:
        data=ob.data
        bpy.data.objects.remove(ob,do_unlink=True)
        if data.users==0:bpy.data.meshes.remove(data)

def snap(path,cut,cam_kind='side'):
    for ob in body:ob.hide_render=cut
    backdrop.hide_render=not cut
    aim=np.array([451.,180.,-110.])
    d=(.33,-1,.15) if cam_kind=='side' else (.79,-.78,.08)
    target=Vector(world(aim))
    cam.location=target+Vector(d).normalized()*7
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=2.16 if cut else 3.35
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    assets,piv=stock.load(BASE)
    raw= {k:stock.tris(v,piv[k]) for k,v in assets.items()}
    previous=json.loads((OUT.parent/BASE.name/'construction.json').read_bytes())
    # prior.load reconstructs the same construction-order faces used by MAIN894.
    casing,_,_=stock.prior.load(BASE.name,stock.KEY)
    surface=np.asarray(casing.faces)[:previous['newFixedFrom'],:,:3]
    foot,_,_=stock.prior.load(BASE.name,stock.FOOT)
    cap=np.asarray(foot.faces)[:previous['newCheekFrom'],:,:3]
    pad=raw['part_02219']
    scene=bpy.context.scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    paint=material('Ceramic sage',(.35,.39,.33),.32)
    shoe=material('Bearing steel',(.25,.27,.26),.54)
    rubber=material('Rubber',(.025,.030,.029),.02,.70)
    gun=material('Phosphated steel',(.11,.14,.15),.54)
    steel=material('Ground stainless',(.54,.59,.57),.78,.28)
    brass=material('Retaining bronze',(.48,.31,.14),.68)
    hull=material('Hull',(.56,.54,.48),.25)
    ground=material('Hangar deck',(.17,.195,.21),.18,.64)
    body=[]
    near=lambda tr:tr[((tr.min(1)<[675,365,55])&(tr.max(1)>[290,100,-169])).all(1)]
    obstacles={}
    doors=['part_02205','part_02206','part_02212']
    shutters={}
    for k,tr in {**raw,stock.KEY:surface}.items():
        if k in ['part_%05d'%i for i in range(2214,2220)]:continue
        q=near(tr)
        if not len(q):continue
        if k in doors:
            shutters[k]=rawmesh(k,q,gun,body)
        else:
            obstacles[k]=stock.tree(q)
            rawmesh(k,q,hull,body)
    backdrop=box('Cutaway hull strip',(447,249,-62),(194,34,9),hull,[],2)
    box('Ground plane',(445,180,-164.55),(1400,1400,2),ground,[],0)
    scene.world=bpy.data.worlds.new('Studio')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.28,.31,.33,1)
    cam=bpy.data.objects.new('Side inspection',bpy.data.cameras.new('Orthographic'))
    scene.collection.objects.link(cam)
    scene.camera=cam
    cam.data.type='ORTHO'
    for power,size,loc in [(310,3,(1,-3,3)),(230,2,(-2,1,2)),(65,2,(0,-3,0))]:
        ld=bpy.data.lights.new('Softbox','AREA')
        ld.energy=power;ld.size=size
        ob=bpy.data.objects.new('Softbox',ld)
        scene.collection.objects.link(ob)
        ob.location=loc
        ob.rotation_euler=(Vector((0,0,.50))-ob.location).to_track_quat('-Z','Y').to_euler()
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=5
    scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED'
    scene.render.threads=6
    scene.render.resolution_x=720
    scene.render.resolution_y=430
    scene.render.resolution_percentage=100
    report={}
    for v in ['A','B']:
        poses=[]
        minfloor=999
        moving_hits=set()
        mount_hits=set()
        mounted=set()
        for step in range(21):
            t=step/20
            mounts,mov,sole,shift=rig(v,t)
            opening=stock.params(1-t)[2]
            panels={}
            for k in doors:
                off=stock.panel_shift(k,opening)
                shutters[k].location=off*SCALE
                panels[k]=stock.tree(raw[k]+off)
            bpy.context.view_layer.update()
            movgeo={ob.name:tri_world(ob) for ob in mov}
            minground=min(tr[:,:,2].min() for tr in movgeo.values())-pad[:,:,2].min()
            minfloor=min(minfloor,minground)
            for n,tr in movgeo.items():
                bvh=stock.tree(tr)
                for k,block in {**obstacles,**panels}.items():
                    if bvh.overlap(block):moving_hits.add((step,n,k))
            for ob in mounts:
                bvh=stock.tree(tri_world(ob))
                for k,block in panels.items():
                    if bvh.overlap(block):mount_hits.add((step,ob.name,k))
                if step==0 and ob.name.startswith('Hull mounting flange'):
                    for key,block in obstacles.items():
                        if bvh.overlap(block):mounted.add((ob.name,key))
            poses.append(dict(t=t,soleLiftCm=round(float(shift[2]),2),lowestMovingCmAboveGround=round(float(minground),2)))
            snap(OUT/f'{v}-{step:02}.png',True,'oblique')
            if step==0:
                snap(OUT/f'{v}-assembled.png',False,'side')
                snap(OUT/f'{v}-oblique.png',True,'oblique')
            dispose(mounts+mov)
        report[v]=dict(poses=poses,movingVsLocalShellOrShutters=sorted(moving_hits),mountVsShutters=sorted(mount_hits),flangeContacts=sorted(mounted),minFloorCm=round(float(minfloor),4))
        print('STUDY',v,report[v]['flangeContacts'],len(moving_hits),len(mount_hits),report[v]['poses'][-1],flush=True)
        (OUT/'motion-study.json').write_text(json.dumps(report,indent=2))
