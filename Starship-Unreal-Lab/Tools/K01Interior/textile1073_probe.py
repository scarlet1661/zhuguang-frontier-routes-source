"""Summarise per-face texture scale and physical reach of the cloth using the editable model."""
import bpy,json,statistics,math
from pathlib import Path
p=Path(bpy.data.filepath).parent
for r in json.loads((p/'changes.json').read_bytes())['changes']:
    if not (r['zone'] in ('Rail towel','Sleep curtain') or r['object'].endswith(('waist tab','pillowcase','fitted sheet','seat cushion','nozzle guard','nozzle rose, two halves','drink, half left, with meniscus'))):continue
    o=bpy.data.objects[r['object']]
    m=o.data
    if not m.uv_layers.active:
        print(o.name,'no UV',r['finish'])
        continue
    uv=m.uv_layers.active.data
    print(r['object'],len(m.vertices),r['finish'])
    pts=[o.matrix_world@v.co for v in m.vertices]
    for s in (0,1):
        bounds=[]
        for i in range(2+s):
            a=[f.uv[i] for f in uv] if not s else [p[i] for p in pts]
            bounds.extend([round(min(a),3),round(max(a),3)])
        print(bounds)
    for c in range(3):
        values=sorted((pts[l.vertex_index][c],*uv[j].uv) for j,l in enumerate(m.loops))
        print(' '.join('/'.join(str(round(n,2)) for n in values[int((len(values)-1)*p)]) for p in (0,.2,.5,.8,1))) if 'towel' in o.name or 'waist' in o.name else None
