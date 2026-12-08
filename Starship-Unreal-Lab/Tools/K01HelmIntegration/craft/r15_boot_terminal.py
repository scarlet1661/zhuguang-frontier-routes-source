"""Roll the end of the brow expansion boot back onto its two supporting lips."""
import math
import bpy
from r14_brow_fit import top

NAME="R8 | continuous flexible expansion boot beneath instrument brow"
PROFILE=((0,-.10),(0,.05),(.075,.13),(.14,.18),(.21,.15),(.30,.05),(.67,.045),
         (.72,.13),(.80,.19),(.88,.16),(.96,.085),(1,-.03),(1,-.21),(.79,-.17),(.22,-.25),(0,-.19))


def apply():
    ob=bpy.data.objects[NAME]
    mesh=ob.data
    graph=bpy.context.evaluated_depsgraph_get()
    brow=bpy.data.objects["R7 brow | moulded anti-glare sleeve and skived return"].evaluated_get(graph)
    shelf=bpy.data.objects["Instrument joint | removable demist shelf 2"].evaluated_get(graph)
    updated=0
    for j in range(165):
        y=-33.5+110*j/164
        d=min(y+33.5,76.5-y)
        if d>=2.3:continue
        lo,hi=878.,889.
        for _ in range(15):
            mid=(lo+hi)*.5
            if top(brow,mid,y) is None:hi=mid
            else:lo=mid
        # Leave more than four millimetres seated at the brow. Round the more
        # generous shelf land independently. Each last station is still planar.
        rounding=max(0.,1-d/1.65)**2
        front=lo-.60+.13*rounding
        rear=893.8-1.3*(abs((y-20)/59)**2)-.62*rounding
        za,zb=top(brow,front,y),top(shelf,rear,y)
        if za is None or zb is None:raise ValueError(("Missing source lip",j))
        for i,(t,lift) in enumerate(PROFILE):
            x=front+(rear-front)*t
            z=za*(1-t)+zb*t
            # Compress the existing two moulded beads into the terminal lap.
            mesh.vertices[j*16+i].co=(x,y,z+lift*(1-.33*rounding)-.03*rounding)
            updated+=1
    # A triangulated nonplanar cap had thrown a small barb back over the brow.
    # Separate the end-wall normals from the crown, as on the cut face of rubber.
    for face in list(mesh.polygons)[-2:]:
        if len(face.vertices)!=16:raise ValueError("Unexpected rubber end")
        face.use_smooth=False
        for key in face.edge_keys:
            for e in mesh.edges:
                if tuple(sorted(e.vertices))==key:
                    e.use_edge_sharp=True
                    break
    mesh.update()
    for row in (0,164):
        ys=[mesh.vertices[row*16+i].co.y for i in range(16)]
        if max(ys)-min(ys)>.00001:raise ValueError(("Nonplanar terminal",row,ys))
    if updated!=128:raise ValueError(updated)
    return [NAME]

