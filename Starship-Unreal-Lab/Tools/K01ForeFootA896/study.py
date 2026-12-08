"""A1 right-front landing foot. Author the moving geometry in its deployed pose, in ship cm."""
import json
import math
import sys
from pathlib import Path
from collections import defaultdict

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeShoe895 import study as base

OUT=base.LAB/'Automation/Evidence'/HERE.name
EYE_X=(405.,459.)
Y_TRACKS=((155.,205.),(168.,192.))
A0=math.atan2(-54.5,15)
A1=math.radians(-17)
ARM=math.hypot(54.5,15)
ANCHOR=np.array([382.,180.,-94.])
GROUPS=defaultdict(list)
F=GROUPS['fixed']
P=GROUPS['pad']
world=base.world
pin=base.pin
box=base.box
sleeve=base.sleeve

def bevel(ob,width):
    modifier=ob.modifiers.new('Light on machined edges','BEVEL')
    modifier.width=width/100
    modifier.segments=3
    ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL')

def channel(name, outline, y, thick, mat, group):
    points=[(x,yy,z) for yy in (y-thick/2,y+thick/2) for x,z in outline]
    n=len(outline)
    faces=[list(range(n)),list(range(2*n-1,n-1,-1))]
    faces.extend([[i,i+n,(i+1)%n+n,(i+1)%n] for i in range(n)])
    # Ensure all cutters and milled solids initially have outward normals.
    ob=base.mesh(name,points,faces,mat,group)
    import bmesh
    bm=bmesh.new();bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(ob.data);bm.free()
    return ob

def cut(ob,tool):
    bpy.context.view_layer.objects.active=ob
    mod=ob.modifiers.new('Machined cut','BOOLEAN')
    mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=tool
    bpy.ops.object.modifier_apply(modifier=mod.name)
    base.dispose([tool])

def eye(ob,x,y,z,r,depth):
    cut(ob,pin('Eye bore',(x,y-depth,z),(x,y+depth,z),r,gun,[],48))

def moving_arm(x,y,g):
    a=np.array([x,-87.]);d=np.array([15,-54.5])/ARM;n=np.array([-d[1],d[0]])
    def point(s,w):
        return a+s*d+w*n
    # Broad milled eyes carry the pin loads; the middle web keeps two continuous flanges.
    boundary=[point(s,w) for s,w in [(0,-7.1),(8,-6.9),(16,-5.4),(35,-4.8),(46,-5.3),(ARM,-5.5)]]
    boundary.extend(point(ARM+5.5*math.cos(t),5.5*math.sin(t)) for t in np.linspace(-math.pi/2,math.pi/2,15)[1:])
    boundary.extend(point(s,w) for s,w in [(45,5.3),(35,4.8),(16,5.4),(8,6.9),(0,7.1)])
    boundary.extend(point(7.1*math.cos(t),7.1*math.sin(t)) for t in np.linspace(math.pi/2,3*math.pi/2,17)[1:-1])
    ob=channel('Forging / relieved web',boundary,y,5.5,olive,g)
    eye(ob,x,y,-87,3.04,6);eye(ob,x+15,y,-141.5,2.66,6)
    if x==405:
        ctr=point(ARM*.67,0)
        eye(ob,ctr[0],y,ctr[1],2.72,6)
    # Stop the pocket before the actuating crosspin on the aft pair.
    end=28 if x==405 else 46
    outline=[point(s,w) for s,w in [(9,0),(11,-2.8),(end-3,-2.4),(end,-1.25),
                                     (end,1.25),(end-3,2.4),(11,2.8)]]
    for side in [-1,1]:
        cut(ob,channel('Web pocket mill',outline,y+side*2.95,2.05,gun,[]))
    bevel(ob,.42)

def cheek(x,y,z,upper,g):
    sign=1 if upper else -1
    def pair(u,v):return (x+u,z+sign*v)
    outline=[pair(-7.6,12.8),pair(7.6,12.8),pair(6.7,3)]
    outline+= [pair(6.4*math.cos(t),6.4*math.sin(t)) for t in np.linspace(0,-math.pi,17)]
    outline.append(pair(-6.7,3))
    for side in [-1,1]:
        yy=y+side*4.8
        ob=channel('Fixed clevis cheek' if upper else 'Forged sole lug',outline,yy,2.8,green if upper else shoe,g)
        eye(ob,x,yy,z,3.04 if upper else 2.66,4)
        bevel(ob,.43)
    r=2.90 if upper else 2.52
    pin('Ground cross pin',(x,y-6.85,z),(x,y+6.85,z),r,steel,g,48)
    # One captive end cap; opposite end is a plain pin shoulder.
    head=pin('Captive pin head',(x,y+6.20,z),(x,y+7.05,z),4.25,gun,g,48)
    cut(head,pin('Drive recess',(x,y+6.45,z),(x,y+7.8,z),1.85,gun,[],6))
    bevel(head,.12)
    pin('End shoulder',(x,y-6.65,z),(x,y-6.20,z),3.5,gun,g)
    if not upper:
        box('Integral lug plinth',(x,y,z-10.2),(17,14,4),shoe,g,1.5)

