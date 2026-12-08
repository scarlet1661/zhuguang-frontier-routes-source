"""Build the removable service doorway grab rail in the port-facing jamb asset's local space."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

lab = Path(__file__).resolve().parents[2]
out = lab/'Automation/Evidence/ServiceGrip'
out.mkdir(exist_ok=True)
sys.path.insert(0, str(Path(bpy.utils.resource_path('LOCAL'))/'scripts/addons_core/io_scene_fbx'))
import fbx2json

bpy.ops.wm.read_factory_settings(use_empty=True)
parts = json.loads((lab/'SourceData/import-manifest.json').read_bytes())['parts']
jamb = next(p for p in parts if p['id']=='part_01067')
origin = jamb['origin']
slots = ['mat_0032','mat_0034','mat_0033','mat_0080']
materials = [bpy.data.materials.new(n) for n in slots]
for m,color in zip(materials,[(.35,.39,.40),(.09,.11,.12),(.63,.40,.16),(.22,.26,.28)]):
    m.diffuse_color=(*color,1)

def mesh(name,verts,faces,slot):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    obj=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(materials[slot])
    return obj

def prop(node,key):
    return next(c.props[0] for c in node.elems if c.id==key)

def groups(values,n):
    return list(zip(*(iter(values),)*n))

tree,_=fbx2json.parse(str(lab/'SourceData/FBX'/jamb['fbx']),use_namedtuple=True)
geo=next(g for n in tree.elems if n.id==b'Objects' for g in n.elems if g.id==b'Geometry' and g.props[1].split(b'\0')[0]==b'part_01067')
ids=prop(geo,b'PolygonVertexIndex')
faces=groups([i if i>=0 else ~i for i in ids],3)
assert len(faces)==jamb['triangles'] and all(i<0 for i in ids[2::3])
stock=mesh('Original jamb',groups(prop(geo,b'Vertices'),3),faces,0)
for uv in (g for g in geo.elems if g.id==b'LayerElementUV'):
    layer=stock.data.uv_layers.new(name=prop(uv,b'Name').decode())
    coords=groups(prop(uv,b'UV'),2)
    for i,idx in enumerate(prop(uv,b'UVIndex')):
        layer.data[i].uv=coords[idx]
norm=next(g for g in geo.elems if g.id==b'LayerElementNormal')
ns=groups(prop(norm,b'Normals'),3)
stock.data.normals_split_custom_set([ns[i] for i in prop(norm,b'NormalsIndex')])

def raw(point):
    x,y,z=(a-b for a,b in zip(point,origin))
    return (x*.01,-y*.01,z*.01)

def rings(name,sections,slot):
    n=len(sections[0])
    faces=[tuple(range(n))]
    for j in range(len(sections)-1):
        faces.extend((j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for i in range(n))
    faces.append(tuple(reversed(range((len(sections)-1)*n,len(sections)*n))))
    obj=mesh(name,[raw(p) for ring in sections for p in ring],faces,slot)
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    return obj

# The wall skin is at X=-721 cm. Spin the bent rail slightly toward the jamb
# so both returns can be read while approaching the doorway head-on.
wall=-721.
y=123.
reach=Vector((.83,-.5578,0)).normalized()
up=Vector((0,0,1))
side=up.cross(reach)
def pathpoint(d,z):
    return Vector((wall,y,z))+d*reach

def circle(c,a,b,r,n=20):
    return [c+r*(a*math.cos(math.tau*i/n)+b*math.sin(math.tau*i/n)) for i in range(n)]

def foot(z):
    sections=[]
    for dx,w,h in [(-.4,5.7,7.8),(.85,5.7,7.8),(1.24,5.20,7.30)]:
        c=1.7
        outline=[(w-c,h),(w,h-c),(w,-h+c),(w-c,-h),(-w+c,-h),(-w,-h+c),(-w,h-c),(-w+c,h)]
        sections.append([(wall+dx,y+a,z+b) for a,b in outline])
    rings('Folded mounting shoe',sections,3)
    for dz in (-5.4,5.4):
        center=Vector((wall,y,z+dz))
        yz=[Vector((0,1,0)),up]
        rings('Inset hex fixing',[circle(center+Vector((x,0,0)),*yz,r,12) for x,r in
                                  [(1.23,1.18),(1.47,.95),(1.47,.53),(1.25,.42)]],1)
    rings('Welded socket',[circle(pathpoint(d,z),side,up,r) for d,r in
                           [(1.0,3.55),(2.7,3.55),(3.3,2.92),(4.3,2.92)]],0)

foot(96)
foot(154)
segments=[(2.8,96,0),(8,96,0)]
for i in range(1,9):
    t=i*math.pi/16
    segments.append((8+5*math.sin(t),101-5*math.cos(t),t))
segments.append((13,149,math.pi/2))
for i in range(1,9):
    t=math.pi/2+i*math.pi/16
    segments.append((8+5*math.sin(t),149-5*math.cos(t),t))
segments.append((2.8,154,math.pi))
rings('One bent safety rail', [circle(pathpoint(d,z),side,up*math.cos(t)-reach*math.sin(t),2.15)
                              for d,z,t in segments],2)
def sleeve(name,profile,slot):
    rings(name,[circle(pathpoint(13,z),side,reach,r) for z,r in profile],slot)
sleeve('Replaceable ribbed grip',[(108,2.15),(108.8,2.61)]+
       [(z+dz,r) for z in range(110,139,4) for dz,r in [(0,2.61),(.45,2.47),(.95,2.47),(1.4,2.61)]]+
       [(141.2,2.61),(142,2.15)],1)
for z in (106.7,142):
    sleeve('Crimped end collar',[(z,2.18),(z+.15,2.70),(z+.98,2.70),(z+1.15,2.18)],0)

bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01_ServiceGrip.blend'))
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=stock
bpy.ops.object.join()
stock.name='batch_005_part_01067'
stock.data.calc_loop_triangles()
bpy.ops.export_scene.fbx(filepath=str(out/(stock.name+'.fbx')),use_selection=True,
                         object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
                         apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='OFF',bake_anim=False)
(out/'design.json').write_text(json.dumps(dict(triangles=len(stock.data.loop_triangles),original=jamb['triangles'],
    slots=slots,originCm=origin,wallX=wall,mountCentres=[[wall,y,96],[wall,y,154]],
    apertureEdgeY=89,handClearanceCm=13*reach.x-2.61),indent=2))
