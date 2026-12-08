"""Build and photograph the fixed decorative outlet inside the selected port shoulder."""
from pathlib import Path
from math import sin, cos, pi, radians

import bpy
import bmesh
from mathutils import Matrix, Vector, Quaternion

out = Path(__file__).resolve().parents[2] / 'Automation/Evidence/K01Port18Study/petal-nozzle'
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def metal(name, rgb, metalness, roughness):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*rgb, 1)
    bs.inputs['Metallic'].default_value = metalness
    bs.inputs['Roughness'].default_value = roughness
    return m

petal = metal('Smoked titanium', (.245,.214,.175), .73,.37)
cut = metal('Burnished cut edge', (.40,.355,.274), .71,.33)
lap = metal('Recessed overlap', (.056,.055,.050), .62,.49)
liner = metal('Graphite liner', (.038,.041,.043), .47,.63)
back = metal('Shadow well', (.007,.009,.010), .18,.83)

# The throat follows the shoulder's elongated aperture. Coordinates are local metres.
def xyz(a, r, z):
    return (.098*r*cos(a), .044*r*sin(a), z)

def mesh(name, verts, faces, slots, ids):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    for m in slots:
        data.materials.append(m)
    for p, mat_id in zip(data.polygons, ids):
        p.material_index = mat_id
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(data)
    bm.free()
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return obj

def lathe(name, profile, mats, indices):
    n = 80
    verts = [xyz(2*pi*j/n,r,z) for r,z in profile for j in range(n)]
    faces, ids = [], []
    for i in range(len(profile)):
        for j in range(n):
            k = (i+1) % len(profile)
            h = (j+1) % n
            faces.append((i*n+j,i*n+h,k*n+h,k*n+j))
            ids.append(indices[i])
    return mesh(name, verts, faces, mats, ids)

lathe('01 Recessed seat', [(1.01,-.010),(1.11,-.010),(1.11,.000),(1.085,.003),(.955,.003),(.955,-.008)], [lap,cut], [0,0,1,0,0,0])
lathe('02 Inner sleeve', [(.982,-.006),(.965,.009),(.826,.038),(.775,.038),(.767,.032),(.724,.003),(.60,-.019),(.595,-.030),(.955,-.030)], [liner,lap], [0,0,1,0,0,0,0,0,0])
lathe('03 Recessed rim inside throat', [(.717,-.0005),(.733,.0015),(.737,.003),(.728,.004),(.712,.002)], [liner,lap], [0,0,1,0,0])
# Closed dark back hides the mounting surface; there is visible depth to the throat.
n = 80
mesh('04 Throat back', [xyz(2*pi*j/n,.64,-.027) for j in range(n)], [tuple(range(n))], [back], [0])

count = 10
pitch = 2*pi/count
for i in range(count):
    verts, faces, ids = [], [], []
    steps = [0,.09,.25,.50,.75,.91,1]
    # Wide face and underlapping tongue return inside the lip. Each edge is geometry.
    rings = [(1.017,.0005),(1.027,.005),(.981,.014),(.864,.039),(.847,.0415),(.793,.041),(.787,.039),(.890,.009),(.953,.0005)]
    for ri, (radius,z) in enumerate(rings):
        for u in steps:
            a = (i + (u - .53)*1.035)*pitch + .05
            fall = max(0,(u-.86)/.14)
            d = radius - .047*fall + .018*sin(pi*u)
            end_shape = sin(pi*u) * .0016 if 3 <= ri <= 6 else 0
            verts.append(xyz(a,d,z + end_shape))
    width = len(steps)
    for ri in range(len(rings)):
        nxt = (ri+1) % len(rings)
        for u in range(width-1):
            faces.append((ri*width+u,ri*width+u+1,nxt*width+u+1,nxt*width+u))
            ids.append(2 if u == width-2 else 1 if ri in (3,4) else 3 if ri in (5,6,7) else 0)
    faces.extend([tuple(r*width for r in range(len(rings))),tuple(r*width+width-1 for r in range(len(rings)))])
    ids.extend([2,2])
    mesh('Petal %02d' % (i+1),verts,faces,[petal,cut,lap,liner],ids)

parts = list(scene.objects)
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.export_scene.gltf(filepath=str(out/'SM_K01_PortShortNozzle.glb'),use_selection=True,export_format='GLB')

def light(name,loc,power,size,color):
    d = bpy.data.lights.new(name,'AREA')
    d.energy, d.shape, d.size, d.color = power, 'DISK', size, color
    o = bpy.data.objects.new(name,d)
    scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (-Vector(loc)).to_track_quat('-Z','Y').to_euler()

light('Shoulder bounce',(-.21,.18,.15), 2.7,.24,(1,.91,.81))
light('Hangar strip',(.18,-.14,.16), 2.1,.15,(.86,.92,1))
light('Overhead spill',(-.07,-.22,.21), 2.8,.19,(1,.95,.89))
scene.world=bpy.data.worlds.new('Hangar ambient')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.20,.205,.21,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.28
camera=bpy.data.cameras.new('Port front oblique')
cam=bpy.data.objects.new('Review camera',camera)
scene.collection.objects.link(cam)
scene.camera=cam
camera.type='ORTHO'
camera.ortho_scale=.24
camera.clip_start=.001
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=18
scene.render.threads_mode='FIXED'
scene.render.threads=6
scene.render.resolution_x=scene.render.resolution_y=480
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.image_settings.color_mode='RGBA'
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_depth='8'

def aim(y,z,roll):
    toward=Vector((0,y,z)).normalized()
    right=Vector((1,0,0))
    up=toward.cross(right)
    rot=Matrix((right,up,toward)).transposed().to_quaternion() @ Quaternion((0,0,1),radians(roll))
    cam.location=Vector((0,0,.014))+toward*.8
    cam.rotation_euler=rot.to_euler()

def render(name):
    scene.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)

aim(.80,.60,-40)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01-short-nozzle.blend'))
render('registered')
clay=metal('Clay',(.30,.32,.34),.14,.49)
scene.view_layers[0].material_override=clay
for name, y, z, angle in [('clay-front',.02,1,0),('clay-quarter',.76,.65,0),('clay-side',.985,.17,0)]:
    aim(y,z,angle)
    render(name)
