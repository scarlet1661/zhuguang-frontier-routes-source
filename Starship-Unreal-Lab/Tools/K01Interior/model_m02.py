"""R34 aft service bay. Author in ship centimetres, retain M01 except for named replacements."""
from pathlib import Path
import sys, json, hashlib, math
import bpy,bmesh
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

out, change = map(Path,sys.argv[-2:])
src=Path(bpy.data.filepath)
assert out.is_absolute() and change.is_absolute() and src.stem=='K01-AFT-M01'
out.parent.mkdir(exist_ok=True,parents=True)
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
old=json.loads((src.parent/'changes-m01.json').read_bytes())
assert old['modelSHA256']==sha(src)
parts=[]
for row in old["changes"]:
    if any(w in row["object"] for w in ("extinguisher","bottle strap","strap anchor","cable drop","cabinet entry","spare peg")):
        bpy.data.objects.remove(bpy.data.objects[row["object"]],do_unlink=True)
    else: parts.append(row)
kept=len(parts)
coll=bpy.data.collections.new("M02 | field fittings")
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
    mesh.materials.append(bpy.data.materials[mat])
    bm.to_mesh(mesh);bm.free();mesh.update()
    o=bpy.data.objects.new('M02 | '+zone+' | '+label,mesh);coll.objects.link(o)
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

zone='forward bulkhead starboard';support='M01 cup and wall bracket'
x,y=-747.2,153
profile=[(132,5.75),(132.12,6.02),(132.55,6.29),(133.3,6.48),(134,6.5),(163,6.5),(164.4,6.42),(165.6,6.13),(166.7,5.55),(167.7,4.65),(168.38,3.48),(168.8,2.25),(169,2.1)]
pipe('spun reservoir',blue,[(x,y,z) for z,r in profile],[r for z,r in profile],56)
for label,mat,z,h,r in [('shoe',rail,133.7,1.5,6.68),('ID ring',amber,159,2.7,6.56),('retainer',metal,149,3.1,6.91),('rubber liner',seal,148.7,3.7,6.63)]:
    sleeve(label,mat,x,y,z,h,r,6.63 if label=='retainer' else 6.5)
block('cam saddle',rail,(-754.6,153,150.5),(1.1,5.25,3.85),.25)
block('overcentre tab',steel,(-755.4,152.4,150.5),(.5,5,2.6),.18)
pin('cam pin',bright,(-755.05,154.7,148.85),(-755.05,154.7,152.15),.48)
block('strap mount',seal,(-740.245,153,150.5),(.09,1.4,3.1),.02)
for name,m,z,h,r in [('ferrule',metal,169,1.5,2.15),('valve base',rail,170.5,1.3,1.85),('housing',steel,171.8,3.8,1.64),('stem',bright,175.6,1.2,.76)]:
    pin(name,m,(x,y,z),(x,y,z+h),r,32)
support='valve housing'
for a,b,r,m,label in [(1.1,2.2,1.1,metal,'gauge stem'),(2.2,3.65,2.1,rail,'gauge case'),(3.65,3.87,1.88,bright,'bezel'),(3.87,3.94,1.6,trim,'dial')]:
    pin(label,m,(x-a,y,173.6),(x-b,y,173.6),r,36)
for tick in range(13):
    a=math.radians(-130+tick*260/12)
    def mark(r):return (x-3.985,y+math.sin(a)*r,173.6+math.cos(a)*r)
    pin('pressure scale',amber if tick>9 else rail,mark(.96 if tick%3==0 else 1.15),mark(1.43),.055,8)
pin('dial needle',rail,(x-4.04,y,173.6),(x-4.04,y-.64,174.33),.079,8)
pin('pivot hub',metal,(x-4.19,y,173.6),(x-3.94,y,173.6),.2,16)
block('fixed grip',rail,(x,158.75,173.45),(2.8,9.9,1.26),.38,-.14)
block('squeeze grip',blue,(x,158.15,177.3),(3.1,12.6,1.18),.35,.109)
block('squeeze pad',rail,(x,161.45,178.51),(3.65,6.38,.62),.19,.109)
for side in (-1,1):
    block('lever cheek',steel,(x+side*1.66,153.49,175.75),(.38,2.5,3.65),.17)
for yy in (145.4,160.6):
    for zz in (128,180):
        pin('bracket bolt',metal,(-740.2,yy,zz),(-740.8,yy,zz),.71,6)
