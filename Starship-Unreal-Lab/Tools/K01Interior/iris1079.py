"""Rebuild the interior of the two existing sliding leaves. Keep their sweep and outside shape."""
from pathlib import Path
import math,sys,json
from math import pi,sin,cos
import bpy,bmesh
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from leaf1079_body import body,lathe,outline
from hab1072 import load,measure,save,sha
src,meta,rows=load()
out=Path(sys.argv[-1])
assert src.parent.name.endswith(('73D74B','74B78A')) and out.name==src.parent.name+out.name[-3:]
assert out.name[-3:].startswith('79')
assert 'Laminate1079' not in bpy.data.materials
bpy.data.materials.new('Laminate1079')
zone='Airlock'
study={'replaced':[],'made':[],'leaves':{},'stock':[]}
for name,r in list(rows.items()):
    if r.get('movesWith') not in ('n01115','n01127'):continue
    if any(needle in name for needle in ['viewport ring, dark glass and bolts','leaf flush pull','compression ring','flange bolt']):
        study['replaced'].append(name)
        bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
        del rows[name]
assert len(study['replaced'])==24
# All depth dimensions are measured outwards into the room from the original leaf face.
def make(name,material,sets,*,closed=True,smooth=True,lens=False):
    b=bmesh.new()
    uv=b.loops.layers.uv.new('Finish')
    for loops in sets:
        rings=[[b.verts.new((x,-327+d,z))for x,z,d in ring]for ring in loops]
        if not closed:
            b.faces.new(rings[0][::-1])
            b.faces.new(rings[-1])
        for f,t in zip(rings,rings[1:]+rings[:1] if closed else rings[1:]):
            assert len(f)==len(t)
            for i in range(len(f)):
                b.faces.new((f[i-1],f[i],t[i],t[i-1]))
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
    b.normal_update()
    for f in b.faces:
        f.smooth=smooth and len(f.verts)<=4
        for l in f.loops:
            x,y,z=l.vert.co
            l[uv].uv=((x-cx)/21.44+.5,(z-160)/21.44+.5) if lens else ((x+.37*y)/33.,(z+.11*y)/33.)
    for e in b.edges:
        e.smooth=smooth and e.calc_face_angle(0.)<.68
    data=bpy.data.meshes.new(prefix+name)
    b.to_mesh(data)
    b.free()
    ob=bpy.data.objects.new(prefix+name,data)
    ob.data.materials.append(bpy.data.materials[material])
    bpy.context.scene.collection.objects.link(ob)
    return ob
def record(ob,fix):
    r=dict(object=ob.name,action='add',zone=zone,finish=ob.data.materials[0].name,movesWith=node,support=fix)
    measure(ob,r)
    assert r['boundsMin'][1]>=323.75 and r['boundsMax'][1]<=343.01,r['boundsMin']
    assert ob.name not in rows
    rows[ob.name]=r
    study['made'].append(ob.name)
    return ob
def loop(x,z,r,d,n):
    return [(x+u,z+v,d)for u,v in lathe(r,n)]
def turned(name,m,profile,at='rebate',cap=False,n=128):
    rings=[loop(cx,160,r,d,n)for r,d in profile]
    return record(make(name,m,[rings],closed=not cap,lens=m=='Laminate1079'),at)
def rectangle(x,z,w,h,r,d,n=10):
    return [(x+u,z+v,d)for u,v in outline(w,h,r,n)]
def formed(name,m,profiles,anchor,cap=False):
    return record(make(name,m,[[rectangle(cu,113,*p)for p in profiles]],closed=not cap),anchor)
def bore(ob,profile,centres):
    cutsets=[[loop(u,v,r,d,36)for r,d in profile]for u,v in centres]
    tool=make('Bore','Satin1033',cutsets,closed=False)
    bpy.context.view_layer.objects.active=ob
    mod=ob.modifiers.new('socket counterbores','BOOLEAN')
    mod.solver='EXACT';mod.operation='DIFFERENCE';mod.object=tool
    status=bpy.ops.object.modifier_apply(modifier=mod.name)
    assert 'FINISHED'in status
    mesh=tool.data
    bpy.data.objects.remove(tool,do_unlink=True)
    bpy.data.meshes.remove(mesh)
    b=bmesh.new()
    b.from_mesh(ob.data)
    bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=.0001)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.normal_update()
    for f in b.faces:f.smooth=abs(f.normal.y)<.96 and len(f.verts)<=4
    for e in b.edges:e.smooth=e.calc_face_angle(0.)<.57
    b.to_mesh(ob.data);b.free()
