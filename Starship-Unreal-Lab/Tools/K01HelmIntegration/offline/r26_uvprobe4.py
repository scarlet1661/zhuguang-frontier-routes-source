import bpy
o = bpy.data.objects["R26 | seat cushion piped front welt"]
graph = bpy.context.evaluated_depsgraph_get()
ev = o.evaluated_get(graph)
me = ev.to_mesh(preserve_all_data_layers=True, depsgraph=graph)
print("PRESERVE", [l.name for l in me.uv_layers], len(me.polygons))
ev.to_mesh_clear()
plain = ev.to_mesh()
print("PLAIN", [l.name for l in plain.uv_layers])
ev.to_mesh_clear()