pin('pivot',bright,(x-1.95,153.6,176.9),(x+1.95,153.6,176.9),.52,20)
pin('union',metal,(x,149.35,174),(x,151.8,174),1.17,8)
hose=curve((x,149.35,174),(x,144,174),(x,142.4,172),(x,142,165))+curve((x,142,165),(x-.4,140,158),(x-2,143.5,151),(x-2,143.5,145))[1:]
pipe('hose',seal,hose,.79,18)
pipe('nozzle',rail,[(x-2,143.5,z) for z in [145,144,142,138.8,138.5]],[1,1,1.32,1.52,1.52],28)
pin('hose crimp',metal,(x-2,143.5,144.6),(x-2,143.5,145.5),1.06)
block('nozzle keeper',steel,(-743.82,144.02,141.2),(7.24,1.68,2.3),.17)
sleeve('clip',metal,x-2,143.5,140.5,1.5,1.86,1.43)
zone='overhead distribution';support='crossfeed rail on four ceiling cleats'
for j,X in enumerate((-921,-911)):
    pin('line '+str(j),blue if j else steel,(X,-207.7,225),(X,207.7,225),1.97,28)
    for s in (-1,1):
        pin('socket '+str(j),rail,(X,s*205.1,225),(X,s*208.8,225),2.7,24)
        pin('witness '+str(j),amber,(X,s*204.1,225),(X,s*205.1,225),2.15,24)
for a in (-167,-49,49,167):
    top=238.7 if abs(a)<80 else 243.5
    block('cleat',steel,(-916,a,top-.6),(21,4.2,1.2),.23)
    for X in (-925,-907):
        pin('suspension',metal,(X,a,223.03),(X,a,top-1.2),.57)
        pin('stud',rail,(X,a,top-2.55),(X,a,top-1.2),1.22,6)
    block('saddle beam',rail,(-916,a,221.77),(20.5,3.9,1.15),.21)
    for X in (-921,-911):
        pin('saddle',metal,(X,a-1.8,225),(X,a+1.8,225),2.67,24)
for s,side in [(-1,'port'),(1,'starboard')]:
    zone='header pipes '+side;support='M01 ceiling feeders and cabinet top rail'
    block('trunk',rail,(-866,s*213.35,224.5),(134,8.9,13),.65)
    block('cover',steel,(-866,s*208.5,224.5),(133,.8,11.3),.23)
    for X in (-880,-838):
        block('splice ring',rail,(X,s*207.91,224.5),(1.05,.38,11.21),.11)
    for X in (-893,-865,-835):
        for i in range(7):
            block('vent return',rail,(X+2.3*i,s*207.96,224.7),(.93,.28,4.45),.13)
    for X in (-930,-901,-862,-829,-802):
        for h in (220.8,228.2):pin('quarter turn',metal,(X,s*207.8,h),(X,s*208.1,h),.55,12)
    for X,D in [(-905,-896),(-878,-867),(-826,-812)]:
        support='header gland to recessed cabinet top connector'
        block('socket plate',steel,(D,s*209.32,198.65),(11,1.36,9.8),.3)
        for dx in (-4,4):
            for h in (195.5,201.8):pin('pan head',metal,(D+dx,s*208.3,h),(D+dx,s*208.64,h),.4,12)
        pin('plug',metal,(D,s*205.8,198.65),(D,s*208.64,198.65),2.33,8)
        pin('strain relief',rail,(D,s*203.25,198.65),(D,s*205.8,198.65),1.53)
        P=(X,s*213.5,216.6);Q=(D,s*203.25,198.65)
        path=curve(P,(X,s*213.5,209),(X+2,s*198,211),(X+5,s*198,204))+curve((X+5,s*198,204),(X+6,s*198,200),(D,s*199,198.65),Q)[1:]
        pipe('flex',seal,path,1.0)
        pin('cap',metal,P,(X,s*213.5,215.1),1.32)
    zone='tool board '+side;support='backplate, socket clips and wrench keepers'
    block('socket channel',rail,(-954.55,s*135,168),(1.9,43,5.5),.34)
    block('folded rail',metal,(-951.65,s*135,165.38),(5.8,42,.65),.13)
    for i in range(7):
        Y=s*(118.5+5.5*i);r=1.24+.15*i
        pin('mandrel',seal,(-951.11,Y,165.705),(-951.11,Y,168),.69)
        sleeve('socket',bright,-951.11,Y,165.705,5.7+i*.41,r,r*.63,20)
        sleeve('knurl',rail,-951.11,Y,166.35,.84,r+.09,r,20)
    for Y in (123,147):
        for v in (-1,1):
            a=s*(Y+v*3.66)
            pin('wrench hook',metal,(-955.5,a,139.1),(-948.08,a,139.1),.84)
            pin('turned stop',rail,(-948.08,a,139.1),(-947.41,a,139.1),1.34)
    zone='deck '+side;support='M01 cabinet plinth to tread plate'
    for X in (-948,-775):
        for deg in (45,135,225,315):
            t=math.radians(deg)
            px=X+4.52*math.cos(t);py=s*(192.4+4.52*math.sin(t))
            pin('base washer',bright,(px,py,3),(px,py,3.25),.88,18)
            pin('base nut',rail,(px,py,3.25),(px,py,4.05),.7,6)
        sleeve('boot collar',steel,X,192.4*s,3.02,2.25,3.64,3.35)
    for X in ((-922,-907,-812,-798) if s<0 else (-922,-903,-841,-801)):
        block('mount pad',seal,(X,s*201.56,2.2),(10.1,2.88,.4),.07)
        block('mount base',steel,(X,s*201.13,2.935),(10.4,8.45,1.07),.26)
        block('mount web',steel,(X,s*204.55,9.12),(10.4,1.7,11.3),.18)
        for dx in (-3,3):
            pin('mount washer',bright,(X+dx,s*199.4,3.47),(X+dx,s*199.4,3.81),1.35)
            pin('mount nut',rail,(X+dx,s*199.4,3.81),(X+dx,s*199.4,4.89),1.05,6)
            pin('stud',metal,(X+dx,s*203.7,11.55),(X+dx,s*202.6,11.55),1.13,6)
        bm=bmesh.new()
        rows=[[bm.verts.new((X+dx,s*yy,z)) for yy,z in [(197.65,3.47),(203.7,3.47),(203.7,13.95)]] for dx in (-.65,.65)]
        for row in rows:bm.faces.new(row)
        for j in range(3):bm.faces.new([rows[0][j-1],rows[0][j],rows[1][j],rows[1][j-1]])
        emit('gusset',metal,bm,.12)


