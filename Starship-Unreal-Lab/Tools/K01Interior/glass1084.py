"""Open both leaves through to the original painted apron. Retain factory rings and grip mortises."""
from pathlib import Path
import math,sys,bpy,bmesh,numpy as np
from mathutils import Vector,geometry
from math import pi,sin,cos
sys.path.insert(0,str(Path(__file__).parent))
from leaf1079_body import lathe,outline,cutter
from hab1072 import load,measure,save
from native1079 import readback
src,meta,rows=load()
out=Path(sys.argv[-1])
assert src.parent.name.endswith('83A') and out.name==src.parent.name+out.name[-3:] and out.name[-3:-1]=='84'
native=readback()
study=meta['door79']
zone='Airlock'
port=study['portlight84']={'throatCm':22.94,'meetingGapCm':.10}
# Forming sections in ship cm. Use the exact same winding and UVs as the original inner ring.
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

def reopen():
    obj=bpy.data.objects[prefix+'recessed leaf']
    bpy.context.view_layer.objects.active=obj
    tool=cutter(cx,160,lathe(11.47),14.)
    mod=obj.modifiers.new('rebated through hole','BOOLEAN')
    mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=tool
    assert 'FINISHED' in bpy.ops.object.modifier_apply(modifier=mod.name)
    mesh=tool.data
    bpy.data.objects.remove(tool,do_unlink=True)
    bpy.data.meshes.remove(mesh)
    b=bmesh.new()
    b.from_mesh(obj.data)
    bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=.00015)
    bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.normal_update()
    uv=b.loops.layers.uv.active
    for f in b.faces:
        f.material_index=0
        v=max(range(3),key=lambda i:abs(f.normal[i]))
        for l in f.loops:
            p=l.vert.co
            l[uv].uv=(p.x/63+.33,p.z/63+.07) if v==1 else ((p.y/63,p.z/63)if v==0 else(p.x/63,p.y/63))
    b.to_mesh(obj.data);b.free()
    obj.data.materials.clear();obj.data.materials.append(bpy.data.materials['Liner1037'])
    r=rows[obj.name]
    measure(obj,r)
    leaf=study['leaves'][side]
    assert 2050<leaf['netCm3']-r['volumeCm3']<2110
    leaf['netCm3']=r['volumeCm3']
    r['support']='machined doubler with open throat, unchanged grip mortise'
