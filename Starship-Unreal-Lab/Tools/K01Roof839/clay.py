"""Render the cumulative red Kestrel with measured roof changes from two angles."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Shoulder837.clay import face_keys, fbx, geometry, load_overlay, tri_data

OUT = HERE.parents[1]/'Automation/Evidence/K01Roof839/review'


def meshes():
    rows, parts, pivots, _ = geometry()
    antenna = 'part_01908'
    if antenna not in parts:
        parts.update(fbx.batch_models(HERE.parents[1]/'SourceData/FBX'/rows[antenna]['fbx'],{antenna}))
    for source in ('K01Nozzle832','K01Cowl835','K01Service838'):
        load_overlay(parts,pivots,HERE.parent/source/'model')
    old = set(face_keys(parts['part_02484']))
    manifest = load_overlay(parts,pivots,HERE/'model')
    assert list(manifest) == ['part_02484']
    material = bpy.data.materials.new('Satin neutral grey')
    material.use_nodes = True
    bs = material.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (.29,.29,.29,1)
    bs.inputs['Roughness'].default_value = .46
    for name, raw in parts.items():
        pivot = pivots.get(name,rows.get(name,{}).get('origin',[0,0,0]))
        pos = raw['V'] + np.asarray(pivot)*[.01,-.01,.01]
        f, c = tri_data(raw)
        new = np.zeros(len(f),dtype=bool)
        if name in manifest:
            new = np.asarray([key not in old for key in face_keys(raw)])
            assert 0 < new.sum() < len(new)
        for mask, updated in [(~new,False),(new,True)]:
            if not mask.any():
                continue
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(pos.tolist(), [], f[mask].tolist())
            mesh.update()
            mesh.materials.append(material)
            if raw['N'] is not None:
                mesh.polygons.foreach_set('use_smooth',np.ones(mask.sum(),dtype=bool))
                mesh.normals_split_custom_set(raw['N'][c[mask]].reshape(-1,3).tolist())
            obj = bpy.data.objects.new(name,mesh)
            bpy.context.scene.collection.objects.link(obj)
            obj['updated'] = updated
    return {name:data['sha256'] for name,data in manifest.items()}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hashes = meshes()
    scene = bpy.context.scene
    target = Vector((.56,-.12,3.00))
    for p,w,diameter in [((-7,-10,12),4700,5),((11,-3,11),2700,5),((-6,9,10),3100,7)]:
        lamp = bpy.data.lights.new('Softbox','AREA')
        lamp.energy, lamp.size = w,diameter
        ob = bpy.data.objects.new('Softbox',lamp)
        scene.collection.objects.link(ob)
        ob.location = p
        ob.rotation_euler = (target-ob.location).to_track_quat('-Z','Y').to_euler()
    scene.world = bpy.data.worlds.new('Studio')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes['Background']
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.14,.14,.14,1),.55
    camera = bpy.data.objects.new('Roof', bpy.data.cameras.new('Roof'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = 'ORTHO'
    scene.render.engine = 'CYCLES'
    scene.cycles.device,scene.cycles.samples,scene.cycles.use_denoising = 'CPU',8,True
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage = 1120,620,100
    scene.view_settings.exposure = -.65
    OUT.mkdir(exist_ok=True,parents=True)
    for view,direction,width in [('boarding',(.52,-1.60,.90),12.4),('roof',(-.32,-.50,1.85),13.9)]:
        if '--roof-only' in sys.argv and view!='roof':
            continue
        camera.data.ortho_scale = width
        camera.location = target+Vector(direction).normalized()*35
        camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
        if view=='roof':
            right = camera.rotation_euler.to_matrix() @ Vector((1,0,0))
            up = camera.rotation_euler.to_matrix() @ Vector((0,1,0))
            points = [ob.data.vertices[i].co for ob in scene.objects if ob.type=='MESH' and ob['updated']
                      for i in {i for face in ob.data.polygons for i in face.vertices}]
            xy = np.asarray([((p-target).dot(right),(p-target).dot(up)) for p in points])
            lo,hi = xy.min(axis=0),xy.max(axis=0)
            mid = (lo+hi)*.5
            camera.location += right*mid[0]+up*mid[1]
            camera.data.ortho_scale = 1.12*max(hi[0]-lo[0],(hi[1]-lo[1])*1120/620)
        for isolated,state in [(False,'assembly'),(True,'parts')]:
            if isolated and '--assembly-only' in sys.argv:
                continue
            for ob in scene.objects:
                if ob.type=='MESH':
                    ob.hide_render=isolated and not ob['updated']
            scene.render.filepath = str(OUT/f'{view}-{state}.png')
            bpy.ops.render.render(write_still=True)
    (OUT/'clay.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')


if __name__=='__main__':
    main()
