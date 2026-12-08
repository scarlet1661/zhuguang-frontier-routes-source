"""Compose native cargo binding from immutable source snapshots; no map changes."""
import hashlib
import json
from pathlib import Path
lab = Path(__file__).resolve().parents[1]
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
source = lab/'Intermediate/UnityReadOnlyExport/Assets/Wayfarer/World/world-presentation.json'
original = lab.parent/'Starship-Unity-Lab/Assets/Wayfarer/World/world-presentation.json'
binding = read(lab/'SourceData/runtime-bindings.json')
assert hashlib.sha256(source.read_bytes()).hexdigest() == binding['motionHash'] == hashlib.sha256(original.read_bytes()).hexdigest()
motion = read(source)
catalog = read(lab/'SourceData/RuntimeCargo/installed-models.json')
catalog['motion'] = {k: motion[k] for k in ['cargoSlots', 'rover']}
catalog['motionHash'] = binding['motionHash']
out = lab/'SourceData/runtime-cargo-bindings.json'
text = json.dumps(catalog,ensure_ascii=False,separators=(',',':'))
if out.exists():
    assert read(out) == catalog, 'Existing cargo binding differs; review changes before replacing'
else:
    out.write_text(text,encoding='utf-8')
print(json.dumps({'models':len(catalog['models']),'nodes':len(catalog['nodes']),'slots':len(motion['cargoSlots'])}))
