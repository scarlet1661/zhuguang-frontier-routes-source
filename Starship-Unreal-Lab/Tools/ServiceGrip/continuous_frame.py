"""One pressed U-shaped fascia around the complete maintenance entry and its nameplate."""
import json
import math
import os
from pathlib import Path

import bmesh
import bpy

lab = Path(__file__).resolve().parents[2]
source = lab / 'Automation/Evidence/ServiceGuardPanelFour'
finish = os.environ.get('WF_SERVICE_FINISH', '')
assert finish in ('', 'A', 'B')
out = source.parent / ('ServiceEntryFinish'+finish if finish else 'ServiceEntryContinuousR1')
out.mkdir(exist_ok=True)
design = json.loads((source/'design.json').read_bytes())
bpy.ops.wm.open_mainfile(filepath=str(source/'K01_ServiceGuardPanel.blend'))
jamb = bpy.data.objects['Original jamb']
ox, oy, oz = design['originCm']

# Each contour runs from foot to foot. Width varies continuously through the bends
# so the wider header carries the existing nameplate on the same sheet as the posts.
def contour(depth, width):
    cy = 89.25 + (94-89.25)*width
    cz = 250.25 + (273.15-250.25)*width
    radius = .55 + (7.15-.55)*width
    if finish == 'B':
        # Broader bends on both shoulders; leave the bottom of the opening uncut.
        cy -= 4*width
        cz -= 4*width
        radius += 4*width
    quarter = [(cy + radius*math.cos(i*math.pi/16),
                cz + radius*math.sin(i*math.pi/16)) for i in range(9)]
    side = [(cy+radius,5.3),*quarter]
    crown_z = cz + radius
    crown = []
    for y in (46,44,-44,-46):
        # Form a shallow recess around the existing dark sign carrier.
        recess = 1.55 if abs(y)==44 and .17 <= width <= .82 else 0
        crown.append((depth-recess,y,crown_z))
    return [(depth,y,z) for y,z in side] + crown + [(depth,-y,z) for y,z in reversed(side)]

section = [(-718.2,0),(-715.7,0),(-714.95,.035),(-714.95,.065),
           (-716.8,.11),(-716.8,.14),(-716.8,.17),(-716.8,.82),(-716.8,.85),
           (-716.8,.91),(-717.12,1),(-718.2,1),(-718.2,.85),(-718.2,.82),
           (-718.2,.17),(-718.2,.14)]
if finish:
    # The same folded sheet runs over the head. Keep the sign pocket and the
    # pressed returns separate in depth, without separate corner brackets.
    if finish == 'A':
        front = [(-718.15,0),(-716.7,0),(-715.65,.075),(-716.7,.115),
                 (-716.8,.17),(-716.8,.77),(-716.75,.82),(-716.30,.86),
                 (-716.30,.90),(-717.25,.95),(-717.36,1)]
    else:
        front = [(-718.15,0),(-714.2,0),(-712.85,.060),(-712.85,.090),
                 (-716.7,.115),(-716.8,.17),(-716.8,.73),(-715.9,.79),
                 (-715.0,.82),(-716.55,.9),(-717.35,1)]
    section = front + [(-719.2,1),(-719.2,.85),(-719.2,.82),(-719.2,.17),(-719.2,.14)]
rings = [contour(*row) for row in section]
n = len(rings[0])
points = [p for ring in rings for p in ring]
faces = []
for j in range(len(rings)):
    a,b = j*n,((j+1)%len(rings))*n
    faces.extend((a+i,a+i+1,b+i+1,b+i) for i in range(n-1))
for i in (0,n-1):
    faces.append(tuple(i+j*n for j in range(len(rings))))
mesh = bpy.data.meshes.new('Continuous folded door surround')
mesh.from_pydata([((x-ox)/100,(oy-y)/100,(z-oz)/100) for x,y,z in points],[],faces)
mesh.update()
bm=bmesh.new()
bm.from_mesh(mesh)
assert all(edge.is_manifold for edge in bm.edges)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
bm.to_mesh(mesh)
bm.free()
mesh.materials.append(bpy.data.materials['mat_0080'])
if finish:
    mesh.materials.append(bpy.data.materials['mat_0032'])
    mesh.materials.append(bpy.data.materials['mat_0034'])
    for poly in mesh.polygons:
        rows = sorted({i//n for i in poly.vertices})
        if len(rows)!=2:
            continue
        if finish=='A' and rows in ([7,8],[8,9]):
            poly.material_index=1
        if finish=='B' and rows in ([1,2],[2,3],[8,9]):
            poly.material_index=1
        if finish=='B' and rows==[3,4]:
            poly.material_index=2
uv = mesh.uv_layers.new(name='UVMap')
for loop in mesh.loops:
    v = mesh.vertices[loop.vertex_index].co
    uv.data[loop.index].uv=(v.y+v.x,v.z)
mesh.calc_loop_triangles()
for tri in mesh.loop_triangles:
    pts=[points[i] for i in tri.vertices]
    outside_jamb = min(y for x,y,z in pts)>=89 or max(y for x,y,z in pts)<=-89
    assert outside_jamb or min(z for x,y,z in pts)>=250
    if not outside_jamb and max(z for x,y,z in pts)>=254.57 and min(z for x,y,z in pts)<=275.43:
        # The stationary 04 placard occupies the central band at x=-716 cm.
        if min(y for x,y,z in pts)<=34 and max(y for x,y,z in pts)>=-34:
            assert max(x for x,y,z in pts)<-716
obj=bpy.data.objects.new(mesh.name,mesh)
bpy.context.collection.objects.link(obj)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01_ServiceEntryContinuous.blend'))
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=jamb
bpy.ops.object.join()
jamb.name='batch_005_part_01067'
jamb.data.calc_loop_triangles()
total=len(jamb.data.loop_triangles)
design.update(triangles=total,frameTriangles=total-design['triangles'],apertureWidthCm=178,
              cornerInspectPoints=[rings[4][i] for i in (4,8,-5,-9)])
bpy.ops.export_scene.fbx(filepath=str(out/(jamb.name+'.fbx')),use_selection=True,object_types={'MESH'},
    axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='OFF',bake_anim=False)
(out/'design.json').write_text(json.dumps(design,indent=2))
