"""Render the four candidate FBX meshes and the stock barrels on their actual roof, at rest."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
BASE = LAB / 'Automation/Evidence'
OUT = BASE / 'K01RoofTurret842/review/clay'
sys.path.insert(0, str(LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0/source'))
import k1_fbx


def read(path):
    return json.loads(path.read_bytes())


def material(name, gray, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bs = mat.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (gray,gray,gray,1.)
    bs.inputs['Roughness'].default_value = roughness
    return mat


def add(name, vertices, tris, mat, normals=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices.tolist(), [], tris.tolist())
    mesh.update()
    mesh.materials.append(mat)
    if normals is not None:
        mesh.polygons.foreach_set('use_smooth', np.ones(len(tris),bool))
        mesh.normals_split_custom_set(normals.reshape(-1,3).tolist())
    ob = bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def add_fbx(name, folder, row, mat):
    path = folder / row['fbx']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256']
    part = k1_fbx.batch_models(path,{name})[name]
    corners = k1_fbx.triangles(part)
    tris = part['corners'][corners]
    assert len(tris) == row['triangles']
    vertices = part['V'] + np.asarray(row['pivot'])*[.01,-.01,.01]
    return add(name,vertices,tris,mat,part['N'][corners])


def camera_frame(cam, objects, direction):
    center = Vector((-3,0,4))
    direction = Vector(direction).normalized()
    cam.rotation_euler = (-direction).to_track_quat('-Z','Y').to_euler()
    right,up = [cam.rotation_euler.to_matrix()@v for v in (Vector((1,0,0)),Vector((0,1,0)))]
    pts = np.array([tuple(v.co-center) for ob in objects for v in ob.data.vertices])
    projected = pts@np.column_stack((right,up))
    lo,hi = projected.min(0),projected.max(0)
    center += right*((hi+lo)[0]/2)+up*((hi+lo)[1]/2)
    cam.location = center + direction*12
    cam.data.ortho_scale = 1.13*max(hi[0]-lo[0],(hi[1]-lo[1])*1.5)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stu = material('Satin grey studio clay',.32,.42)
    roof_mat = material('Assembly context darker grey',.15,.65)
    spec = read(HERE/'model/manifest.json')
    pieces = [add_fbx(name,HERE/'model',row,stu) for name,row in spec['parts'].items()]
    stock = BASE/'Turret250-20261030'
    path = Path(read(stock/'native-run.json')['evidence'])/'reload-SM_K01Def_barrels_LOD0-render.json'
    barrel = read(path)
    v = (np.asarray(barrel['verticesCm'])+[-300,0,473])*[.01,-.01,.01]
    tris = np.asarray(barrel['triangles']).reshape(-1,3)
    normals = np.asarray(barrel['normals'])*[1.,-1.,1.]
    # Native render indices already have clockwise winding in Unreal. After the
    # Y reflection, the stored normals point out of the Blender triangles.
    pieces.append(add('SM_K01Def_barrels',v,tris,stu,normals[tris]))
    roof_folder = HERE.parent/'K01Roof840r1/model'
    roof = add_fbx('part_02484',roof_folder,read(roof_folder/'manifest.json')['parts']['part_02484'],roof_mat)
    scene = bpy.context.scene
    target = Vector((-3,0,4))
    for vector,energy,size in [((-3,-4,6),690,4),((4,2,5),750,4),((-3,3,1.5),300,2)]:
        lamp = bpy.data.lights.new('Studio area', 'AREA')
        lamp.energy,lamp.size = energy,size
        ob = bpy.data.objects.new('Studio area',lamp)
        scene.collection.objects.link(ob)
        ob.location = target + Vector(vector)
        ob.rotation_euler = (target-ob.location).to_track_quat('-Z','Y').to_euler()
    scene.world = bpy.data.worlds.new('Studio grey')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes['Background']
    bg.inputs[0].default_value=(.16,.16,.16,1)
    bg.inputs[1].default_value=.65
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y=960,640
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform='AgX'
    cam = bpy.data.objects.new('Zero-pose reference',bpy.data.cameras.new('Parallel projection'))
    scene.collection.objects.link(cam)
    scene.camera=cam
    cam.data.type='ORTHO'
    OUT.mkdir(parents=True,exist_ok=True)
    for name,direction,full in [('01-broad-arm',(-.47,-1.,.49),True),
                                ('02-reverse-cheek',(.38,1.,.45),True),
                                ('03-arm-alone',(-.47,-1.,.49),False)]:
        shown=pieces if full else [ob for ob in pieces if ob.name=='SM_K01Def_arm']
        for ob in pieces:
            ob.hide_render=ob not in shown
        roof.hide_render=not full
        camera_frame(cam,shown,direction)
        scene.render.filepath=str(OUT/(name+'.png'))
        bpy.ops.render.render(write_still=True)
    (OUT/'sources.json').write_text(json.dumps(dict(
        kind='CPU studio clay; parked pose, exact FBX geometry plus stock 251 barrels matching the 250 native triangles',
        replacement={k:v['sha256'] for k,v in spec['parts'].items()},roof=spec['roofSHA256'],
        tubeRenderBufferSHA256=hashlib.sha256(path.read_bytes()).hexdigest(),
        units='metres in Blender; all component pivots in manufacturer assembly coordinates'),indent=2),encoding='utf8')


if __name__=='__main__':
    main()
