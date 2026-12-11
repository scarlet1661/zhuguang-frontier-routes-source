"""Mount the three H24 ceiling libraries on the current 68A cabin without executing author code."""
import hashlib
import json
import sys
from pathlib import Path
import bpy

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def read(p):
    return json.loads(p.read_bytes())

source = Path(bpy.data.filepath)
target = Path(sys.argv[-1])
assert target.is_absolute() and target == source.parent.with_name(source.parent.name + '69A')
model = target / 'K01-HAB-alcove69A.blend'
assert not model.exists()
package = Path(__file__).resolve().parents[3] / 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h24-airlock-ceiling-service'
base = read(source.parent / 'changes.json')
assert sha(source) == base['modelSHA256']
previous = source.parent.with_name(source.parent.name.removesuffix('68A'))
previous_meta = previous / 'changes.json'
base_hash = sha(previous_meta)
records = {r['object']: r for r in base['changes']}
manifest = {}
removed = set()
for group in ('detector', 'nozzle', 'closure'):
    path = package / f'changes-h24-alcove-{group}.json'
    manifest[path.name] = sha(path)
    item = read(path)
    library = package / item['library']
    assert item['baseline']['modelSHA256'] == base['previousSHA256']
    assert item['baseline']['changesSHA256'] == base_hash
    assert sha(library) == item['librarySHA256']
    manifest[library.name] = item['librarySHA256']
    for old in item['delete']:
        name = old['object']
        assert name in ('H02 | ceiling | smoke detector airlock alcove',
                        'H02 | ceiling | suppression nozzle airlock alcove')
        assert all(old[k] == records[name][k] for k in ('zone','triangles','finishTriangles'))
        for key in ('boundsMin','boundsMax'):
            # The base manifest rounds centimetres to two decimals; the author reports four.
            assert all(abs(a-b) <= .0051 for a,b in zip(old[key],records[name][key],strict=True))
        removed.add(name)
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
        del records[name]
    rows = {r['object']: r for r in item['changes']}
    assert set(rows) == set(item['append']) and not set(rows).intersection(bpy.data.objects.keys())
    mats = {name: bpy.data.materials[name] for name in item['finishes']}
    with bpy.data.libraries.load(str(library), link=False) as (src, dst):
        assert set(src.objects) == set(rows)
        dst.objects = list(rows)
    for obj in dst.objects:
        r = rows[obj.name]
        bpy.context.scene.collection.objects.link(obj)
        mesh = obj.data
        mesh.calc_loop_triangles()
        assert len(mesh.loop_triangles) == r['triangles'] and len(mesh.vertices) == r['vertices']
        assert mesh.uv_layers.active.name == r['uvLayer']
        assert obj.type == 'MESH' and len(mesh.materials) == 1 and not obj.parent
        imported = mesh.materials[0].name
        finish = r['finish']
        assert imported == finish or imported.startswith(finish + '.')
        mesh.materials[0] = mats[finish]
        records[obj.name] = r
    assert sha(library) == manifest[library.name] and sha(path) == manifest[path.name]
assert len(removed) == 2
target.mkdir(exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(model), compress=True)
base.update(model=model.name, ticket=model.stem, modelSHA256=sha(model), previous=source.name,
            previousSHA256=sha(source), changes=list(records.values()), parts=len(records),
            triangleDelta=sum(r['triangles'] for r in records.values()), alcoveInputs=manifest)
(target/'changes.json').write_text(json.dumps(base, ensure_ascii=False, indent=1), encoding='utf8')
print('Mounted libraries', manifest, 'replaced', sorted(removed), 'parts', base['parts'], 'triangles', base['triangleDelta'])
