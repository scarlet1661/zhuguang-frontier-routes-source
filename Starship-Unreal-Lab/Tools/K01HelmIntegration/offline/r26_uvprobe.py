"""Inspect the upholstery tailored UV convention on the accepted cushion."""
import bpy
import numpy as np

o = bpy.data.objects["Upholstery | waterfall seat and formed thigh rolls"]
uv = o.data.uv_layers.get("Tailored cover cm")
print("layers", [l.name for l in o.data.uv_layers])
if uv:
    a = np.array([[d.uv[0], d.uv[1]] for d in uv.data], dtype="f8")
    print("uv min", a.min(0).round(2), "max", a.max(0).round(2), "count", len(a))
    co = np.array([list(v.co) for v in o.data.vertices])
    print("verts", len(co), "bounds", co.min(0).round(1), co.max(0).round(1))
    for i in range(0, len(a), max(1, len(a) // 8)):
        print("  uv", a[i].round(2), "at", co[i].round(1))
