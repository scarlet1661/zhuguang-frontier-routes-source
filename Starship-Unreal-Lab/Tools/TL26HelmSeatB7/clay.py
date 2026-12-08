"""Fully frame the finished B7 seat FBX in a neutral CPU studio from three sides."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
PKG = LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/candidate-b7-helm-seat-shell'
OUT = LAB/'Automation/Evidence/TL26HelmSeatB7/review'
SOURCE = PKG/'fbx/SM_TL26_HelmSeat.fbx'
sys.path.insert(0,str(PKG/'source'))
import k6_fbxio as fbx


def seat():
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert digest=='282fc4f4841f6cb08a113223f6f4b3c96be283350ec001da8d994066a84586f5'
    data = next(node for node in fbx.read(SOURCE)['top'] if node.name=='Objects').one('Geometry')
    vertices=fbx.value(data.one('Vertices').props[0]).reshape(-1,3)*.01
    vertices=vertices-(vertices.min(axis=0)+vertices.max(axis=0))/2
    indices=fbx.value(data.one('PolygonVertexIndex').props[0]).copy()
    ends=np.flatnonzero(indices<0)+1
    indices[indices<0]=-indices[indices<0]-1
    polys=np.split(indices,ends[:-1])
    assert sum(len(p)-2 for p in polys)==1598
    mesh=bpy.data.meshes.new('SM_TL26_HelmSeat')
    mesh.from_pydata(vertices.tolist(),[],[p.tolist() for p in polys])
    mesh.update()
    normal=data.one('LayerElementNormal')
    normals=fbx.value(normal.one('Normals').props[0]).reshape(-1,3)
    corner_normals=normals[fbx.value(normal.one('NormalsIndex').props[0])]
    assert len(corner_normals)==len(mesh.loops)
    for poly in mesh.polygons:
        poly.use_smooth=True
    mesh.normals_split_custom_set(corner_normals.tolist())
    obj=bpy.data.objects.new('B7 final FBX',mesh)
    bpy.context.scene.collection.objects.link(obj)
    m=bpy.data.materials.new('Matte grey')
    m.diffuse_color=(.32,.32,.32,1)
    m.use_nodes=True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=m.diffuse_color
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.52
    mesh.materials.append(m)
    return digest,[Vector(p) for p in vertices]


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    digest,points=seat()
    scene=bpy.context.scene
    for pos,power,size in [((2,-1.5,2.4),180,1.2),((-1.7,-1.7,1.2),115,1.5),((-.5,1.8,1.5),140,1.0)]:
        light=bpy.data.lights.new('Softbox','AREA')
        light.energy,light.size=power,size
        obj=bpy.data.objects.new('Softbox',light)
        scene.collection.objects.link(obj)
        obj.location=pos
        obj.rotation_euler=(-obj.location).to_track_quat('-Z','Y').to_euler()
    scene.world=bpy.data.worlds.new('Studio')
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes['Background']
    bg.inputs[0].default_value,bg.inputs[1].default_value=(.12,.14,.15,1),.6
    cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
    scene.collection.objects.link(cam)
    scene.camera=cam
    cam.data.type='ORTHO'
    scene.render.engine='CYCLES'
    scene.cycles.device,scene.cycles.samples,scene.cycles.use_denoising='CPU',12,True
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=680,760,100
    OUT.mkdir(parents=True,exist_ok=True)
    views={'front':(1.0,-.85,.37),'rear':(-.9,-.76,.22),'side':(-.08,1.3,.10)}
    for name,direction in views.items():
        cam.location=Vector(direction).normalized()*4
        cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
        axes=cam.rotation_euler.to_matrix()
        right,up=axes@Vector((1,0,0)),axes@Vector((0,1,0))
        screen=np.asarray([(p.dot(right),p.dot(up)) for p in points])
        lo,hi=screen.min(axis=0),screen.max(axis=0)
        cx,cy=(lo+hi)/2
        cam.location+=right*cx+up*cy
        cam.data.ortho_scale=1.13*max((hi-lo)[1],(hi-lo)[0]*760/680)
        scene.render.filepath=str(OUT/f'clay-{name}.png')
        bpy.ops.render.render(write_still=True)
    receipt(digest,views)


def receipt(digest,views):
    (OUT/'clay-source.json').write_text(json.dumps(dict(source=str(SOURCE),sha256=digest,triangles=1598,
        kind='CPU studio render of final FBX',images={key:hashlib.sha256((OUT/f'clay-{key}.png').read_bytes()).hexdigest()
        for key in views}),indent=2),encoding='utf-8')


if __name__=='__main__':
    main()