# C-02, part_00268. Bottom Z=4.0, forward-facing skin Y=-157.5.
# Seat the two rails on the actual tread bars, with isolators below the pump.
if out.stem != 'K01-AFT-M02R1':
    zone='deck port'
    support='C-02 pump part_00268 to port tread; twin isolation rails'
    for s in (-1,1):
        x=-860+s*27.8
        block('pump runner',rail,(x,-176.6,2.9),(10.8,51.4,1),.19)
        block('isolation pad',seal,(x,-180.4,3.7),(9.8,42.6,.6),.12)
        block('heel stop',steel,(x,-156.95,7.35),(10.8,1.1,7.9),.24)
        block('stop fold',steel,(x,-153.65,3.86),(10.8,5.5,.92),.17)
        for dx in (-3,3):
            pin('stop washer',metal,(x+dx,-156.4,8.4),(x+dx,-156.13,8.4),1.35)
            pin('stop head',rail,(x+dx,-156.13,8.4),(x+dx,-155.11,8.4),.96,6)
        pin('anchor flange',metal,(x,-153.4,4.32),(x,-153.4,4.66),1.65)
        pin('anchor nut',steel,(x,-153.4,4.66),(x,-153.4,5.84),1.24,6)
        block('rear anchor',rail,(x+s*9.15,-186,2.9),(7.5,9.2,1),.21)
        pin('rear washer',metal,(x+s*9.8,-186,3.4),(x+s*9.8,-186,3.72),1.57)
        pin('rear nut',steel,(x+s*9.8,-186,3.72),(x+s*9.8,-186,4.9),1.25,6)

bpy.context.view_layer.update()
objs=[o for o in bpy.data.objects if o.type=='MESH']
boxes={o:tuple((min(v),max(v)) for v in zip(*(o.matrix_world@Vector(c) for c in o.bound_box))) for o in objs}
def tree(o):
    bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world)
    t=BVHTree.FromBMesh(bm);bm.free();return t
from functools import lru_cache
tree=lru_cache(None)(tree)
pairs=[]
for obj in coll.objects:
    for other in objs:
        if other.name.startswith('M02 |') and other.name<=obj.name:continue
        if not all(min(h,b)-max(l,a)>.002 for (l,h),(a,b) in zip(boxes[obj],boxes[other])):continue
        n=len(tree(obj).overlap(tree(other)))
        if n:pairs.append((obj.name,other.name,n))
base=[p for p in pairs if not p[1].startswith(('M01 |','M02 |'))]
(out.parent/'contacts.json').write_text(json.dumps(dict(method='M02 vs all meshes incl hull, no shrink, AABB penetration > 0.002 cm then triangle overlaps',base=base,contacts=pairs),indent=1))
assert not base,base
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
old.update(ticket=out.stem,author='Codex',previous=src.name,previousSHA256=sha(src),model=out.name,modelSHA256=sha(out),
           changes=parts,parts=len(parts),retained=kept,uniqueMeshes=len({bpy.data.objects[p['object']].data.name for p in parts}),
           finishes=sorted({p['finish'] for p in parts}),triangleDelta=sum(p['triangles'] for p in parts))
change.write_text(json.dumps(old,ensure_ascii=False,indent=1),encoding='utf8')
print(len(parts),kept,old['triangleDelta'],'base',base[:10],'all',len(pairs))
