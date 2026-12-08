"""Separate native local emitters from the photographic studio for scene-light matching."""
import bpy,json,sys
from mathutils import Vector
from pathlib import Path
lights=[]
for o in bpy.context.scene.objects:
    if o.type!='LIGHT' or o.hide_render:continue
    l=o.data
    receiver=o.light_linking.receiver_collection
    lights.append({'name':o.name,'collection':[c.name for c in o.users_collection],
                   'nativePositionCm':list(o.matrix_world.translation),
                   'nativeDirection':list((o.matrix_world.to_quaternion() @ Vector((0,0,-1))).normalized()),
                   'type':l.type,'rgb':list(l.color),'blenderEnergy':l.energy,
                   'sizeCm':getattr(l,'size',0.),'sizeYCm':getattr(l,'size_y',0.),
                   'receiverCollection':receiver.name if receiver else None})
Path(sys.argv[-1]).write_text(json.dumps(lights,indent=1),encoding='utf8')
