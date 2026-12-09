import bpy
o = bpy.data.objects["R26 | seat cushion piped front welt"]
graph = bpy.context.evaluated_depsgraph_get()
ev = o.evaluated_get(graph)
me = ev.to_mesh()
print("evaluated layers", [l.name for l in me.uv_layers])
print("raw", [l.name for l in o.data.uv_layers], "active", o.data.uv_layers.active)
ev.to_mesh_clear()
