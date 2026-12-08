"""Removable tread plates, true cut-outs and nearly flush abrasive strips. Work in ship cm."""
import bpy, bmesh, math, json, sys
from pathlib import Path
lab=Path(__file__).resolve().parents[2]
edge_revision='--edge-r3' in sys.argv
out=lab/'Automation/Evidence'/('ServiceSillR3' if edge_revision else 'ServiceSillR2')
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0,str(Path(bpy.utils.resource_path('LOCAL'))/'scripts/addons_core/io_scene_fbx'))
import fbx2json
tree,_=fbx2json.parse(str(lab/'SourceData/FBX/batch_010.fbx'),use_namedtuple=True)
nodes=next(n for n in tree.elems if n.id==b'Objects').elems
manifest=json.loads((lab/'SourceData/import-manifest.json').read_bytes())['parts']
rows=[r for r in manifest if abs(r['origin'][0]+695)<.01 and abs(r['origin'][2]-3.2)<.01 and abs(r['origin'][1])<75]
assert len(rows)==6
parts={}
materials=[bpy.data.materials.new(n) for n in ['Abrasive','Tread','Edge','Well']]
def ring(x,y,hx,hy,clip):
    return [(x+a,y+b) for a,b in [(hx-clip,hy),(-hx+clip,hy),(-hx,hy-clip),(-hx,-hy+clip),(-hx+clip,-hy),(hx-clip,-hy),(hx,-hy+clip),(hx,hy-clip)]]
def circular(x,y,r,n):
    return [(x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n)) for i in range(n)]
