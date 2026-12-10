"""R34 living quarters / mounted to measured ship-space surfaces."""
from pathlib import Path
import sys, json, hashlib, math
import bpy,bmesh
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

out, change = map(Path,sys.argv[-2:])
src=Path(bpy.data.filepath)
assert out.is_absolute() and change.is_absolute() and src.stem=='K01-HAB-H02'
out.parent.mkdir(exist_ok=True,parents=True)
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
old=json.loads((src.parent/'changes.json').read_bytes())
assert old['modelSHA256']==sha(src)
parts=old['changes']
kept=len(parts)
coll=bpy.data.collections.new("H03 | field fittings")
bpy.context.scene.collection.children.link(coll)
metal,steel,bright,seal,rail,trim,blue,amber="mat_0238","mat_0003","mat_0081","mat_0027","mat_0233","mat_0004","graphite","amber"
for key,color in [(blue,(.06,.13,.19,1)),(amber,(.83,.34,.03,1)),(bright,(.58,.61,.63,1))]:
    if not bpy.data.materials.get(key):
        bpy.data.materials.new(key).diffuse_color=color
def emit(label,mat,bm,bevel=0,smooth=False):
    if bevel:
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=3,affect="EDGES",clamp_overlap=True)
    for v in bm.verts: v.co.y*=-1
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.normal_update()
    if bm.calc_volume(signed=True)<0:
        bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        bm.normal_update()
    assert bm.calc_volume(signed=True)>0,label
    if smooth:
        for face in bm.faces:face.smooth=len(face.verts)==4
        for edge in bm.edges:edge.smooth=edge.calc_face_angle(0)<.65
    assert all(e.is_manifold for e in bm.edges),label
    mesh=bpy.data.meshes.new(label)
    mesh.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    bm.to_mesh(mesh);bm.free();mesh.update()
    o=bpy.data.objects.new('H03 | '+zone+' | '+label,mesh);coll.objects.link(o)
    pts=[(v.co.x,-v.co.y,v.co.z) for v in mesh.vertices]
    parts.append(dict(object=o.name,action='add',zone=zone,finish=mat,triangles=sum(len(f.vertices)-2 for f in mesh.polygons),
        boundsMin=[round(min(c),4) for c in zip(*pts)],boundsMax=[round(max(c),4) for c in zip(*pts)],support=support))
def block(name,mat,c,d,r=.12,tilt=0):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:v.co=Vector(c)+Matrix.Rotation(tilt,3,'X')@Vector([a*b for a,b in zip(v.co,d)])
    emit(name,mat,bm,r)
def pipe(name,mat,points,r,n=16,hollow=False):
    path=list(map(Vector,points));bm=bmesh.new();rings=[]
    t=(path[1]-path[0]).normalized();u=t.orthogonal().normalized()
    for i,p in enumerate(path):
        tangent=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
        u=t.rotation_difference(tangent)@u;t=tangent
        v=t.cross(u)
        radius=r if isinstance(r,(float,int)) else r[i]
        rings.append([bm.verts.new(p+radius*(u*math.cos(math.tau*k/n)+v*math.sin(math.tau*k/n))) for k in range(n)])
    if hollow:
        rings.append(rings[0])
    else:
        for row in (rings[0],rings[-1]):bm.faces.new(row)
    for a,b in zip(rings,rings[1:]):
        for k in range(n):bm.faces.new([a[k-1],a[k],b[k],b[k-1]])
    emit(name,mat,bm,0,n>=14)
def pin(name,mat,a,b,r,n=16):pipe(name,mat,[a,b],r,n)
def curve(p,q,r,s,n=18):
    return [Vector(p)*(1-t)**3+Vector(q)*(3*t*(1-t)**2)+Vector(r)*(3*t*t*(1-t))+Vector(s)*t**3 for t in [i/n for i in range(n+1)]]
def sleeve(name,mat,x,y,z,h,r,inner,n=40):
    bm=bmesh.new();rows=[]
    for a,b in ((r,z),(r,z+h),(inner,z+h),(inner,z)):
        rows.append([bm.verts.new((x+a*math.cos(i*math.tau/n),y+a*math.sin(i*math.tau/n),b)) for i in range(n)])
    for a,b in zip(rows,rows[1:]+rows[:1]):
        for k in range(n):bm.faces.new([a[k-1],a[k],b[k],b[k-1]])
    emit(name,mat,bm,0,True)

# H03 built against measured surfaces in the installed H02 cabin.
def cheek(name,x,width,points,mat,r=.18):
    bm=bmesh.new()
    a,b=[[bm.verts.new((x+side*width/2,y,z)) for y,z in points] for side in (-1,1)]
    bm.faces.new(a);bm.faces.new(b)
    for k in range(len(a)):bm.faces.new([a[k-1],a[k],b[k],b[k-1]])
    emit(name,mat,bm,r)