def outside(key,skin):
    v,tris=native[key]
    assert len(tris)==98
    v[:,1]+=study['backingMoves'].pop(key)
    a,b,c=v[tris].transpose(1,0,2)
    big=abs(np.cross(b-a,c-a)[:,1])>1900.
    assert big.sum()==2
    corners=v[tris[big]].reshape(-1,3)
    l,y,d=corners.min(0);r,Y,t=corners.max(0)
    print('COLLAR',key,l,r,y,Y,d,t)
    assert abs(Y-y)<.0002 and abs(Y+340.57)<.004
    outer=[Vector((x,z,0))for x,z in ((l,d),(r,d),(r,t),(l,t))]
    inner=[Vector((cx+x,160+z,0))for x,z in reversed(lathe(11.47))]
    loops=outer+inner
    fills=geometry.tessellate_polygon([outer,inner])
    assert len(fills)==132
    # The outer return originally ran into the fixed-in-leaf rubber channel by both hems.
    # Keep the display face, pull the underside off the gasket by at least .05 cm.
    mask=abs(v[:,0])<5.
    v[mask,0]=sign*(1.62+.5*(abs(v[mask,0])-.67))
    pts=v.tolist()
    faces=tris[~big].tolist()
    base=len(pts)
    pts.extend((q.x,float(y),q.y)for q in loops)
    area=0
    for i,j,k in fills:
        cross=(loops[j]-loops[i]).cross(loops[k]-loops[i]).z
        assert abs(cross)>1e-6
        area+=.5*abs(cross)
        faces.append([base+q for q in ((i,j,k) if cross>0 else(i,k,j))])
    assert abs(area-((r-l)*(t-d)-64*11.47**2*sin(pi/64)))<.04
    mesh=bpy.data.meshes.new(prefix+'punched apron')
    mesh.from_pydata(pts,[],faces)
    mesh.materials.append(bpy.data.materials['mat_0232'])
    uv=mesh.uv_layers.new(name='Hull')
    for link in mesh.loops:
        x,ny,z=mesh.vertices[link.vertex_index].co
        uv.data[link.index].uv=((x-cx)/100.,(z-136)/100.)
    ob=bpy.data.objects.new(mesh.name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    info=dict(zone=zone,action='add',movesWith=node,outerShell=skin,nativeSource=[key,0],
              support='original shell perimeter and native finish, one punched opening')
    measure(ob,info,check=False)
    assert info['triangles']==228
    rows[ob.name]=info
    study['made'].append(ob.name)
    meta['retire'].append(key)
    return -y-327.
for sign,side,node,key,skin in [(-1,'Aft','n01115','part_01097','PortSkinAft84'),(1,'Forward','n01127','part_01108','PortSkinFwd84')]:
    prefix='H24 | '+side+' port | '
    cx=45.*sign
    for kind in ['blind stop','closed inner shield']+(['centre wiper'] if sign<0 else []):
        name=prefix+kind
        del rows[name]
        study['made'].remove(name)
        bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
    reopen()
    deep=outside(key,skin)
    # Flange bears on the original liner, flush gasket on the outside skin.
    turned('barrel','Anodic1036',[(11.32,-4.10),(11.72,-4.10),(11.72,-4.39),(11.43,-4.48),
        (11.43,-deep),(10.88,-deep),(10.75,-deep+.12),(10.75,-deep+.39),
        (10.49,-deep+.44),(10.34,-deep+.52),(10.33,-deep+.61),(10.33,-deep+1.12),
        (10.53,-deep+1.3),(10.58,-deep+1.5),(10.58,-5.08),(10.73,-4.82),(11.20,-4.34)],
        'liner shoulder to weather seat')
    turned('weather seal','mat_0027',[(10.69,-deep+.38),(10.69,-deep+.11),(10.81,-deep-.03),
        (11.47,-deep-.027),(12.94,-deep),(12.98,-deep-.08),(12.98,-deep-.17),
        (12.80,-deep-.22),(10.2,-deep-.22),(10.09,-deep-.14),(10.09,-deep+.30),
        (10.20,-deep+.38)],'outer skin')
    turned('outer lens','Laminate1079',[(10.02,-deep+.32),(10.09,-deep+.29),(10.09,-deep+.1),
        (10.07,-deep-.023),(10.04,-deep-.066),(9.91,-deep-.071),(8.08,-deep-.086),
        (5.19,-deep-.11),(1.4,-deep-.135)],'weather seal',True)
    turned('rolled retainer','Satin1033',[(10.35,-deep-.22),(12.64,-deep-.22),(12.67,-deep-.33),
        (12.64,-deep-.41),(12.08,-deep-.67),(11.92,-deep-.70),(10.97,-deep-.70),
        (10.79,-deep-.666),(10.42,-deep-.455),(10.35,-deep-.36)],'weather seal')
    # One compliant bulb on each closing edge. No hanging tails in the open doorway.
    for name,material,centre,sections in [
        ('meeting bulb','mat_0027',.97,[(1.69,270.5,.18,0.),(1.78,270.6,.21,.075),(1.81,270.59,.25,.23),
            (1.84,270.52,.27,.37),(1.80,270.49,.28,.59),(1.62,270.32,.28,.72),
            (1.43,270.21,.27,.79),(1.10,270.06,.21,.82)]),
        ('captive foot','Anodic1036',2.375,[(.90,270.45,.09,0.),(.946,270.51,.126,.046),
            (.945,270.5,.126,.246),(.895,270.44,.11,.31),(.781,270.37,.112,.35),
            (.619,270.30,.107,.36)])]:
        record(make(name,material,[[rectangle(sign*centre,137.5,*p)for p in sections]],closed=False),'own leaf closing edge')
for key in meta['plungers']:
    name=key['moves'][0]
    if not name.startswith('H05 | '):continue
    ob=bpy.data.objects[name]
    m=ob.data
    m.materials[0]=bpy.data.materials['Touch1045']
    uv=m.uv_layers.active
    for f in m.polygons:
        for j in f.loop_indices:
            x,ny,z=ob.matrix_world@m.vertices[m.loops[j].vertex_index].co
            uv.data[j].uv=(.77+(x-211+(-ny-282 if abs(f.normal.x)>.65 else 0))/60,
                           .10+(z-102+(-ny-282 if abs(f.normal.z)>.65 else 0))/8)
    measure(ob,rows[name])
assert len([k for k in rows if 'rocker' in k and rows[k]['finish']=='Touch1045'])==3
save(src,meta,rows,out,'K01-HAB-glass'+out.name[-3:]+'.blend')
