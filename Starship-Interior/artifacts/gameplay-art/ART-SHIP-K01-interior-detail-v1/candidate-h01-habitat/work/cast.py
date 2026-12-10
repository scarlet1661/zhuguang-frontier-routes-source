import bpy, sys
from mathutils import Vector
scene = bpy.context.scene; graph = bpy.context.evaluated_depsgraph_get()
def cast(eye, aim, n=6):
    o = Vector((eye[0], -eye[1], eye[2])); d = (Vector((aim[0], -aim[1], aim[2])) - o).normalized(); out = []
    for _ in range(n):
        hit, p, nrm, idx, obj, _ = scene.ray_cast(graph, o, d, distance=2000)
        if not hit: break
        out.append("%s @ship(%.1f,%.1f,%.1f) %s" % (obj.name, p.x, -p.y, p.z, [m.name for m in obj.data.materials]))
        o = p + d * 0.05
    return out
for label, eye, aim in (("aft centre", (540, 0, 165), (0, 0, 135)), ("aft left", (540, 0, 165), (0, 60, 135)), ("aft right-centre", (540, 0, 165), (0, -40, 135)),
                        ("door centre", (80, -30, 165), (40, 300, 130)), ("door left leaf", (80, -30, 165), (-10, 300, 130)), ("door right leaf", (80, -30, 165), (-60, 300, 130)),
                        ("up", (250, 0, 150), (250, 0, 400)), ("down", (250, 0, 150), (250, 0, -100)), ("down side", (250, 150, 150), (250, 150, -100))):
    print("CAST", label)
    for line in cast(eye, aim): print("   ", line)