def boss(x,y,z,sign=1):
    pipe('countersunk sleeve',metal,[(x,y+sign*i,z) for i in (0,.08,.16,.23)],[.74,.74,.67,.54],24)
    pin('recess',seal,(x,y+sign*.23,z),(x,y+sign*.26,z),.29,6)
def bend(name,m,pts,r):
    points=[]
    for i in range(0,len(pts)-1,3):points.extend(curve(*pts[i:i+4],12)[1 if i else 0:])
    pipe(name,m,points,r,24)
zone='Mess trusses';support='part_00180 / underside Z83.95, part_00197 liner Y293.40'
for x in [185,274]:
    block('isolator',seal,(x,254,83.635),(6.2,68,.60),.23)
    block('folded flange',metal,(x,254,82.905),(5.8,68,.86),.24)
    block('load spreader','mat_0234',(x,291.692,62),(8,3.4,42),.87)
    cheek('curved web',x,2.5,[(224,82.475),(290,82.475),(290,43),(284,43),(278,49),(271,57),(262,64),(252,69),(240,73),(227,77)],rail,.48)
    for face in [-1,1]:
        bend('rolled lower flange',steel,[(x+face*1.25,284,45),(x+face*1.25,265,70),(x+face*1.25,249,70),(x+face*1.25,228,78)],.49)
    for dx in (-2.65,2.65):
        for z in (47,78):boss(x+dx,290,z,-1)
zone='Mess reading strip';support='part_00197 / press formed back Z165..187'
for x in (147,262):
    block('flush wall isolator',seal,(x,292.79,175),(6,1.2,14),.52)
    cheek('lamp hanger',x,4.5,[(292.19,168.4),(292.19,181.6),(284,181.6),(278,177.8),(278,174.2),(287,174.2),(290,168.4)],'mat_0234',.62)
    boss(x,289.7,171,-1)
block('anodised body',rail,(204.5,284,176.8),(110.5,13,4.4),1.22)
block('opal diffuser','fine',(204.5,283.8,174.34),(107,8,.55),.23)
block('visor returned edge',metal,(204.5,277.36,177.25),(112,1.48,3.9),.71)
for x in (155,177,199,221,243):
    block('folded heat sink','mat_0234',(x+5.5,284,179.5),(19,9,1),.4)
for x in (147,262):
    pin('pivot seat',rail,(x,278,176),(x,277.3,176),1.48,32)
    boss(x,277.3,176,-1)
zone='Bunk soft stowage';support='part_01301 fitted organizer Y-305.84'
block('laminated backing','mat_0234',(211,-305.21,177.6),(109,1.26,26.5),.59)
for z in (165.8,189.4):
    block('welted border',rail,(211,-304.13,z),(107.5,.9,1.2),.41)
    for x in (159,189,228,263):boss(x,-303.68,z)
# Hollow rolled-mouth pockets. The upper rim stands proud of the backing, with room for a hand.
for x,w,h in ((174.8,28,17),(208.5,36,20),(245,34,17.7)):
    def surface(u,v):
        sag=math.sin(math.pi*u)
        return (x+(u-.5)*w,-304.58+(.42+5.8*(sag**.52))*(.995*math.sin(v*1.78))+.31*math.sin(16*u+v*2)*sag,167+h*v-(2.5*sag+.42*math.sin(8*u))*v*v)
    bm=bmesh.new()
    for depth in (0,.29):
        grid=[[bm.verts.new(Vector(surface(k/38,j/12))+Vector((0,depth,0))) for k in range(39)] for j in range(13)]
        for j in range(12):
            for k in range(38):bm.faces.new([grid[j][k],grid[j][k+1],grid[j+1][k+1],grid[j+1][k]])
        outer=grid[0]+[row[-1] for row in grid[1:-1]]+grid[-1][::-1]+[row[0] for row in grid[-2:0:-1]]
        if depth:
            for i in range(len(outer)):bm.faces.new([outer[i-1],outer[i],prev[i],prev[i-1]])
        prev=outer
    emit('shaped woven bellows','weave',bm,0,True)
    for v in (0,1):
        pipe('bound edge','mat_0234',[Vector(surface(i/38,v))+Vector((0,.2,0)) for i in range(39)],.38,16)
    for u in (0,1):block('edge binding','mat_0234',(x+(u-.5)*w,-304.01,167+h*.50),(.95,1.15,h+.5),.37)
    for i in range(2,37,2):
        pin('lockstitch',trim,Vector(surface(i/38,.93))+Vector((0,.32,0)),Vector(surface((i+.92)/38,.93))+Vector((0,.32,0)),.052,8)
    block('pull tab','mat_0012',(x,-298.25,167+h-3.85),(4,1,3.2),.42)
    pin('press stud',metal,(x,-297.75,167+h-4.2),(x,-297.14,167+h-4.2),.62,22)
zone='Galley overhead';support='part_00172 / cabinet top Z218.95'
block('gasket',seal,(-65,-231,219.40),(133,16,.90),.34)
block('hood pan',rail,(-65,-231,220.53),(132,15,1.36),.62)
for x in (-126,-65,-4):
    cheek('header return',x,4,[(-238,221.21),(-238,232),(-230,232),(-220,226),(-220,221.21)],'fine',.68)
