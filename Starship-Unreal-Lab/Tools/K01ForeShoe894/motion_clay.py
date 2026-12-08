"""Companion cutaway of the right fore gear; hidden ship panels are omitted."""
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeShoe893 import check


def main():
    assets, pivots=check.load(HERE)
    out=check.OUT.parent/HERE.name/'motion/clay'
    out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=6
    scene.cycles.use_denoising=True
    scene.render.use_persistent_data=True
    scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=768,432,100
    scene.world=bpy.data.worlds.new('Studio')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.15,.17,1)
    target=Vector((4.92,-1.74,-.99))
    cam=bpy.data.objects.new('gear side',bpy.data.cameras.new('gear side'))
    scene.collection.objects.link(cam)
    cam.location=target+Vector((.31,-1,.18)).normalized()*12
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=3.78
    scene.camera=cam
    for power,size,delta in [(430,4,(1,-4,5)),(340,3,(-3,1,3)),(110,2,(3,1,-1))]:
        light=bpy.data.lights.new('Softbox','AREA')
        light.energy=power
        light.size=size
        lamp=bpy.data.objects.new('Softbox',light)
        scene.collection.objects.link(lamp)
        lamp.location=target+Vector(delta)
        lamp.rotation_euler=(-Vector(delta)).to_track_quat('-Z','Y').to_euler()
    colors={}
    for key,value,metallic in [('sole',.07,.05),('shoe',.42,.32),('ram',.50,.48),('panel',.24,.16)]:
        mat=bpy.data.materials.new(key)
        mat.diffuse_color=(value,value,value,1)
        mat.use_nodes=True
        sh=mat.node_tree.nodes['Principled BSDF']
        sh.inputs['Base Color'].default_value=mat.diffuse_color
        sh.inputs['Metallic'].default_value=metallic
        sh.inputs['Roughness'].default_value=.46
        colors[key]=mat
    objs={}
    legs=['part_%05d'%k for k in range(2214,2220)]
    doors=['part_02205','part_02206','part_02212']
    for key in legs+doors:
        raw=assets[key]
        idx=check.site.fbx.triangles(raw)
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(raw['V'].tolist(),[],raw['corners'][idx].tolist())
        mesh.update()
        ob=bpy.data.objects.new(key,mesh)
        scene.collection.objects.link(ob)
        objs[key]=ob
        role='panel' if key in doors else 'sole' if key.endswith('02219') else 'shoe' if key.endswith('02218') else 'ram'
        mesh.materials.append(colors[role])
        if raw.get('N') is not None:
            mesh.polygons.foreach_set('use_smooth',np.ones(len(idx),dtype=bool))
            mesh.normals_split_custom_set(raw['N'][idx].reshape(-1,3))
    for step in range(31):
        t=1-step/30
        rot,lift,opening=check.params(t)
        for key,ob in objs.items():
            p=np.array(pivots[key])
            if key in doors:
                p=p+check.panel_shift(key,opening)
            else:
                p=check.pose(p,rot,lift)
                ob.rotation_euler.y=np.arctan2(rot[0,2],rot[0,0])
            ob.location=p*[.01,-.01,.01]
        scene.render.filepath=str(out/f'clay-{step:03}.png')
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    main()
