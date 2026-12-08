"""Photograph the inset A assembly in Blender with its actual counter, sink and cabinet sides."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
sys.path.insert(0,str(LAB/'Tools'))
from GalleyCounterDoors.inset_a import MODEL, OUT, LEAVES

sys.path.insert(0,str(LAB/'Tools/GalleySinkA'))
from stock_cut import source_surface


def attach_context():
    tap=LAB/'Automation/Evidence/K01GalleySinkStudy/fixed-a/fit-r2/K01-Galley-Fixed-Tap-A.blend'
    taps=['part_00162','part_01331','part_01332','part_01333']
    with bpy.data.libraries.load(str(tap),link=False) as (src,dst):
        dst.objects=[name for name in taps if name not in bpy.context.scene.objects]
    for obj in dst.objects:
        bpy.context.collection.objects.link(obj)
    rows={r['id']:r for r in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']}
    for key in ('part_00163','part_00165','part_00166'):
        if key in bpy.context.scene.objects: continue
        row=rows[key]
        tri,normals,_=source_surface(LAB,row)
        coords,indices=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
        data=bpy.data.meshes.new(key)
        data.from_pydata(coords.tolist(),[],indices.reshape(-1,3).tolist())
        data.update()
        for poly in data.polygons: poly.use_smooth=True
        data.normals_split_custom_set(normals.reshape(-1,3).tolist())
        stock=row['slots'][0]
        data.materials.append(bpy.data.materials.get(stock) or bpy.data.materials.new(stock))
        bpy.context.collection.objects.link(bpy.data.objects.new(key,data))


def vec(ship):
    return Vector((ship[0],-ship[1],ship[2]))


def aim(obj,target):
    obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler()


def clay(*, model=MODEL, output=OUT, views=('front','grazing','reverse')):
    bpy.ops.wm.open_mainfile(filepath=str(model))
    scene=bpy.context.scene
    grey=bpy.data.materials.new('Neutral clay review')
    grey.use_nodes=True
    shader=grey.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(.28,.28,.28,1)
    shader.inputs['Metallic'].default_value=.23
    shader.inputs['Roughness'].default_value=.41
    bpy.data.objects['Right fill'].data.energy*=.45
    bpy.context.view_layer.material_override=grey
    scene.render.resolution_x=600;scene.render.resolution_y=405;scene.cycles.samples=16
    folder=output/'clay';folder.mkdir(exist_ok=True)
    front_names={'part_00162','part_00168','part_00169','part_00170','part_00171',
                 'part_01334','part_01335','part_01418','part_01419','part_01420','part_01421'}
    door_back={LEAVES[0][0],'part_01421'}
    for name,target,delta,width,which in (
        ('front',(-65,-199,55),(0,230,8),164,front_names),
        ('grazing',(0,-201,60),(115,68,14),62,front_names),
        ('reverse',(-133.,-200.,74.),(32,-80,18),16,door_back)):
        if name not in views:
            continue
        centre=vec(target);cam=scene.camera;cam.location=centre+vec(delta)
        aim(cam,centre);cam.data.ortho_scale=width
        for obj in scene.objects:
            if obj.type=='MESH':obj.hide_render=obj.name not in which
        for light,offset in zip(('Raking softbox','Right fill'),((-85,105,85),(80,90,45))):
            ob=bpy.data.objects[light]
            dx,dy,dz=offset
            ob.location=centre+vec((dx,dy if delta[1]>0 else -dy,dz));aim(ob,centre)
        scene.render.filepath=str(folder/(name+'.png'))
        bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(MODEL))
    attach_context()
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=32
    scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED';scene.render.threads=6
    scene.render.resolution_x=1320;scene.render.resolution_y=840;scene.render.resolution_percentage=100
    scene.view_settings.view_transform='AgX'
    scene.world=bpy.data.worlds.new('Cabinet review soft grey')
    scene.world.use_nodes=True
    world=scene.world.node_tree.nodes.get('Background')
    world.inputs['Color'].default_value=(.18,.19,.20,1)
    world.inputs['Strength'].default_value=.6
    # Studio approximations of the existing material roles, shared by every view.
    finishes={'mat_0001':((.47,.49,.45),.30,.30),'mat_0000':((.058,.076,.077),.38,.37),
              'mat_0002':((.27,.31,.30),.57,.32),'mat_0020':((.51,.54,.50),.82,.30),
              'mat_0018':((.030,.035,.035),.12,.52),'mat_0233':((.088,.103,.102),.43,.39)}
    for mat in bpy.data.materials:
        mat.use_nodes=True
        shader=mat.node_tree.nodes.get('Principled BSDF')
        if not shader:continue
        rgb,metal,rough=finishes.get(mat.name.split('.')[0],((.23,.25,.24),.35,.37))
        shader.inputs['Base Color'].default_value=(*rgb,1)
        shader.inputs['Metallic'].default_value=metal
        shader.inputs['Roughness'].default_value=rough
    camera=bpy.data.objects.new('Cabinet review camera',bpy.data.cameras.new('Studio lens'))
    scene.collection.objects.link(camera);scene.camera=camera
    camera.data.clip_end=1600
    focus=vec((-64,-195,65))
    for name,offset,power,w,h in [('Raking softbox',(-125,92,100),390000,75,103),
                                  ('Top bounce',(55,8,175),350000,96,80),
                                  ('Right fill',(125,130,45),165000,82,110)]:
        data=bpy.data.lights.new(name,'AREA');data.shape='RECTANGLE'
        data.energy=power;data.size=w;data.size_y=h
        obj=bpy.data.objects.new(name,data);scene.collection.objects.link(obj)
        obj.location=focus+vec(offset);aim(obj,focus)
    def frame(centre,delta,width,visible=None):
        for obj in scene.objects:
            if obj.type=='MESH': obj.hide_render=visible is not None and obj.name not in visible
        target=vec(centre);camera.location=target+vec(delta);aim(camera,target)
        camera.data.type='ORTHO';camera.data.ortho_scale=width
    def shot(file,centre,delta,width,visible=None):
        frame(centre,delta,width,visible)
        scene.render.filepath=str(OUT/(file+'.png'))
        bpy.ops.render.render(write_still=True)
    front=((-64,-198,60),(4,235,22),177)
    shot('closed-front',*front)
    shot('closed-oblique',(-59,-199,62),(115,165,48),172)
    shot('jamb-detail',(4,-200,72),(100,95,21),53)
    # Turn a small inspection light into the cabinet. The third view is from the back.
    target=(-133.,-200.,74.)
    lamp=bpy.data.lights.new('Inside inspection lamp','AREA')
    lamp.energy=34000;lamp.shape='DISK';lamp.size=35
    mount=bpy.data.objects.new('Inside inspection lamp',lamp)
    scene.collection.objects.link(mount);mount.location=vec((-112.,-245.,105.));aim(mount,vec(target))
    shot('hinge-reverse',target,(32,-80,18),16,
         visible={LEAVES[0][0],'part_01421'})
    bpy.data.objects.remove(mount,do_unlink=True)
    frame(*front)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.region_3d.view_perspective='CAMERA'
                space.camera=camera
                space.shading.color_type='MATERIAL'
    scene.render.filepath=str(OUT/'closed-front.png')
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(MODEL),compress=True)
    print('INSET A four views saved',OUT,flush=True)


if __name__=='__main__':
    if '--clay' in sys.argv:
        clay()
    else:
        main()