def section_box(name,y,thick,points,mat,g,edge=.35):
    ob=channel(name,points,y,thick,mat,g)
    bevel(ob,edge)
    return ob

def tangent_points(origin,d,n,coords):
    return [origin+s*d+w*n for s,w in coords]

def build():
    for x,ys in zip(EYE_X,Y_TRACKS):
        box('Shell flange',(x,249,-68),(23,30,7),green,F,.9)
        for y in (238,259):
            pin('Flange bolt',(x+7,y,-71.5),(x+7,y,-72.5),1.75,steel,F,6)
        # Shallow crossbeam above the fork eyes keeps the upper joints visible.
        box('Crossbeam',(x,201,-76.3),(17,105,4),green,F,.72)
        for y in (239,255):
            section_box('Bracket gusset',y,3.0,[(x-10,-70),(x+10,-70),(x+8,-75.8),(x-8,-75.8)],green,F)
        for y in ys:
            g=GROUPS[f'arm-{int(x)}']
            moving_arm(x,y,g)
            cheek(x,y,-87,True,F)
            cheek(x+15,y,-141.5,False,P)
    box('Outboard sill',(432,248,-74.5),(73,16,8.3),green,F,.9)
    # A positive stop for the *deployed travel limit*, independent of the ram.
    # Its face is tangent to the arm's path at full deployment.
    a=np.array([405.,-87.]);d=np.array([15.,-54.5])/ARM;n=np.array([-d[1],d[0]])
    tongue=tangent_points(a,d,n,[(11,-4),(23,-4),(24,-2),(20,2.8),(14,3.5),(11,1.5)])
    section_box('Moving stop lug',211.2,8.0,tongue,olive,GROUPS['arm-405'],.55)
    stop=tangent_points(a,d,n,[(11,-4.95),(23.5,-4.95),(23,-4.0),(11,-4.0)])
    section_box('Replaceable stop face',212,6.0,stop,bronze,F,.07)
    support=tangent_points(a,d,n,[(-12,-6),(-10,-13),(4,-13),(23,-10),(24,-7),(23,-4.8),(11,-4.8),(1,-8)])
    section_box('Stop bracket',212,6.4,support,green,F,.25)
    box('Actuator mount rib',(393,180,-78.1),(35,16,6),green,F,.9)
    for y in (173.6,186.4):
        q=section_box('Ram base fork',y,3.1,[(376,-77),(396,-77),(388,-95),(385,-98),(379,-98),(376,-95)],green,F,.25)
        eye(q,382,y,-94,3.2,4)
    pin('Ram base crosspin',ANCHOR-[0,9,0],ANCHOR+[0,9,0],3.0,steel,F)
    tie=np.array([405+.67*15,180.,-87-.67*54.5])
    axis=(tie-ANCHOR)/np.linalg.norm(tie-ANCHOR)
    ram=GROUPS['ram'];rod=GROUPS['rod']
    ob=pin('Ram heel eye',ANCHOR-[0,4.5,0],ANCHOR+[0,4.5,0],4.65,gun,ram)
    eye(ob,382,180,-94,3.2,6)
    sleeve('Hydraulic barrel',ANCHOR+axis*3,ANCHOR+axis*27,4.6,2.85,gun,ram)
    sleeve('Gland collar',ANCHOR+axis*24.7,ANCHOR+axis*27.7,4.9,2.7,bronze,ram)
    pin('Polished ram rod',tie-axis*39,tie-axis*3.3,2.55,steel,rod)
    end=pin('Rod eye',tie-[0,4.6,0],tie+[0,4.6,0],4.5,gun,rod)
    eye(end,tie[0],180,tie[2],2.75,6)
    g=GROUPS['arm-405']
    pin('Synchronising crosspin',tie-[0,28.1,0],tie+[0,28.1,0],2.56,steel,g)
    for side in [-1,1]:
        yy=180+side*27.9
        pin('Crosspin keeper',(tie[0],yy-.6,tie[2]),(tie[0],yy+.6,tie[2]),3.0,gun,g)
    base.rawmesh('Original sole rubber',pad,rubber,P)
    crown=base.rawmesh('Slotted shoe crown',cap,shoe,P)
    for x,ys in zip(EYE_X,Y_TRACKS):
        for y in ys:
            c=box('Clevis travel pocket',(x+11.5,y,-142.),(22,6.8,15),gun,[],0)
            cut(crown,c)
    bevel(crown,.24)

