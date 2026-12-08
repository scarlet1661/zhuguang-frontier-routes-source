"""Move the two existing '16' numerals 2.5 cm toward their original prefix."""
from pathlib import Path
import hashlib
import io
import json
import sys
import bpy

lab = Path(__file__).resolve().parents[2]
base = lab/'Automation/Evidence/CabinetType726'
out = lab/'Automation/Evidence/Circuit16'
out.mkdir(exist_ok=True)
distance_cm = 2.5
assert Path(bpy.data.filepath).resolve() == (base/'K01-Distribution-Barlow-A.blend').resolve()
numerals = [o for o in bpy.context.scene.objects if o.type=='FONT' and o.name.startswith('Circuit number') and o.data.body=='16']
assert len(numerals)==2
for obj in numerals:
    obj.location.x -= distance_cm
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01-Distribution-Barlow-A.blend'))

# Preserve the exact previous triangulation and UVs. Read using Blender's FBX tools.
sys.path.insert(0,str(Path(bpy.utils.resource_path('LOCAL'))/'scripts/addons_core/io_scene_fbx'))
import fbx2json, json2fbx, encode_bin
source = base/'PWR_16.fbx'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='567e1e361c5a9a3e680b4d5b54022e09e3ef0469b21bd8777a2f7f64e81da4d5'
def nodes(path):
    import importlib
    importlib.reload(fbx2json)  # Standalone converter initializes its binary format once per file.
    root, version = fbx2json.parse(str(path),use_namedtuple=True)
    text=io.StringIO()
    for node in root.elems:
        fbx2json.fbx2json_recurse(text.write,node,'',node is root.elems[-1])
    return json.loads('['+text.getvalue()+']')
tree=nodes(source)
def child(items,name):
    found=[n for n in items if n[0]==name]
    assert len(found)==1,name
    return found[0]
geometry=child(child(tree,'Objects')[3],'Geometry')
vertices=child(geometry[3],'Vertices')[1][0]
axes=[sorted(set(vertices[i::3])) for i in range(3)]
axis=max(range(3),key=lambda i: axes[i][-1]-axes[i][0])
xs=axes[axis]
units_per_cm=(xs[-1]-xs[0])/28.4
gap,lo,hi=max((b-a,a,b) for a,b in zip(xs,xs[1:]))
assert abs(gap/units_per_cm-8.38)<0.02
digits_on_right=xs[-1]-hi < lo-xs[0]
delta=(-1 if digits_on_right else 1)*distance_cm*units_per_cm
changed=0
for k in range(axis,len(vertices),3):
    if (vertices[k]>=hi if digits_on_right else vertices[k]<=lo):
        vertices[k]+=delta
        changed+=1
assert 0<changed<len(vertices)//3
with encode_bin.FBXElem.enable_multithreading_cm():
    root,version=json2fbx.parse_json(tree)
dest=out/'PWR_16.fbx'
encode_bin.write(str(dest),root,version)
# The encoder refreshes FBX header timestamps. Re-read the entire geometry subtree.
assert child(child(nodes(dest),'Objects')[3],'Geometry')==geometry
(out/'offset.json').write_text(json.dumps(dict(shiftLeftCm=distance_cm,oldGapCm=8.38,newGapCm=5.88,
    movedNumeralVertices=changed,meshVertices=len(vertices)//3,blenderObjects=[o.name for o in numerals]),indent=2))
