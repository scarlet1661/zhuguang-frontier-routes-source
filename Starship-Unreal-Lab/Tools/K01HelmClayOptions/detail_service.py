"""Frame every visible vertex of the throttle on two independent service views."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from detail_measure import deck

def service_views(out):
    scene=bpy.context.scene
    camera=bpy.data.objects["Service view | transverse axle and cranks"]
    camera.data.type="ORTHO";scene.camera=camera
    vertices=[]
    for obj in scene.objects:
        if obj.type not in ("MESH","FONT","CURVE"):continue
        obj.hide_render=not(obj.parent==bpy.data.objects["throttle"] or obj.name.startswith("Quadrant | common transverse pivot"))
        if not obj.hide_render:
            vertices.extend(tuple(obj.matrix_world@v.co) for v in obj.data.vertices)
    pts=np.array(vertices)
    center=Vector((pts.min(0)+pts.max(0))*.5)
    clay=bpy.data.materials.new("Inspection clay");clay.diffuse_color=(.36,.37,.35,1)
    scene.view_layers[0].material_override=clay
    scene.render.film_transparent=False
    scene.render.resolution_x,scene.render.resolution_y=1440,810
    scene.cycles.samples=24
    axes=deck(-1)[1]
    for name,direction in (("service-cutaway",(.45,-1,.34)),("service-cutaway-opposite",(-.76,-.68,-.13))):
        offset=Vector(np.array(direction)@axes).normalized()*85
        rot=(-offset).to_track_quat("-Z","Y")
        camera.rotation_euler=rot.to_euler()
        local=(pts-np.array(center))@np.array(rot.to_matrix())
        mid=(local.min(0)+local.max(0))*.5;mid[2]=0
        camera.location=center+offset+rot@Vector(mid)
        width,height,_=np.ptp(local,axis=0)
        camera.data.ortho_scale=max(width,height*16/9)*1.17
        bpy.context.view_layer.update()
        scene.render.filepath=str(out/(name+".png"))
        bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    service_views(Path(bpy.data.filepath).parent)