def screw(name,fixings,under,scale,anchor):
    # Round bearing seat, fine edge break, cold formed hex socket with a bottom.
    stacks=[]
    for j,(x,z)in enumerate(fixings):
        theta=.09+j*.234
        rings=[loop(x,z,r*scale,under+height*scale,36)for r,height in
               ((.515,.0),(.574,.045),(.574,.199),(.561,.234),(.526,.263),(.464,.267))]
        for r,h in [(.271,.267),(.248,.246),(.248,.086),(.217,.071)]:
            poly=[Vector((r*scale*cos(theta+i*pi/3),r*scale*sin(theta+i*pi/3)))for i in range(6)]
            corners=[]
            for i in range(36):
                a,b=poly[i//6],poly[(i//6+1)%6]
                delta=a.lerp(b,(i%6)/6.)
                corners.append((x+delta.x,z+delta.y,under+h*scale))
            # Equal angle around the mating circle avoids twists at the hexagon.
            rings.append(corners)
        for i,seq in enumerate(rings[:6]):
            shift=round(theta*36/(2*pi))%36
            rings[i]=seq[shift:]+seq[:shift]
        stacks.append(rings)
    obj=make(name,'Satin1033',stacks,closed=False)
    return record(obj,anchor)
for sign,node,key,side in [(-1,'n01115','part_01090','Aft'),(1,'n01127','part_01102','Forward')]:
    prefix='H24 | '+side+' port | '
    cx=sign*45
    cu=sign*12.5
    old=next(o for o in bpy.context.scene.objects if o.name.startswith(key+' | '))
    slab,change=body(old,sign,prefix+'recessed leaf')
    record(slab,'original 16 cm door blank, same exterior')
    assert key not in meta['retire']
    meta['retire'].append(key)
    study['leaves'][side]=change
    # Blind inner cover sits 41 mm below the lens. No hole through the exterior plating.
    turned('blind stop','mat_0233',[(11.69,-4.48),(11.79,-4.34),(11.79,-4.18),(11.70,-4.10)],'back of pocket',True)
    panels=[]
    for half in [-1,1]:
        rings=[]
        for radius,d,inset in [(10.92,-4.10,.051),(10.96,-4.04,.041),(10.96,-3.91,.041),(10.88,-3.85,.105)]:
            rings.append([(cx+half*(inset+radius*cos(j*pi/80)),160+radius*sin(j*pi/80),d) for j in range(-40,41)])
        panels.append(rings)
    record(make('closed inner shield','Anodic1036',panels,closed=False),'blind stop')
    turned('liner','mat_0233',[(11.28,-4.1),(11.81,-4.1),(11.81,-.03),(11.75,.035),
         (11.51,.035),(11.45,-.04),(11.45,-.78),(11.4,-.91),(10.3,-.91),
         (10.24,-.97),(10.24,-1.19),(10.27,-1.24),(11.19,-1.41),(11.28,-1.55)])
    turned('rear rubber seat','mat_0027',[(10.32,-.91),(11.34,-.91),(11.345,-.63),
         (11.29,-.56),(10.35,-.56),(10.26,-.61),(10.26,-.83)],'rebated liner')
    turned('laminated pane','Laminate1079',[(10.54,-.56),(10.70,-.48),(10.72,-.42),
         (10.72,.144),(10.685,.204),(10.56,.262),(9.97,.262),(9.48,.284),
         (8.3,.312),(6.55,.352),(4.43,.392),(2.19,.415),(.67,.421)],'rear rubber seat',True)
    turned('compression lip','mat_0230',[(10.04,.262),(10.42,.262),(10.67,.32),(10.82,.32),
         (10.82,-.44),(10.92,-.56),(11.36,-.56),(11.41,-.51),(11.41,.52),
         (11.26,.63),(10.65,.63),(10.45,.746),(10.30,.746),(10.12,.663),
         (10.02,.52),(10.0,.31)],'pane retainer')
    turned('outer dust gasket','mat_0027',[(11.94,0),(16.58,0),(16.67,.055),
         (16.68,.12),(16.63,.188),(11.94,.188)],'painted face')
    turned('thin bright land','mat_0238',[(10.73,.63),(11.29,.63),(11.47,.71),
         (11.47,.976),(11.42,1.056),(11.27,1.112),(11.20,1.112),
         (10.85,.882),(10.73,.76)],'compression lip')
    rim=[(11.55,.188),(16.36,.188),(16.47,.3),(16.47,.467),(16.36,.61),
         (15.52,1.15),(15.28,1.205),(12.36,1.205),(12.16,1.183),(11.53,.977),
         (11.53,.72),(11.55,.69)]
    plate=make('retainer','mat_0233',[[loop(cx,160,r,d,160)for r,d in rim]])
    fix=[(cx+13.89*cos((k+.5)*pi/4),160+13.89*sin((k+.5)*pi/4))for k in range(8)]
    bore(plate,[(.647,.925),(.647,1.122),(.735,1.21),(.735,1.6)],fix)
    record(plate,'outer dust gasket')
    screw('inset socket heads',fix,.925,1.,'eight blind counterbores')
    # Return of the pull shell encloses the pierced handle pocket. Wider than the hand web.
    formed('finger well','mat_0233',[(7.96,24.05,1.63,-5.05),(8.19,24.32,1.68,-4.9),(8.19,24.32,1.68,-.09),
         (8.21,24.33,1.68,.062),(7.92,24.02,1.6,.18),(7.63,23.75,1.52,.11),
         (7.43,23.56,1.39,-.15),(7.43,23.56,1.39,-4.02),(7.31,23.3,1.28,-4.36),
         (6.8,22.76,1.12,-4.58),(6.22,22.17,.98,-4.66)],'machined handle recess',True)
    formed('pull edging','Satin1033',[(8.34,24.5,1.74,0),(9.71,26.84,2.03,0),(9.88,27.0,2.13,.114),
        (9.88,27.0,2.13,.19),(9.68,26.75,2.02,.324),(8.82,25.0,1.91,.413),
        (8.57,24.68,1.82,.4),(8.05,24.2,1.69,.222),(8.26,24.43,1.7,.05)],'paint at handle cut')
    # Rounded section bridge with feet folded back into the well. 4.96 cm depth at knuckles.
    arch=[]
    for dz,w,dep,rad,y in [(-10.8,2.81,3.52,.63,-2.9),(-10.72,3.1,4.12,.82,-2.60),
            (-10.36,3.31,5.30,.93,-2.01),(-9.62,3.02,6.08,.87,-1.62),(-8.78,2.61,6.39,.73,-1.465),
            (-8.27,2.43,6.51,.8,-1.405),(-8.11,2.38,6.53,.78,-1.395),(-7.98,2.34,3.7,.75,.071),
            (-7.43,2.09,2.13,.72,.866),(-6.63,1.98,1.76,.74,1.04),(-5.31,1.88,1.61,.743,1.096),
            (-3.,1.918,1.63,.754,1.137),(0.,1.944,1.64,.75,1.16)]:
        arch.append([(cu+u,113+dz,y+v)for u,v in outline(w,dep,rad,8)])
    arch+= [[(u,226.-v,d)for u,v,d in ring]for ring in arch[-2::-1]]
    record(make('curved grip','Anodic1036',[arch],closed=False),'folded feet on well back')
prefix='H24 | Aft port | '
node='n01115'
profile=[(5.32,270.9,.30,0.),(5.48,271.0,.38,.14),(5.48,271.0,.38,2.88),
         (5.32,270.9,.33,3.11),(5.01,270.52,.23,3.24)]
record(make('centre wiper','mat_0027',[[rectangle(0.,137.5,*p) for p in profile]],closed=False),
       'meeting line on aft leaf')
meta['retire'].append('part_01093')
from pocket1079 import carve
carve(meta,study,rows)
meta['door79']=study
save(src,meta,rows,out,'K01-HAB-port'+out.name[-3:]+'.blend')
print('ASSEMBLY',study['leaves'])
