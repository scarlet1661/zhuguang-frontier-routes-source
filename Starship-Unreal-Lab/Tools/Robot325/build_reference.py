"""Build a linkable, centimetre-scale bench reference without opening the author's robot file."""
from pathlib import Path
import gzip
import json
import math

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
out = root/'Automation/Evidence/RobotBench325'
fit = json.loads((out/'station-fit.json').read_text('utf8'))
assert fit['closestDistanceCm'] < .5 and not any(fit['overlapsByLod'])
origin = Vector(fit['benchRoot'])
angle = math.radians(fit['yaw'])
fwd = Vector((math.cos(angle),math.sin(angle),0))
left = Vector((math.sin(angle),-math.cos(angle),0))
with gzip.open(out/'station-triangles.json.gz','rt') as src:
    parts = json.load(src)


def local(point):
    offset = Vector(point)-origin
    return (offset.dot(fwd),offset.dot(left),offset.z)


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = .01
sc['space'] = 'Robot_P1_source.blend; cm; +X forward +Y port +Z up; origin at proposed wheel support'
sc['status'] = 'Static authoring reference. No game assets, gameplay or animation installed.'
sc['robotSourceSHA'] = fit['sourceSHA']
cabin = bpy.data.collections.new('01 K01 native reference')
sc.collection.children.link(cabin)
for p in parts:
    verts,ids,polys = [],{},[]
    for tri in p['triangles']:
        poly = []
        for vertex in tri:
            key = tuple(vertex)
            if key not in ids:
                ids[key] = len(verts)
                verts.append(local(key))
            poly.append(ids[key])
        polys.append(poly)
    mesh = bpy.data.meshes.new(p['label'])
    mesh.from_pydata(verts,[],polys)
    mesh.update()
    ob = bpy.data.objects.new(p['label'],mesh)
    ob['asset'] = p['asset']
    cabin.objects.link(ob)
for name,coords in [('RobotRoot_work',(0,0,0)),('Contact_control_module',local(fit['surfacePoint'])),
                    ('MAIN324_wait_xy',local([*fit['stage324StopsXY'][0],origin.z]))]:
    obj = bpy.data.objects.new(name,None)
    sc.collection.objects.link(obj)
    obj.location = coords
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = 5
target = sc.objects['Contact_control_module']
target['toolDirection'] = '+X into surface'
target['surfaceNormal'] = '-X towards robot'
target['role'] = 'Proposed probe contact on housing; no physical bypass switch at this point'
# Make the reference open framed on the work area even when shell/floor triangles are much larger.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active.region_3d
            view.view_location = (35,-12,111)
            view.view_distance = 265
            view.view_rotation = Vector((1,.45,-.2)).to_track_quat('-Z','Y')
dest = out/'K01-maintenance-bench.blend'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest))
contact = bpy.data.objects['Contact_control_module'].location
assert (contact-Vector((50.2,-21.2,124))).length<.002
assert len(bpy.data.collections['01 K01 native reference'].objects)==fit['mapComponents']
assert bpy.data.objects[fit['part']].type=='MESH'
print('MAIN325 reopened workbench at',list(contact),dest)
