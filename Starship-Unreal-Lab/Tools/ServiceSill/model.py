"""One visual-only K01 service sill. Dimensions below are in ship centimetres."""
import bpy, math, json, sys
from pathlib import Path
lab=Path(__file__).resolve().parents[2]
out=lab/'Automation/Evidence/ServiceSill'
out.mkdir(exist_ok=True)
sys.path.insert(0,str(Path(bpy.utils.resource_path('LOCAL'))/'scripts/addons_core/io_scene_fbx'))
import fbx2json
bpy.ops.wm.read_factory_settings(use_empty=True)
mats=['mat_0033','mat_0034','mat_0080','mat_0032']
materials=[bpy.data.materials.new(n) for n in mats]
for m,c in zip(materials,[(.61,.38,.21),(.16,.20,.22),(.21,.27,.31),(.51,.55,.56)]):
    m.diffuse_color=(*c,1)
def object_mesh(name,verts,faces,mat):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(materials[mat])
    return obj

# Asset is baked at the original marking pivot. Reuse its exact source triangle vertices.
source=lab/'SourceData/FBX/batch_010.fbx'
tree,_=fbx2json.parse(str(source),use_namedtuple=True)
objects=next(n for n in tree.elems if n.id==b'Objects')
geo=next(n for n in objects.elems if n.id==b'Geometry' and n.props[1].split(b'\0')[0]==b'part_01965')
xyz=next(n for n in geo.elems if n.id==b'Vertices').props[0]
indices=next(n for n in geo.elems if n.id==b'PolygonVertexIndex').props[0]
faces=[]; face=[]
for i in indices:
    face.append(i if i>=0 else ~i)
    if i<0:
        faces.append(face); face=[]
assert len(faces)==12
marker=object_mesh('Original amber insert',list(zip(xyz[::3],xyz[1::3],xyz[2::3])),faces,0)
# Plate coordinates relative to the centre of the six marks, rather than the FBX pivot.
def raw(x,y,z):
    return (x*.01,-(y+11)*.01,(z-3.2)*.01)
def outline(hx,hy,clip):
    return [(hx-clip,hy),(hx,hy-clip),(hx,-hy+clip),(hx-clip,-hy),(-hx+clip,-hy),(-hx,-hy+clip),(-hx,hy-clip),(-hx+clip,hy)]
def plate(name,y,rings,mat):
    points=[raw(x,yy+y,z) for hx,hy,clip,z in rings for x,yy in outline(hx,hy,clip)]
    faces=[tuple(reversed(range(8)))]
    for level in range(len(rings)-1):
        a=level*8
        faces.extend((a+i,a+(i+1)%8,a+8+(i+1)%8,a+8+i) for i in range(8))
    faces.append(tuple(range(len(points)-8,len(points))))
    return object_mesh(name,points,faces,mat)
plate('Perimeter shoe with bevelled nosing',0,[(17.6,71.4,2.8,1.60),(17.6,71.4,2.8,1.83),(16.45,70.25,2.4,2.72)],3)
plate('Inset seam bed',0,[(15.65,69.45,1.95,2.70),(15.45,69.25,1.8,2.83)],1)
for index,y in enumerate((-45.6,0,45.6)):
    plate('Bolt-in tread cassette '+str(index+1),y,[(14.95,22.4,1.75,2.80),(14.65,22.1,1.55,2.96)],2)
# Two end retainers, each with a recessed hex socket in a tapered steel seat.
# The socket has real depth and a bottom; none of these surfaces emit light.
def screw(x,y):
    coords=[]
    for r,z,n in [(1.32,2.97,12),(0.97,3.08,12),(.54,3.08,6),(.44,2.90,6)]:
        for i in range(n):
            angle=2*math.pi*i/n
            coords.append(raw(x+r*math.cos(angle),y+r*math.sin(angle),z))
    face=[]
    for i in range(12): face.append((i,12+i,12+(i+1)%12,(i+1)%12))
    for j in range(6):
        a=12+2*j;b=12+(2*j+1)%12;c=12+(2*j+2)%12
        face.extend([(a,24+j,b),(b,24+j,24+(j+1)%6,c),(24+j,30+j,30+(j+1)%6,24+(j+1)%6)])
    face.append(tuple(reversed(range(30,36))))
    object_mesh('Captive socket',coords,face,3)
for y in (-45.6,0,45.6):
    for dx,dy in [(10.9,17.5),(-10.9,-17.5)]: screw(dx,y+dy)
# Keep named pieces editable in the .blend; the client consumes one static mesh.
bpy.context.scene.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01-ServiceSill.blend'))
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=marker
bpy.ops.object.join()
marker.name='batch_010_part_01965'
uv=marker.data.uv_layers.new(name='UVMap')
for l in marker.data.loops:
    v=marker.data.vertices[l.vertex_index].co
    uv.data[l.index].uv=(v.x,v.y)
bpy.ops.export_scene.fbx(filepath=str(out/'batch_010_part_01965.fbx'),use_selection=True,object_types={'MESH'},axis_forward='-Y',axis_up='Z',
    apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=False,mesh_smooth_type='OFF',bake_anim=False)
marker.data.calc_loop_triangles()
(out/'design.json').write_text(json.dumps(dict(anchor='part_01965',shipCentreCm=[-695,0],shipBoundsCm=[[-712.6,-71.4,1.60],[-677.4,71.4,3.50]],triangles=len(marker.data.loop_triangles),originalTriangles=12,slotNames=mats),indent=2))
