"""Exterior registration plate in ship cm. Front faces +Y, inscription viewed from the ladder."""
import bpy, bmesh, sys, math
from pathlib import Path
target=Path(sys.argv[sys.argv.index('--')+1])
assert target.is_absolute() and target.name=='SM_SillOuter.fbx'
bpy.ops.wm.read_factory_settings(use_empty=True)
V,F,uv=[],[],[]
def pt(x,z,d):
    V.append((x*.01,-d*.01,z*.01))
    uv.append((.5+x/92,.5+z/11.6))
    return len(V)-1
def rim(inset,d):
    ring=[]
    for j,(x,z) in enumerate(((45.,4.8),(-45.,4.8),(-45.,-4.8),(45.,-4.8))):
        for i in range(11):
            a=(j+i/10)*math.pi/2
            ring.append(pt(x+(1.-inset)*math.cos(a),z+(1.-inset)*math.sin(a),d))
    return ring
def strip(a,b):
    for k in range(len(a)):
        F.append((a[k-1],a[k],b[k],b[k-1]))
loops=[rim(i,d) for i,d in ((.07,0.),(0.,.07),(0.,.23),(.015,.284),(.054,.325),(.11,.34))]
for a,b in zip(loops,loops[1:]):strip(a,b)
# The open back meets a continuous, solid carrier. No second skin on the mating plane.
ring=loops[-1]
centre=pt(0,0,.34)
for i in range(len(ring)):F.append((centre,ring[i-1],ring[i]))
# Two countersunk collars at the retention points. The ink includes their slots.
for side in (-1,1):
    bands=[]
    for width,d in ((.69,.34),(.61,.402),(.51,.42),(.44,.386)):
        bands.append([pt(42.75*side+width*math.cos(i*math.pi/12),width*math.sin(i*math.pi/12),d) for i in range(24)])
    for a,b in zip(bands,bands[1:]):strip(a,b)
    cap=pt(42.75*side,0,.386)
    for k in range(24):F.append((cap,bands[-1][k-1],bands[-1][k]))
mesh=bpy.data.meshes.new('SM_SillOuter')
mesh.from_pydata(V,[],F)
assert not mesh.validate()
mesh.materials.append(bpy.data.materials.new('M_Sill'))
layer=mesh.uv_layers.new(name='UVMap')
for loop in mesh.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
mesh.update()
assert all(mesh.polygons[i].normal.y<-.999 for i in range(220,264))
bm=bmesh.new()
bm.from_mesh(mesh)
bmesh.ops.triangulate(bm,faces=list(bm.faces))
bm.to_mesh(mesh)
bm.free()
obj=bpy.data.objects.new('SM_SillOuter',mesh)
bpy.context.collection.objects.link(obj)
obj.select_set(True)
bpy.context.view_layer.objects.active=obj
bpy.ops.export_scene.fbx(filepath=str(target),use_selection=True,object_types={'MESH'},axis_forward='-Y',
    axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=False,
    mesh_smooth_type='OFF',bake_anim=False,use_tspace=True)
print("Hatch plate",len(mesh.polygons))
