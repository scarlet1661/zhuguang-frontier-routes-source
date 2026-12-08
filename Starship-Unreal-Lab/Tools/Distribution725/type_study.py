"""Render cabinet lettering proposals on the editable cabinet, from the two gameplay eye positions."""
import bpy
from pathlib import Path
from math import radians,sin,cos,pi
from mathutils import Vector
lab=Path(__file__).resolve().parents[2]
out=lab/'Automation/Evidence/Distribution725/type-study'
out.mkdir(exist_ok=True)
engine=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Content/Slate/Fonts')
fonts={
    'A':lab/'Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf',
    'B':engine/'Roboto-BoldCondensed.ttf','C':engine/'DroidSansMono.ttf'}
s=bpy.context.scene
cam=s.camera
s.render.film_transparent=False
s.render.resolution_x,s.render.resolution_y=1280,720
s.render.resolution_percentage=100
s.cycles.samples=6
s.render.threads_mode='FIXED'
s.render.threads=6
branches=[o for o in s.objects if o.name.startswith('Branch number')]
headers=[o for o in s.objects if o.name.startswith('Header designation') or o.name.startswith('Header service legend')]
assert len(branches)==6 and len(headers)==2
original={o.name:(o.location.copy(),o.data.body) for o in branches}
def set_height(text,font,body,h):
    text.data.body=body
    text.data.font=font
    text.data.space_character=1
    text.scale=(1,1,1)
    bpy.context.view_layer.update()
    height=max(v[1] for v in text.bound_box)-min(v[1] for v in text.bound_box)
    k=h/height
    text.scale=(k,k,k)
for code,path in fonts.items():
    font=bpy.data.fonts.load(str(path),check_existing=True)
    extra=[]
    for o in branches:
        pos,body=original[o.name]
        o.location=pos
        number=body.split()[-1]
        if code=='C':
            set_height(o,font,'PWR / '+number,4.0)
        else:
            prefix=o.copy()
            prefix.data=o.data.copy()
            s.collection.objects.link(prefix)
            extra.append(prefix)
            set_height(prefix,font,'PWR /',3.6 if code=='A' else 2.9)
            prefix.data.align_x='LEFT'
            prefix.location=(pos.x-14.2,pos.y,pos.z)
            set_height(o,font,number,5.7 if code=='A' else 7.3)
            o.data.align_x='RIGHT'
            o.location=(pos.x+14.2,pos.y,pos.z+(0 if code=='A' else .9))
        if code=='C':o.data.align_x='CENTER'
    for o in headers:
        set_height(o,font,o.data.body,4.0 if o.name.startswith('Header designation') else 1.8)
    for state in ('service','aisle'):
        eye=Vector((0,-166.56,168)) if state=='service' else Vector((-30,-746.56,166))
        yaw,pitch=map(radians,(-176.099506,-2.726177))
        aim=Vector((0,5.44,140)) if state=='service' else eye+Vector((-cos(pitch)*sin(yaw),-cos(pitch)*cos(yaw),sin(pitch)))
        cam.location=eye
        cam.rotation_euler=(aim-eye).to_track_quat('-Z','Y').to_euler()
        cam.data.angle=radians(76)
        s.render.filepath=str(out/(code+'-'+state+'.png'))
        bpy.ops.render.render(write_still=True)
    for obj in extra:bpy.data.objects.remove(obj,do_unlink=True)
