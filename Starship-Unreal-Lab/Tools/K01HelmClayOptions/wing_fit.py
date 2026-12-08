"""Check the new moving grip against the existing pedestal, then take the service photographs."""
import json
import math
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).parent))
from detail_measure import deck
from detail_pivot import tree

sc=bpy.context.scene
folder=Path(bpy.data.filepath).parent
fixed=[o for o in sc.objects if o.name.startswith(
       ("Reference rack, pedal shaft and side stations","Lever travel | deep slot","Throttle track |"))]
fixed=[(o.name,tree(o)) for o in fixed]
lever=bpy.data.objects["throttle"]
grip=next(o for o in lever.children if o.name.startswith("Throttle | thumb shoulder"))
rest=lever.matrix_world.copy()
contacts=[]
for degrees in range(-12,13):
    lever.matrix_world=rest@Matrix.Rotation(math.radians(degrees),4,"X")
    bpy.context.view_layer.update()
    moving=tree(grip)
    for name,other in fixed:
        if moving.overlap(other):contacts.append((degrees,name))
lever.matrix_world=rest
bpy.context.view_layer.update()

left=deck(-1)
strip=next(o for o in sc.objects if o.name.startswith("Breaker bank |"))
points=(np.array([strip.matrix_world@v.co for v in strip.data.vertices])-left[0])@left[1].T
clear=[round(points[:,1].min()+15,3),round(.45-points[:,1].max(),3)]
guard=bpy.data.objects["Friction adjuster | fixed U-shaped bearing guard"]
friction=next(o for o in sc.objects if o.name.startswith("Friction trim | bushing"))
guard_tree=tree(guard)
friction_tree=tree(friction)
crossings=len(guard_tree.overlap(friction_tree))
clearance=min(target.find_nearest(ob.matrix_world@v.co)[3] for ob,target in
              ((guard,friction_tree),(friction,guard_tree)) for v in ob.data.vertices)
assert not contacts and min(clear)>1,(contacts,clear)
assert crossings==0 and clearance>.12,(crossings,clearance)
(folder/"fit.json").write_text(json.dumps({"gripToPreviousPedestalContacts":contacts,
    "degreesSampled":list(range(-12,13)),"pedestalMeshes":len(fixed),
    "breakerToFrontEdgeAndPowerBayCm":clear,"frictionWheelToGuardIntersections":crossings,
    "frictionWheelToGuardVertexToSurfaceCm":round(clearance,3)},indent=2),encoding="utf-8")

def photo(name,side,eye,target,fov):
    origin,axes=deck(side)
    d=bpy.data.cameras.new(name);d.sensor_fit="HORIZONTAL";d.angle=math.radians(fov);d.clip_end=3000
    ob=bpy.data.objects.new(name,d);sc.collection.objects.link(ob)
    ob.location=origin+np.array(eye)@axes
    look=Vector(origin+np.array(target)@axes)-ob.location
    ob.rotation_euler=look.to_track_quat("-Z","Y").to_euler()
    sc.camera=ob;sc.cycles.samples=42
    sc.render.filepath=str(folder/(name+".png"))
    bpy.ops.render.render(write_still=True)

photo("port-service-detail",-1,(-21,-4.5,139),(7.3,13,122.5),42)
photo("starboard-keyboard-detail",1,(25,-4,136),(5.2,22.4,120.2),39)
