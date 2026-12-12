"""Update the current editable cabin and the matching zone manifest together (Blender, cm)."""
import json, hashlib
from pathlib import Path
import bpy
import bmesh

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def read(path):
    return json.loads(path.read_bytes())

def load():
    src=Path(bpy.data.filepath)
    meta=read(src.parent/'changes.json')
    assert src.name==meta['model'] and sha(src)==meta['modelSHA256']
    return src,meta,{r['object']:r for r in meta['changes']}

def measure(o,r,check=True):
    m=o.data
    m.update()
    m.calc_loop_triangles()
    assert len(m.uv_layers) and not o.modifiers
    mats={}
    for t in m.loop_triangles:
        name=m.materials[t.material_index].name
        mats[name]=mats.get(name,0)+1
    pts=[o.matrix_world@v.co for v in m.vertices]
    ship=[(v.x,-v.y,v.z) for v in pts]
    lo,hi=([round(fn(v[i] for v in ship),5) for i in range(3)] for fn in (min,max))
    b=bmesh.new()
    b.from_mesh(m)
    if check:
        assert all(e.is_manifold for e in b.edges),o.name
        assert min(f.calc_area() for f in b.faces)>1e-10,o.name
        assert b.calc_volume(signed=True)>0,o.name
    r.update(object=o.name,vertices=len(m.vertices),edges=len(m.edges),triangles=len(m.loop_triangles),
             sharpEdges=sum(e.use_edge_sharp for e in m.edges),uvLayer=m.uv_layers.active.name,
             boundsMin=lo,boundsMax=hi,finish=m.materials[0].name,materialSlots=[mat.name for mat in m.materials],
             finishTriangles=mats,volumeCm3=round(b.calc_volume(signed=True),6))
    b.free()

def save(src,meta,rows,dst,model_name):
    assert dst.is_absolute() and dst.parent==src.parent.parent and dst!=src.parent
    dest=dst/model_name
    assert not dest.exists() and not (dst/'changes.json').exists()
    bpy.context.view_layer.update()
    assert set(rows).issubset(bpy.context.scene.objects.keys())
    dst.mkdir(exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    meta.update(model=dest.name,ticket=dest.stem,modelSHA256=sha(dest),previous=src.name,
                previousZone=src.parent.name,previousSHA256=sha(src),changes=list(rows.values()),
                parts=len(rows),triangleDelta=sum(r['triangles'] for r in rows.values()))
    (dst/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
    print(dest.name,meta['parts'],meta['triangleDelta'],meta['modelSHA256'])
