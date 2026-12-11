"""Fit three countersunk screws into the original bezel and mould a separate optic in front of its opal source."""
import bpy,bmesh,json,math,sys,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).parent))
from fixture1064_probe import bvh,objects,support

source=Path(bpy.data.filepath)
target=Path(sys.argv[-1])
assert target.is_absolute() and target in [source.parent.with_name(source.parent.name+k) for k in ('64A','64B')]
backed=target.name.endswith('64B')
def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
meta=json.loads((source.parent/'changes.json').read_bytes())
assert sha(source)==meta['modelSHA256']
rows={r['object']:r for r in meta['changes']}
can=bvh(objects['can'])
trim=objects['trim ring']
fix=objects['flange fixings']
lens=objects['lens']

def circle(cx,cy,r,z,count,phase=0,hexagon=False):
    ring=[]
    for i in range(count):
        a=2*math.pi*i/count
        radius=r
        if hexagon:
            radius*=math.cos(math.pi/6)/math.cos((a+math.pi/6)%(math.pi/3)-math.pi/6)
        ring.append((cx+radius*math.cos(a+phase),cy+radius*math.sin(a+phase),z))
    return ring

def solid(name,rings):
    count=len(rings[0])
    pts=[v for ring in rings for v in ring]
    faces=[tuple(reversed(range(count)))]
    for j in range(len(rings)-1):
        for i in range(count):
            a=j*count+i;b=j*count+(i+1)%count
            faces.append((a,b,b+count,a+count))
    faces.append(tuple(range(len(pts)-count,len(pts))))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(pts,[],faces);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(mesh);bm.free()
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def replace_data(target,helpers,material):
    bm=bmesh.new()
    for o in helpers:bm.from_mesh(o.data)
    mesh=bpy.data.meshes.new(target.name+' machined')
    bm.to_mesh(mesh);bm.free()
    target.data=mesh;target.matrix_world=Matrix.Identity(4)
    mesh.materials.append(material)
    uv=mesh.uv_layers.new(name='UVMap')
    for loop in mesh.loops:
        v=mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(.5+(v.x-100)/8,.5+(v.y-140)/8)
    for o in helpers:
        orphan=o.data
        bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(orphan)
    bpy.context.view_layer.update()

def record(o,row):
    m=o.data;m.calc_loop_triangles()
    pts=[o.matrix_world@v.co for v in m.vertices]
    for p in pts:p.y=-p.y
    row.update(vertices=len(pts),triangles=len(m.loop_triangles),edges=len(m.edges),
               boundsMin=[min(p[i] for p in pts) for i in range(3)],
               boundsMax=[max(p[i] for p in pts) for i in range(3)])
    bm=bmesh.new();bm.from_mesh(m)
    assert all(e.is_manifold for e in bm.edges),o.name
    row['volumeCm3']=abs(bm.calc_volume());bm.free()
    row['sharpEdges']=sum(e.use_edge_sharp for e in m.edges)

