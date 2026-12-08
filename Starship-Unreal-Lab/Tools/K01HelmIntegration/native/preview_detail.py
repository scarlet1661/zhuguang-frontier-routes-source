"""Render untextured R7 assembly checks in Blender Workbench from the native editable source."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector


args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve();out.mkdir(exist_ok=True,parents=True)
requested=set(args[1:])
scene=bpy.context.scene
src=bpy.data.objects
# Solid Workbench renders otherwise clear laminated windshields as opaque plates.
# Leave the black edge seals and the original structural window frame visible.
for obj in scene.objects:
    if obj.name.startswith(('Transparency | front laminated pane','Side transparency | laminate')):
        obj.hide_render=True
sets={}
for group in bpy.data.collections:
    if not group.name.startswith('R7 |'):continue
    for obj in group.objects:
        if obj.hide_render or obj.type!='MESH':continue
        corners=[obj.matrix_world@Vector(p) for p in obj.bound_box]
        y=sum(p.y for p in corners)/8
        if 'seat back' in group.name.lower():
            if 'port ' in obj.name.lower():side='harness'
            elif 'starboard ' in obj.name.lower():continue
            else:side='seatback'
        elif 'wing' in group.name.lower():side='port' if y>0 else 'starboard'
        elif obj.name.startswith('R7 brow'):side='center'
        elif obj.name.startswith('R7 air control'):side='saddle'
        elif obj.name.endswith(' -63'):side='demist'
        else:continue
        if not requested or side in requested:sets.setdefault(side,[]).extend(corners)

scene.render.engine='BLENDER_WORKBENCH'
scene.render.resolution_x=900;scene.render.resolution_y=600;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.film_transparent=False
sh=scene.display.shading
sh.type='SOLID';sh.light='STUDIO';sh.color_type='SINGLE';sh.single_color=(.54,.54,.54)
sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='WORLD';sh.cavity_ridge_factor=1.05;sh.cavity_valley_factor=1.1
sh.show_object_outline=False;sh.show_specular_highlight=True
scene.display.render_aa='16';scene.view_settings.view_transform='Standard'
scene.view_settings.exposure=1.15;scene.view_settings.gamma=1
data=bpy.data.cameras.new('Detail check optics');camera=bpy.data.objects.new('Detail check camera',data)
scene.collection.objects.link(camera);scene.camera=camera
data.type='ORTHO';data.clip_start=.05
views={}
for side,points in sets.items():
    low=Vector(tuple(min(p[i] for p in points) for i in range(3)))
    high=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    target=(low+high)*.5
    toward_center=-1 if target.y>0 else 1
    dirs=[('pilot',(-1,.12*toward_center,.78)),('inboard',(-.48,.60*toward_center,1.05))]
    if side=='demist':dirs=[('pilot',(-1,.04,.26)),('inboard',(-1,.18,.40))]
    if side in ('harness','seatback'):dirs=[('rear',(-1,.04,.08)),('quarter',(-1,.53,.36))]
    for angle,direction in dirs:
        offset=Vector(direction).normalized()
        rotation=(-offset).to_track_quat('-Z','Y')
        # Move just far enough to see the assembled part and its own support.
        # An exterior orthographic camera would see the opaque shell instead.
        depth=max((p-target).dot(offset) for p in points)
        camera.location=target+offset*(depth+12)
        camera.rotation_euler=rotation.to_euler()
        pixels_h=scene.render.resolution_y/scene.render.resolution_x
        right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
        half=max(max(abs((p-target).dot(right)),abs((p-target).dot(up))/pixels_h) for p in points)
        data.ortho_scale=2.45*half
        data.clip_end=depth*2+40
        for state in ('before','after'):
            for group in bpy.data.collections:
                if group.name.startswith('R7 |'):group.hide_render=(state=='before')
            name=f'{side}-{angle}-{state}'
            scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
        views[f'{side}-{angle}']={'targetCm':list(target),'eyeCm':list(camera.location),'widthCm':data.ortho_scale,'source':'Blender Workbench'}
(out/'cameras.json').write_text(json.dumps(views,indent=1),encoding='utf8')