for x in (-95.5,-34.5):
    block('recessed intake',seal,(x,-233.5,226.05),(57,2,9.68),.79)
    for z in (222.45,224.73,227.01,229.29):
        block('louvre',steel,(x,-229.4,z),(57,6.6,.64),.25,-.22)
    block('upper return',rail,(x,-231,231.6),(57,12,1.40),.52)
zone='Galley restraint';support='port galley wall Y-308.14 / return to berth'
for x in (35,75):
    block('flush pad',seal,(x,-307.659,129),(6,.94,9),.45)
    block('stand-off','mat_0234',(x,-306.18,129),(5.6,2.04,8.7),.64)
    for z in [126.25,131.75]:boss(x,-305.16,z)
bend('restraint',metal,[(35,-305.16,129),(35,-299,129),(35,-296,129),(41,-296,129),(51,-296,129),(59,-296,129),(69,-296,129),(75,-296,129),(75,-299,129),(75,-305.16,129)],1.13)
pin('grip',rail,(43,-296,129),(67,-296,129),1.33,36)
for x in (42.55,67.45):pin('crimp',steel,(x-.45,-296,129),(x+.45,-296,129),1.4,32)

zone='Bunk soft stowage';support='H03 outer pockets, inside lip'
# Folded chart and softbound manual held behind the stitched rim.
for x,w,top,finish in ((174,16,188.2,'fine'),(245,21,190.2,blue)):
    z=177.2
    block('spine',finish,(x,-303.06,(top+z)/2),(w,1.74,top-z),.54)
    block('leaves',trim,(x+.15,-303.04,top-.13),(w-1.03,1.12,.42),.17)
    block('cover seam',metal,(x-w*.5+1.4,-302.12,top-3.2),(.24,.15,5.15),.067)
    block('index band','mat_0234',(x+1,-302.11,top-2.86),(w*.6,.18,.56),.08)
    block('page marker',amber,(x+2.9,-302.9,top+.23),(1.47,.33,.45),.11)
zone='Mess reading strip';support='H03 task light lens and end control'
block('brushed glare lip',steel,(204.5,276.94,175.06),(109,1.85,.5),.21)
for x in (155.6,253.4):
    block('end clip',metal,(x,276.42,177),(1.2,.42,3.5),.21)
pin('lamp thumb wheel',metal,(161,276.62,177.21),(161,275.39,177.21),1.53,32)
pin('rotary pad',rail,(161,275.39,177.21),(161,275.2,177.21),1.16,32)
block('index',amber,(161,275.13,177.92),(.18,.14,.78),.06)
# Contoured rolled edges follow the existing fronts. Slightly polished contact areas only.
zone='Mess trusses';support='part_00180 / front Y200 rolled edge'
for x,w in ((224,110),(333,107.92)):
    block('satin leading edge',metal,(x,199.78,85.75),(w,.424,1.10),.20)
zone='Galley restraint';support='part_00164 / upper bullnose at Y-182.45'
block('counter nosing',metal,(-65,-182.20,106.04),(169,.46,1.26),.219)
for x in (-146,16):
    block('returned cap','mat_0012',(x,-181.84,106.04),(4.1,.26,1.01),.12)
bpy.context.view_layer.update()
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from surface1030 import load_meshes
def tree(o):
    v=np.array([tuple(o.matrix_world@q.co) for q in o.data.vertices])*[1,-1,1]
    return v.min(0), v.max(0), BVHTree.FromPolygons(v,[f.vertices[:] for f in o.data.polygons])
add={o.name:tree(o) for o in coll.objects}
hit=[]
def test(key,v,ix):
    lo,hi=v.min(0),v.max(0)
    t=None
    for name,(a,b,tr) in add.items():
        if (np.minimum(hi,b)-np.maximum(lo,a)<.003).any():continue
        if t is None:t=BVHTree.FromPolygons(v.tolist(),ix.tolist(),all_triangles=True)
        crosses=t.overlap(tr)
        if crosses:hit.append([key,name,len(crosses)])
for key,(v,ix) in load_meshes(out.parents[1]).items():test(key,v,ix)
for row in parts[:kept]:
    o=bpy.data.objects[row['object']]
    test(o.name,np.array([tuple(o.matrix_world@q.co) for q in o.data.vertices])*[1,-1,1],np.array([t.vertices[:] for t in o.data.loop_triangles]))
print('CONTACTS',len(hit),hit[:6])
change.with_name('contacts.json').write_text(json.dumps(hit,indent=1))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
old.update(ticket=out.stem,author='Codex',previous=src.name,previousSHA256=sha(src),model=out.name,modelSHA256=sha(out),changes=parts,parts=len(parts),retained=kept,triangleDelta=sum(p['triangles'] for p in parts))
change.write_text(json.dumps(old,ensure_ascii=False,indent=1))
print('H03',len(parts),kept,old['triangleDelta'])
