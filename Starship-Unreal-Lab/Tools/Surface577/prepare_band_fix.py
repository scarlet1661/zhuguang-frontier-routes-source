"""Prepare a private BC/roughness correction; reuse already verified geometry/N."""
import ast, copy, hashlib, json
from pathlib import Path

L = Path(__file__).resolve().parents[2]
T = Path(__file__).parent
E = L / 'Automation/Evidence/Surface577'
O = E / 'rock-band-fix'
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, value):
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())

source = read(O / 'source-review.json')
assert source['passed'] and not (O / 'main-review.json').exists()
review = copy.deepcopy(read(E / 'revision/main-review.json'))
old, new = '/Game/World428/Surface577R1', '/Game/World428/Surface577BandFix'
review['snapshotSources'] = list(source['textures'].values())
review['snapshotSources'].append(source['editedSource'])
review['textures'] = [t for t in review['textures'] if t['param'] != 'Normal']
for t in review['textures']:
    t.update(source['textures'][t['name'] + '.png'])
mi = review['materialInstances']['MI_W14_RockFace']
mi['path'] = mi['path'].replace(old, new)
for k in ('BaseColor', 'ORM'):
    mi['textures'][k] = mi['textures'][k].replace(old, new)
for part in review['parts']:
    part['duplicateFrom'] = part['candidate']
    part['candidate'] = part['candidate'].replace(old, new)
    part['materials'][0] = mi['path']
review['boundary'] = 'One engineering removal of the diagnosed global sine bands in BC/roughness. Frozen source unchanged. Reuse native P2 geometry and N; no new attempt on author geometry.'
write(O / 'main-review.json', review)
for dest, src in [('native_band_fix.py', 'native_revision.py'), ('import_band_fix.py', 'import_revision.py')]:
    data = (T / src).read_text('utf8').replace('Surface577/revision', 'Surface577/rock-band-fix').replace(old, new).replace('Content/World428/Surface577R1', 'Content/World428/Surface577BandFix')
    data = data.replace("with_name('native_revision.py')", "with_name('native_band_fix.py')")
    ast.parse(data)
    p = T / dest
    assert not p.exists()
    p.write_bytes(data.encode())
print('Prepared two textures, one private MI and one duplicated native mesh; old N referenced.')
