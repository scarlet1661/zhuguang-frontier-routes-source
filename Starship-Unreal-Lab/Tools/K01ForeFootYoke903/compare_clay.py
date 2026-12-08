"""Render both actual rig files with the very same unoccluded review camera."""
from pathlib import Path
import sys,bpy,math
from mathutils import Vector
HERE=Path(__file__).resolve().parent
evidence=HERE.parents[1]/'Automation/Evidence'
out=evidence/HERE.name/'review'
for case,name in [('K01ForeFootBox902','concept-angle-before'),(HERE.name,'concept-angle')]:
    bpy.ops.wm.open_mainfile(filepath=str(evidence/case/'K01-Forefoot-A.blend'))
    scene=bpy.context.scene;scene.frame_set(81)
    for key in ['Installed shell around well','Section through far half of well']:
        bpy.data.collections[key].hide_render=True
    bpy.data.collections['Hangar floor datum'].hide_render=False
    for key in ('DoorIn','DoorOut'):bpy.data.objects[key].hide_render=True
    aim=Vector([-.11,0,-.08]);cam=scene.camera;cam.location=aim+Vector([-.57,-1,.19]).normalized()*4.5
    cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=3.0
    scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)

