"""Record the editable cockpit scene's visible source objects and native bounds."""
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

def inventory():
    rows = []
    for obj in bpy.context.scene.objects:
        if obj.type not in {'MESH', 'CURVE', 'FONT', 'SURFACE'}:
            continue
        corners = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
        screen = ('LCD on recessed bonded layer' in obj.name or 'recessed active matrix' in obj.name)
        uv_corners = []
        if screen and obj.type == 'MESH' and obj.data.uv_layers.active:
            mesh = obj.data
            uv = mesh.uv_layers.active.data
            for i, loop in enumerate(mesh.loops):
                v = obj.matrix_world @ mesh.vertices[loop.vertex_index].co
                uv_corners.append({'uv': list(uv[i].uv), 'native': list(v)})
        rows.append({'name': obj.name, 'visible': not obj.hide_render, 'camera': obj.visible_camera,
                     'stock':str(obj.get('source_part','')), 'keys':list(obj.keys()), 'uv_corners':uv_corners,
                     'collection': [c.name for c in obj.users_collection], 'type': obj.type,
                     'bounds': [[round(f(p[i] for p in corners), 2) for i in range(3)] for f in (min, max)],
                     'materials': [s.material.name if s.material else '' for s in obj.material_slots]})
    return rows

if __name__ == '__main__':
    output = Path(sys.argv[-1])
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(inventory(), ensure_ascii=False), encoding='utf8')