screws=[]
seats=[]
for i,deg in enumerate((-90,30,150)):
    a=math.radians(deg)
    x,y=100+5.23*math.cos(a),140+5.23*math.sin(a)
    bottom=support(bvh(trim),x,y)
    assert abs(bottom-252.32)<.005
    def rings(profile):
        return [circle(x,y,r,z,36,a,hexagonal) for r,z,hexagonal in profile]
    cutter=solid('countersink tool',rings([(.32,252.12,False),(.32,252.321,False),(.158,252.478,False),(.158,252.64,False)]))
    boolean=trim.modifiers.new('Countersunk clearance','BOOLEAN')
    boolean.operation='DIFFERENCE';boolean.solver='EXACT';boolean.object=cutter
    bpy.context.view_layer.objects.active=trim
    bpy.ops.object.modifier_apply(modifier=boolean.name)
    orphan=cutter.data;bpy.data.objects.remove(cutter,do_unlink=True);bpy.data.meshes.remove(orphan)
    # Start inside the hex socket, fold the skin back out over the face and down the shank.
    screws.append(solid('recessed hex screw',rings([(.112,252.459,True),(.117,252.35,True),
           (.136,252.324,True),(.26,252.324,False),(.29,252.337,False),(.146,252.484,False),
           (.146,253.13,False)])))
    socket_end=support(can,x,y)
    if backed:
        assert socket_end is not None and abs(socket_end-252.5)<.005, socket_end
        # The existing metal barrel bears directly against the bezel.
        # Drill into it and leave over 9 mm of material behind the screw.
        outer=objects['can']
        bore=solid('blind bore tool',rings([(.149,252.4,False),(.149,253.22,False),(.07,253.26,False)]))
        mod=outer.modifiers.new('Blind tapped seat','BOOLEAN')
        mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=bore
        bpy.context.view_layer.objects.active=outer
        bpy.ops.object.modifier_apply(modifier=mod.name)
        orphan=bore.data;bpy.data.objects.remove(bore,do_unlink=True);bpy.data.meshes.remove(orphan)
    seats.append(dict(angle=deg,centre=[x,-y,252.324],holeRadius=.32,headRadius=.29,shankRadius=.146,canSeatZ=socket_end))
material=bpy.data.materials['mat_0034'] if backed else fix.data.materials[0]
replace_data(fix,screws,material)
rows[fix.name].update(finish=material.name,materialSlots=[material.name])
record(trim,rows[trim.name]);record(fix,rows[fix.name])
if backed:
    shell=objects['can']
    record(shell,rows[shell.name])
    assert not bvh(shell).overlap(bvh(fix))
# Moulded optical cover. Rounded shallow convex face, with six low-amplitude annular prisms.
# The existing opaque opal disc behind it remains the source. Light through the cover is spatially filtered.
profile=[(.09,253.765)]
for i in range(1,49):
    r=3.645*i/48
    sag=.215*(r/3.645)**2
    flute=.012*(.5-.5*math.cos(r*2*math.pi/.62))*min(1,r/.6)
    profile.append((r,253.765+sag+flute))
profile.extend([(3.65,254.006),(3.64,254.031)])
name='H20 | Downlight | moulded optical cover'
optic=solid(name,[circle(100,140,r,z,96) for r,z in profile])
mat=bpy.data.materials.new('Prism1064');optic.data.materials.append(mat)
uv=optic.data.uv_layers.new(name='UVMap')
for loop in optic.data.loops:
    v=optic.data.vertices[loop.vertex_index].co
    uv.data[loop.index].uv=(.5+(v.x-100)/7.30,.5+(v.y-140)/7.30)
for face in optic.data.polygons:face.use_smooth=len(face.vertices)==4
row=dict(rows[lens.name],object=name,finish='Prism1064',materialSlots=['Prism1064'],
         purpose='Rounded protective diffuser ahead of the opal emitter')
record(optic,row)
meta['changes'].append(row)
meta.update(parts=len(meta['changes']),triangleDelta=sum(r['triangles'] for r in meta['changes']))
bpy.context.view_layer.update()
fix_contacts=bvh(fix).overlap(bvh(trim))
# Coplanar bearing contacts between the captive boss and the back of the
# trim are intended. Reject every other screw-to-trim triangle overlap.
fix.data.calc_loop_triangles()
for a,b in fix_contacts:
    heights=[(fix.matrix_world@fix.data.vertices[i].co).z for i in fix.data.loop_triangles[a].vertices]
    assert backed and min(heights)>=252.499 and min(heights)<=252.501,(a,heights)
assert not bvh(optic).overlap(bvh(lens))
for seat in seats:
    x,y,z=seat['centre']
    assert support(bvh(trim),x,-y) is None
target.mkdir(exist_ok=True)
dest=target/('K01-HAB-'+target.name+'.blend')
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
meta.update(ticket=dest.stem,model=dest.name,modelSHA256=sha(dest),previous=source.name,
            previousSHA256=sha(source),optic64=dict(screws=seats,coverToSourceCm=.029))
(target/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
print('Optical assembly',len(seats),'through seats',len(fix_contacts),'unintended fastener/trim intersections')
