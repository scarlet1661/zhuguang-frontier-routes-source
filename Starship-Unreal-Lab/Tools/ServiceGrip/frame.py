"""Folded face skins and bolted corner splices for the service entrance."""
import json
import math
from pathlib import Path

import bmesh
import bpy

lab = Path(__file__).resolve().parents[2]
source = lab/'Automation/Evidence/ServiceGuardPanelFour'
out = source.parent/'ServiceEntryFrame'
out.mkdir(exist_ok=True)
design = json.loads((source/'design.json').read_bytes())
bpy.ops.wm.open_mainfile(filepath=str(source/'K01_ServiceGuardPanel.blend'))
jamb = bpy.data.objects['Original jamb']
ox, oy, oz = design['originCm']
steel = bpy.data.materials['mat_0032']
brushed = bpy.data.materials['mat_0080']
recess = bpy.data.materials['mat_0034']
added = []

def formed(name, rings, material):
    count = len(rings[0])
    faces = [tuple(range(count))]
    for j in range(len(rings)-1):
        for i in range(count):
            a, b = j*count+i, j*count+(i+1)%count
            faces.append((a,b,b+count,a+count))
    faces.append(tuple(range((len(rings)-1)*count,len(rings)*count)))
    mesh = bpy.data.meshes.new(name)
    coords = [((x-ox)/100,(oy-y)/100,(z-oz)/100) for ring in rings for x,y,z in ring]
    mesh.from_pydata(coords,[],faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    layer = mesh.uv_layers.new(name='UVMap')
    for loop in mesh.loops:
        v = mesh.vertices[loop.vertex_index].co
        layer.data[loop.index].uv = (v.y+v.x,v.z)
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    added.append(obj)

for s in (-1,1):
    # Shallow hat section: narrow bright inner return, long brushed strike face.
    profile = [(-717.78,89.25),(-715.60,89.25),(-714.85,90.35),
               (-714.85,96.4),(-716.35,98.4),(-717.78,98.4)]
    for z0,z1 in [(5.8,47.9),(48.55,229.8)]:
        formed('Jamb folded liner', [[(x,s*y,z) for x,y in profile] for z in (z0,z1)],brushed)
    # Overlapping L-shaped saddle, with a pressed peripheral bevel.
    back = [(89.20,230.35),(97.8,230.35),(101,233.55),(101,257.5),
            (98.5,260),(77,260),(70,253),(70,250.35),(89.20,250.35)]
    front = [(90.05,231.25),(97.45,231.25),(100.1,233.9),(100.1,257.1),
             (98.1,259.1),(77.4,259.1),(70.9,252.65),(70.9,251.25),(90.05,251.25)]
    formed('Corner splice', [[(x,s*y,z) for y,z in contour] for x,contour in
                             [(-717.8,back),(-714.65,back),(-713.7,front)]],steel)
    for y,z in [(94.8,236.1),(81.8,255.2)]:
        # Annular lip surrounds a shallow, six-sided tool recess.
        rings = [[(x,s*(y+r*math.cos(i*math.tau/6)),z+r*math.sin(i*math.tau/6))
                  for i in range(6)] for x,r in
                 [(-713.76,1.46),(-713.48,1.25),(-713.48,.64),(-713.69,.52)]]
        formed('Splice fixing',rings,brushed)
        added[-1].data.materials.append(recess)
        added[-1].data.polygons[-1].material_index=1

# Continuous folded lower lip ends in a visible assembly seam at each splice.
head_profile = [(-717.76,250.35),(-715.80,250.35),(-714.85,251.4),
                (-714.85,253.6),(-716.2,254.4),(-717.76,254.4)]
formed('Header lower return', [[(x,y,z) for x,z in head_profile] for y in (-69.45,69.45)],brushed)

for obj in added:
    coords = [(ox+100*v.co.x,oy-100*v.co.y,oz+100*v.co.z) for v in obj.data.vertices]
    # Each component stays wholly above the aperture or beside it.
    assert min(z for x,y,z in coords)>=250 or min(y for x,y,z in coords)>=89 or max(y for x,y,z in coords)<=-89 or obj.name.startswith('Corner splice')
    if obj.name.startswith('Corner splice'):
        obj.data.calc_loop_triangles()
        for tri in obj.data.loop_triangles:
            vertices = [coords[i] for i in tri.vertices]
            # Separate the two arms of the concave corner at the aperture.
            if min(abs(y) for _,y,_ in vertices)<89 and min(z for _,_,z in vertices)<250:
                from mathutils.geometry import intersect_tri_tri_2d
                from mathutils import Vector
                yz = [Vector((abs(y),z)) for _,y,z in vertices]
                aperture = [Vector(p) for p in [(0,0),(89,0),(89,250),(0,250)]]
                for a,b,c in [(0,1,2),(0,2,3)]:
                    assert not intersect_tri_tri_2d(*yz,aperture[a],aperture[b],aperture[c])

bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01_ServiceEntryFrame.blend'))
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=jamb
bpy.ops.object.join()
jamb.name='batch_005_part_01067'
jamb.data.calc_loop_triangles()
total=len(jamb.data.loop_triangles)
design.update(triangles=total, frameTriangles=total-design['triangles'], apertureWidthCm=178,
              cornerInspectPoints=[[x,s*y,z] for s in (-1,1) for x,y,z in [(-713.7,98.1,259.1),(-714.85,90.35,229.8)]])
bpy.ops.export_scene.fbx(filepath=str(out/(jamb.name+'.fbx')),use_selection=True,object_types={'MESH'},
    axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='OFF',bake_anim=False)
(out/'design.json').write_text(json.dumps(design,indent=2))