def trs(v):
    return Matrix.Translation(Vector(v))

def around(at,theta):
    p=world(at)
    return trs(p)@Matrix.Rotation(-theta,4,'Y')@trs(-p)

def position(t):
    ang=A0+(A1-A0)*t
    dx,dz=ARM*math.cos(ang),ARM*math.sin(ang)
    delta=np.array([dx-15,0,dz+54.5])
    tie=np.array([405+.67*dx,180,-87+.67*dz])
    tie0=np.array([415.05,180,-123.515])
    axis=tie-ANCHOR;axis0=tie0-ANCHOR
    rot=math.atan2(axis[2],axis[0])-math.atan2(axis0[2],axis0[0])
    mat={'ram':around(ANCHOR,rot),'rod':trs((tie-tie0)*base.SCALE)@around(tie0,rot),
         'pad':trs(delta*base.SCALE),'fixed':Matrix.Identity(4)}
    for x in EYE_X:mat[f'arm-{int(x)}']=around([x,180,-87],ang-A0)
    return mat,delta,axis

def view(name,angle,target,width,cut):
    for ob in body:ob.hide_render=cut
    bench.hide_render=not cut
    aim=Vector(world(target))
    cam.data.type='ORTHO';cam.data.ortho_scale=width
    cam.location=aim+Vector(angle).normalized()*8
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)

def make_studio():
    scene.world=bpy.data.worlds.new('Hangar bounce');scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.26,.30,.33,1)
    cam=bpy.data.objects.new('Review camera',bpy.data.cameras.new('Review camera'));scene.collection.objects.link(cam)
    scene.camera=cam
    for p,size,loc in [(320,3,(1,-3,3)),(240,2,(-2,1,2)),(66,2,(0,-3,0))]:
        ld=bpy.data.lights.new('Softbox','AREA');ld.energy=p;ld.size=size
        ob=bpy.data.objects.new('Softbox',ld);scene.collection.objects.link(ob)
        ob.location=loc;ob.rotation_euler=(Vector((0,0,.50))-ob.location).to_track_quat('-Z','Y').to_euler()
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=12;scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED';scene.render.threads=6
    scene.render.resolution_x=900;scene.render.resolution_y=538;scene.render.resolution_percentage=100
    return cam

def step(t):
    mat,delta,axis=position(t)
    for name,group in GROUPS.items():
        for ob in group:ob.matrix_world=mat[name]@initial[ob]
    for k,ob in doors.items():
        ob.location=base.stock.panel_shift(k,base.stock.params(1-t)[2])*base.SCALE
    bpy.context.view_layer.update()
    return mat,delta,axis

def transformed(tr,m):
    m=np.asarray(m)
    local=world(tr)@m[:3,:3].T+m[:3,3]
    return local/base.SCALE+base.ORIGIN

