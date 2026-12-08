"""Fit E2 to the three other fixed, walk-through Kestrel portals in ship coordinates."""
import importlib
import json
import math
import sys
from pathlib import Path

import bpy

lab=Path(__file__).resolve().parents[2]
out=lab/'Automation/Evidence/K01Frames730'
out.mkdir(exist_ok=True)
parts={r['id']:r for r in json.loads((lab/'SourceData/import-manifest.json').read_bytes())['parts']}
sys.path.insert(0,str(Path(bpy.utils.resource_path('LOCAL'))/'scripts/addons_core/io_scene_fbx'))
import fbx2json

def original(part):
    importlib.reload(fbx2json)  # the bundled reader retains its FBX version between calls
    tree,_=fbx2json.parse(str(lab/'SourceData/FBX'/part['fbx']),use_namedtuple=True)
    geometry=next(g for n in tree.elems if n.id==b'Objects' for g in n.elems
                  if g.id==b'Geometry' and g.props[1].split(b'\0')[0].decode()==part['id'])
    def prop(node,key):
        return next(n.props[0] for n in node.elems if n.id==key)
    def group(values,width):
        return list(zip(*(iter(values),)*width))
    ids=prop(geometry,b'PolygonVertexIndex')
    assert all(i<0 for i in ids[2::3]) and len(ids)==3*part['triangles'] and len(part['slots'])==1
    mesh=bpy.data.meshes.new(part['name'])
    mesh.from_pydata(group(prop(geometry,b'Vertices'),3),[],group([i if i>=0 else ~i for i in ids],3))
    mat=bpy.data.materials.new(part['slots'][0])
    mesh.materials.append(mat)
    for uv in (g for g in geometry.elems if g.id==b'LayerElementUV'):
        layer=mesh.uv_layers.new(name=prop(uv,b'Name').decode())
        coords=group(prop(uv,b'UV'),2)
        for j,k in enumerate(prop(uv,b'UVIndex')):
            layer.data[j].uv=coords[k]
    normals=next(g for g in geometry.elems if g.id==b'LayerElementNormal')
    values=group(prop(normals,b'Normals'),3)
    mesh.normals_split_custom_set([values[j] for j in prop(normals,b'NormalsIndex')])
    obj=bpy.data.objects.new(part['name'],mesh)
    bpy.context.collection.objects.link(obj)
    return obj

def make(port, anchor, axis, half, height, width, face_pairs, witnesses):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=parts[anchor]
    stock=original(p)
    ox,oy,oz=p['origin']
    meshes=[]
    for face,head,sense in face_pairs:
        # Along the posts the depth is constant all the way to the deck.
        # The boarding soffit and cockpit brow are offset; take up the offset
        # only above head height. Never translate the jamb into a moving leaf.
        def point(u,z,d):
            t=max(0,min(1,(z-(height-24))/24))
            depth=face+(head-face)*t+sense*d
            x,y=(depth,u) if axis=='X' else (u,depth)
            return ((x-ox)/100,(oy-y)/100,(z-oz)/100)
        coords=[]; polys=[]; mats=[]
        # The inner bend is almost square; radii grow outwards to preserve the clear opening.
        rings=[]
        for w,depth in [(0,-.22),(.26,.03),(1.15,.03),(1.48,-.07),
                        (2.70,-.07),(2.84,0),(width-.24,0),(width,-.16),(width,-.5)]:
            r=.03+w
            side=[(half+w,z,depth) for z in (.22,47.865,48.135,height-24)]
            side.extend((half-.03+r*math.cos(i*math.pi/16),
                         height-.03+r*math.sin(i*math.pi/16),depth) for i in range(9))
            ring=side+[(-u,z,d) for u,z,d in reversed(side)]
            rings.append(ring)
        count=len(rings[0])
        for ring in rings:
            coords.extend(point(*v) for v in ring)
        for j,mat in enumerate((1,1,0,0,0,0,0,0)):
            for i in range(count-1):
                if j>=5 and i in (1,count-3):continue  # butt seam through outer skin only
                a=j*count+i
                polys.append((a,a+1,a+count+1,a+count))
                mats.append(mat)
        mesh=bpy.data.meshes.new(port+' formed return')
        mesh.from_pydata(coords,[],polys)
        mesh.update()
        for name in ('mat_0034','mat_0080'):
            mesh.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
        # The two ship-coordinate bases have opposite handedness in Blender.
        for poly,idx in zip(mesh.polygons,mats,strict=True):
            poly.material_index=idx
        # Determine front winding from a flat post, then keep the fold winding coherent.
        ref=next(poly for poly in mesh.polygons if abs(poly.normal.x if axis=='X' else poly.normal.y)>.95)
        component=ref.normal.x if axis=='X' else -ref.normal.y
        if component*sense<0:
            mesh.flip_normals()
        uv=mesh.uv_layers.new(name='UVMap')
        for loop in mesh.loops:
            v=mesh.vertices[loop.vertex_index].co
            uv.data[loop.index].uv=(v.y if axis=='X' else v.x,v.z)
        obj=bpy.data.objects.new(mesh.name,mesh)
        bpy.context.collection.objects.link(obj)
        meshes.append(obj)
    name=Path(p['fbx']).stem+'_'+anchor
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(port+'.blend')))
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active=stock
    bpy.ops.object.join()
    stock.name=name
    stock.data.calc_loop_triangles()
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
        mesh_smooth_type='OFF',bake_anim=False)
    return dict(port=port,name=name,axis=axis,clearWidthCm=half*2,undersideCm=height,
        faceAndHeaderPlanesCm=face_pairs,skinWidthCm=width,witnessParts=witnesses,anchor=anchor,
        slots=[m.name for m in stock.data.materials],triangles=len(stock.data.loop_triangles),
        retainedOriginalTriangles=p['triangles'],lowerToUpperStepCm=0)

if __name__=='__main__':
    rows=[
        make('cargo','part_02333','X',89.02,250.02,11.88,
             [(-187.21,-187.21,1),(-212.79,-212.79,-1)],['part_02332','part_02334','part_02335']),
        make('cockpit','part_01041','X',90.02,250.02,7.87,
             [(400.32,407.22,-1),(457.68,452.78,1)],['part_01000','part_01006','part_01022','part_01028']),
        make('boarding','part_01117','Y',89.02,267.52,20.78,
             [(320.76,307.26,-1),(349.19,349.19,1)],['part_01121','part_01148','part_01114'])]
    (out/'profiles.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
