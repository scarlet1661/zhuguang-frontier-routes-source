import bpy
for name in ("R26 | seat cushion piped front welt", "Upholstery | waterfall seat and formed thigh rolls"):
    o = bpy.data.objects[name]
    print(name, [l.name for l in o.data.uv_layers], len(o.data.vertices), len(o.data.polygons))