def measure():
    static_trees={ob.name:base.stock.tree(geometry[ob]) for ob in F}
    tested_new_shell=set()
    clashes={}
    stop_gaps=[]
    travel=[]
    stop_tip=next(g for g in GROUPS['arm-405'] if g.name=='Moving stop lug')
    stop_tree=static_trees['Replaceable stop face']
    dstop=np.array([15.,0.,-54.5])/ARM
    normal=np.array([-dstop[2],0.,dstop[0]])
    face_sample=np.array([405.,212.,-87.])+17*dstop-4*normal
    stop_tip_tree=base.stock.tree(geometry[stop_tip])
    stop_hits=[tree.ray_cast(face_sample+sign*.5*normal,-sign*normal)[0]
               for tree,sign in [(stop_tree,1),(stop_tip_tree,-1)]]
    assert all(h is not None for h in stop_hits)
    stop_contact=float((stop_hits[0]-stop_hits[1]).length)
    moving_clashes={}
    for k in range(81):
        t=k/80; mats,delta,axis=position(t)
        door_trees={key:base.stock.tree(raw[key]+base.stock.panel_shift(key,base.stock.params(1-t)[2])) for key in doors}
        casing={**localtrees,**door_trees}
        other_movers=[]
        for name,group in GROUPS.items():
            if name=='fixed' and k!=0:
                continue
            for ob in group:
                q=transformed(geometry[ob],mats[name])
                tree=base.stock.tree(q)
                for key,ref in casing.items():
                    if name=='fixed' and key not in doors:
                        if k==0 and ob.name.startswith('Shell flange') and ref.overlap(tree):
                            tested_new_shell.add(ob.name)
                        continue
                    if ref.overlap(tree):clashes.setdefault(ob.name+' / '+key,[]).append(k)
                if ob==stop_tip:
                    gap=min(stop_tree.find_nearest(p)[3] for p in q.reshape(-1,3))
                    stop_gaps.append(round(gap,4))
                if name!='fixed':
                    for key,ref in static_trees.items():
                        if ob==stop_tip and key=='Replaceable stop face' and k==0:continue
                        if ref.overlap(tree):clashes.setdefault(ob.name+' / '+key,[]).append(k)
                    for role,other,ref in other_movers:
                        if role!=name and ref.overlap(tree):
                            moving_clashes.setdefault(ob.name+' / '+other,[]).append(k)
                    other_movers.append((name,ob.name,tree))
        travel.append(round(float(delta[2]),3))
    # The stationary mounts sit outside or below the entire lateral door movement.
    fixed_doors=[]
    for k in range(81):
        op=base.stock.params(1-k/80)[2]
        for key in doors:
            ref=base.stock.tree(raw[key]+base.stock.panel_shift(key,op))
            for name,tree in static_trees.items():
                if ref.overlap(tree):fixed_doors.append([k,name,key])
    report=dict(sampleCount=81,soleTravelCm=[min(travel),max(travel)],monotonic=travel==sorted(travel),
                motion='external stow', mountContacts=sorted(tested_new_shell),fixedDoorHits=fixed_doors,
                intersections={n:[min(v),max(v)] for n,v in clashes.items()},
                movingGroupIntersections={n:[min(v),max(v)] for n,v in moving_clashes.items()},
                deployedStopFaceCentreGapCm=round(stop_contact,5),stopAfterFirstStepCm=stop_gaps[1],
                parkedStopClearanceCm=stop_gaps[-1], minStopClearanceCm=min(stop_gaps))
    (OUT/'measurement.json').write_text(json.dumps(report,indent=2))
    print('MEASURE',report,flush=True)
    return report

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    parts,piv=base.stock.load(base.BASE)
    raw={k:base.stock.tris(v,piv[k]) for k,v in parts.items()}
    rec=json.loads((base.OUT.parent/base.BASE.name/'construction.json').read_bytes())
    shell=np.asarray(base.stock.prior.load(base.BASE.name,base.stock.KEY)[0].faces)[:rec['newFixedFrom'],:,:3]
    cap=np.asarray(base.stock.prior.load(base.BASE.name,base.stock.FOOT)[0].faces)[:rec['newCheekFrom'],:,:3]
    pad=raw['part_02219']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    green=base.material('K-01 frame paint',(.31,.34,.28),.35)
    olive=base.material('Forged arm enamel',(.245,.28,.235),.46,.39)
    bronze=base.material('Bronze wear face',(.37,.235,.092),.68)
    gun=base.material('Black oxide',(.075,.091,.09),.62)
    steel=base.material('Pin and piston steel',(.58,.62,.63),.80,.25)
    rubber=base.material('Original rubber',(.028,.030,.028),.02,.72)
    shoe=base.material('Foot cast steel',(.245,.258,.238),.53)
    hull=base.material('Shell paint',(.55,.54,.48),.26)
    floor=base.material('Deck',(.17,.195,.21),.16,.65)
    body=[];doors={};localtrees={}
    for k,tr in {**raw,base.stock.KEY:shell}.items():
        if k in ['part_%05d'%i for i in range(2214,2220)]:continue
        q=tr[((tr.min(1)<[710,410,115])&(tr.max(1)>[230,45,-181])).all(1)]
        if not len(q):continue
        ob=base.rawmesh(k,q,gun if k in ['part_02205','part_02206','part_02212'] else hull,body)
        if k in ['part_02205','part_02206','part_02212']:doors[k]=ob
        else:localtrees[k]=base.stock.tree(q)
    bench=box('Cutaway shell strip',(447,249,-62),(194,34,9),hull,[],2)
    box('Hangar floor',(445,180,-164.55),(2600,2600,2),floor,[],0)
    cam=make_studio()
    build()
    bpy.context.view_layer.update()
    initial={ob:ob.matrix_world.copy() for group in GROUPS.values() for ob in group}
    geometry={ob:base.tri_world(ob) for ob in initial}
    report=measure()
    if '--measure' in sys.argv:sys.exit(0)
    for i in range(21):
        step(i/20)
        if i in (0,10,20):
            view(f'cut-{i:02}',(.79,-.78,.08),[451,180,-110],2.16,True)
        if i==0:
            view('mounted',(.33,-1,.15),[451,180,-110],3.35,False)
            view('pin-detail',(.39,-1,.04),[410,201,-101],.95,True)
        scene.render.resolution_percentage=75
        view(f'motion-{i:02}',(.60,-.92,.02),[451,180,-111],2.25,True)
        scene.render.resolution_percentage=100
