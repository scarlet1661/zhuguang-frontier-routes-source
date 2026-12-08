"""Build the editable gray study and render the recorded cameras in background Blender."""
import json
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

work = Path(sys.argv[sys.argv.index('--')+1]).resolve()
spec = json.loads((work/'blockout.json').read_bytes())
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
clay = bpy.data.materials.new('Neutral clay')
clay.diffuse_color = (.40,.40,.40,1)
clay.use_nodes = True
clay.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = clay.diffuse_color
clay.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = .86


def obj(name,vertices,faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(vertices)*[1,-1,1]).tolist(),[],faces)
    me.materials.append(clay)
    ob = bpy.data.objects.new(name,me)
    s.collection.objects.link(ob)
    return ob


actors = {}
site_file = Path(spec['siteFile']) if 'siteFile' in spec else work/'site.npz'
with np.load(site_file) as site:
    for name in site:
        source = spec.get('meshOverrides',{}).get(name)
        triangles = np.load(source) if source else site[name]
        v,idx = np.unique(triangles.reshape(-1,3),axis=0,return_inverse=True)
        actors[name] = obj(name,v,idx.reshape(-1,3)[:,::-1].tolist())
added = obj('North wall - quarry to mouth',spec['vertices'],spec['faces'])
bm = bmesh.new()
bm.from_mesh(added.data)
assert all(e.is_manifold for e in bm.edges)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
volume = bm.calc_volume(signed=True)
assert volume>0
bm.to_mesh(added.data)
bm.free()


def tree(ob):
    return BVHTree.FromPolygons([v.co for v in ob.data.vertices],[list(f.vertices) for f in ob.data.polygons])


sample = tree(added)
adjacent=[set(p.vertices) for p in added.data.polygons]
crossings=[(a,b) for a,b in sample.overlap(sample) if a<b and adjacent[a].isdisjoint(adjacent[b])]
assert not crossings, ('self intersection',crossings[:8])
trees = {k:tree(o) for k,o in actors.items()}
contacts = {k:len(sample.overlap(t)) for k,t in trees.items()}
hardware = ['000','001','002','003','008','009','010','011','012','berth']+[k for k in actors if k.startswith('reuse') or k.startswith('pad577/')]
assert not any(contacts[k] for k in hardware), {k:contacts[k] for k in hardware if contacts[k]}
assert contacts['foundation574/rock00'] and contacts['004'], 'A physical bond to both ends is required'
assert min(y for x,y,z in spec['vertices'])>60

s.render.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.samples = 6
s.cycles.use_denoising = True
s.cycles.seed = 13
s.cycles.max_bounces = 3
s.render.threads_mode = 'FIXED'
s.render.threads = 4
s.render.resolution_x,s.render.resolution_y = 1280,720
s.render.resolution_percentage = 100
s.render.image_settings.file_format = 'PNG'
s.world = bpy.data.worlds.new('Clay studio')
s.world.use_nodes = True
wn = s.world.node_tree
background = wn.nodes.get('Background')
background.inputs['Color'].default_value = (.32,.32,.32,1)
camera_sky = wn.nodes.new('ShaderNodeBackground')
camera_sky.inputs['Color'].default_value = (.015,.015,.015,1)
mix = wn.nodes.new('ShaderNodeMixShader')
wn.links.new(wn.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],mix.inputs[0])
wn.links.new(background.outputs[0],mix.inputs[1])
wn.links.new(camera_sky.outputs[0],mix.inputs[2])
wn.links.new(mix.outputs[0],wn.nodes.get('World Output').inputs['Surface'])
light = bpy.data.lights.new('Raking light','SUN')
light.energy = 3.0
light.angle = .15
sun = bpy.data.objects.new('Raking light',light)
s.collection.objects.link(sun)
sun.rotation_euler = Vector((-.80,-.34,-.48)).to_track_quat('-Z','Y').to_euler()
cam_objs = {}
for name,c in spec['cameras'].items():
    camera = bpy.data.cameras.new(name)
    camera.sensor_fit = 'HORIZONTAL'
    camera.lens = 18/np.tan(np.deg2rad(c['fov']/2))
    camera.clip_end = 20000
    ob = bpy.data.objects.new(name,camera)
    s.collection.objects.link(ob)
    f,right,up = np.array(c['basis'])*[1,-1,1]
    ob.matrix_world = Matrix(np.array([right,up,-f]).T.tolist()).to_4x4()
    ob.location = np.array(c['eye'])*[1,-1,1]
    cam_objs[name] = ob
s.camera = cam_objs['approach-far']
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.clip_end=20000
bpy.context.view_layer.objects.active = added
added.select_set(True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(work/'MineMouth.blend'),compress=True)
lines = ['# Geometry study. Station-local UE axis directions, metres.']
lines.extend('v %.5f %.5f %.5f'%(v.co.x,-v.co.y,v.co.z) for v in added.data.vertices)
# Export outward in the delivered coordinate system, reversing the reflection.
added.data.calc_loop_triangles()
lines.extend('f %d %d %d'%tuple(i+1 for i in reversed(t.vertices)) for t in added.data.loop_triangles)
(work/'NorthMouth.obj').write_text('\n'.join(lines)+'\n','ascii')
report = dict(volumeM3=volume,triangles=len(added.data.loop_triangles),triangleContactPairs=contacts,
    geometryOnly=True,installed=False,gpuVerified=False,unrealVerified=False)
(work/'geometry.json').write_text(json.dumps(report,indent=2),'utf8')
for view,camera in cam_objs.items():
    if 'renderViews' in spec and view not in spec['renderViews']:
        continue
    s.camera = camera
    for variant in spec.get('renderVariants', ('after','before')):
        added.hide_render = variant=='before'
        s.render.filepath = str(work/f'{view}-{variant}.png')
        bpy.ops.render.render(write_still=True)