def shell(name,levels,material):
    n=len(levels[0][0]);verts=[(x,y,z) for pts,z in levels for x,y in pts]
    faces=[tuple(reversed(range(n)))]
    for i in range(len(levels)-1):
        k=i*n
        faces.extend((k+j,k+(j+1)%n,k+n+(j+1)%n,k+n+j) for j in range(n))
    faces.append(tuple(range(len(verts)-n,len(verts))))
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    mesh.materials.append(materials[material]);return obj
def cut(obj,cutter):
    mod=obj.modifiers.new('Machined opening','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.context.view_layer.objects.active=obj;bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
def expanded(poly,f):
    cx=sum(x for x,y in poly)/len(poly);cy=sum(y for x,y in poly)/len(poly)
    return [(cx+(x-cx)*f,cy+(y-cy)*f) for x,y in poly]
def rounded_inset(rect, inset, radius):
    # All inserts are rotated rectangles. Offset each edge by the same physical
    # distance so the two short ends do not acquire disproportionately wide gaps.
    from mathutils import Vector
    pts=list(map(Vector,rect))
    result=[]
    for i,p in enumerate(pts):
        back=(pts[i-1]-p).normalized()
        ahead=(pts[(i+1)%4]-p).normalized()
        assert abs(back.dot(ahead))<.0001
        centre=p+(back+ahead)*(inset+radius)
        for step in range(5):
            a=math.pi*.5*step/4
            result.append(tuple(centre-radius*(ahead*math.cos(a)+back*math.sin(a))))
    return result
strips=[]
for row in rows:
    id=row['id'];y0=round(row['origin'][1])
    geo=next(n for n in nodes if n.id==b'Geometry' and n.props[1].split(b'\0')[0]==id.encode())
    a=next(n for n in geo.elems if n.id==b'Vertices').props[0]
    xy=set((round(x*100,4),round(y0-y*100,4)) for x,y,z in zip(a[::3],a[1::3],a[2::3]) if z>0)
    assert len(xy)==4,xy
    poly=sorted(xy,key=lambda p:math.atan2(p[1]-y0,p[0]))
    strips.append((y0,poly))
    if edge_revision:
        outer=expanded(poly,1.016)
        def profile(d):
            return rounded_inset(outer,d,.90-d)
        parts[id]=[shell('Radiused abrasive '+id,[(profile(.45),2.94),(profile(.45),3.15),(profile(.48),3.22),(profile(.57),3.27)],0),
                   shell('Recessed bedding '+id,[(profile(.37),2.86),(profile(.37),2.98)],3)]
    else:
        insert=shell('Abrasive '+id,[(expanded(poly,.97),2.76),(expanded(poly,.97),3.20),(expanded(poly,.949),3.27)],0)
        parts[id]=[insert]
main=parts['part_01965']
# The backing tops out below the bottoms of the six Allen sockets.
main.append(shell('Pocket backing',[(ring(0,0,17.6,71.4,2.6),1.60),(ring(0,0,17.6,71.4,2.6),1.98)],3))
frame=shell('Folded perimeter',[(ring(0,0,17.6,71.4,2.6),1.87),(ring(0,0,17.5,71.3,2.55),2.32),(ring(0,0,16.3,70.4,2.15),3.17)],2)
cut(frame,shell('Frame aperture',[(ring(0,0,15.35,68.3,1.25),1.50),(ring(0,0,15.35,68.3,1.25),3.55)],2))
main.append(frame)
for centre in [-44.9,0,44.9]:
    plate=shell('Removable sheet '+str(centre),[(ring(0,centre,15.06,22.23,1.20),2.56),(ring(0,centre,15.06,22.23,1.20),3.07),(ring(0,centre,14.85,22.05,1.04),3.21)],1)
    for y0,poly in strips:
        if abs(y0-centre)<20:
            outer=expanded(poly,1.016)
            if edge_revision:
                # A single rolled arris in the tread metal, visible only where lit.
                levels=[(rounded_inset(outer,d,.90-d),z) for d,z in
                        [(.39,2.40),(.39,3.025),(.33,3.075),(.105,3.185),(0,3.21),(0,3.60)]]
            else:
                levels=[(outer,2.40),(outer,3.60)]
            cut(plate,shell('Strip pocket',levels,1))
    for x,y in [(11.9,centre+18.4),(-11.9,centre-18.4)]:
        cut(plate,shell('Tapered countersink',[(circular(x,y,.90,16),2.33),(circular(x,y,.90,16),2.84),(circular(x,y,1.33,16),3.23),(circular(x,y,1.33,16),3.55)],1))
        head=shell('Flush socket screw',[(circular(x,y,.85,16),2.59),(circular(x,y,.85,16),2.81),(circular(x,y,1.17,16),3.12)],2)
        cut(head,shell('Hex keyway',[(circular(x,y,.48,6),2.65),(circular(x,y,.48,6),3.50)],2))
        main.append(head)
    main.append(plate)
# Ship-space planar mapping covers the full sill. Four separate atlas bands.
for objs in parts.values():
    for obj in objs:
        mesh=obj.data;uv=mesh.uv_layers.new(name='UVMap')
        band=materials.index(mesh.materials[0])
        for loop in mesh.loops:
            x,y,z=mesh.vertices[loop.vertex_index].co
            uv.data[loop.index].uv=((y+76)/152,(band+0.5+x/42)/4)
        mesh.materials.clear()
        mesh.materials.append(materials[0])
# Export each component in its stock pivot, retaining editable objects in one assembly.
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/('K01-ServiceSill-R3.blend' if edge_revision else 'K01-ServiceSill-R2.blend')))
spec={}
for row in rows:
    id=row['id'];y0=round(row['origin'][1]);objs=parts[id]
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objs:
        for v in obj.data.vertices:
            x,y,z=v.co;v.co=(x/100,(y0-y)/100,(z-3.2)/100)
        bm=bmesh.new();bm.from_mesh(obj.data);bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(obj.data);bm.free()
        obj.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    if len(objs)>1:bpy.ops.object.join()
    obj=bpy.context.view_layer.objects.active
    obj.name='batch_010_'+id
    obj.data.calc_loop_triangles()
    spec[obj.name]={'triangles':len(obj.data.loop_triangles),'centreY':y0}
    bpy.ops.export_scene.fbx(filepath=str(out/(obj.name+'.fbx')),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=False,mesh_smooth_type='OFF',bake_anim=False)
(out/'design.json').write_text(json.dumps(spec,indent=2))
