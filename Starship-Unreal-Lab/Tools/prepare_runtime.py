"""Build runtime bindings from the existing read-only import, never reimport art."""
import hashlib
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
UNITY = LAB.parent / 'Starship-Unity-Lab'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def ids(value):
    if isinstance(value, str) and value.startswith('n') and value[1:].isdigit():
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from ids(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            if key != 'colliders':
                yield from ids(item)

def main():
    source = read(LAB / 'SourceData/ship.json')
    imported = read(LAB / 'SourceData/import-manifest.json')
    motion_path = UNITY / 'Assets/Wayfarer/World/world-presentation.json'
    motion = read(motion_path)
    prefab = UNITY / 'Assets/Wayfarer/Generated/Kestrel.prefab'
    if source['sourcePrefabHash'] != sha(prefab):
        raise RuntimeError('Unity prefab changed since snapshot: review delta before binding')
    parts = {p['id']: p for p in source['parts']}
    named = {p['sourceId']: p for p in parts.values() if p['sourceId']}
    assert len(named) == sum(bool(p['sourceId']) for p in parts.values())
    drivers = set(ids(motion['boarding'])) | set(ids(motion['freight'])) | set(ids(motion['doors']))
    drivers |= {f'n{i:05}' for i in [2137,2148,2159,2170,2135,2136,2146,2147,2157,2158,2168,2169]}
    # Parent/pivot nodes only: leaf art already contains its original scale/shear.
    # Attaching at these drivers preserves those baked shapes during animation.
    needed = set()
    for sid in drivers:
        if sid not in named:
            raise RuntimeError('Missing moving pivot: ' + sid)
        p = named[sid]
        while p:
            needed.add(p['id'])
            p = parts.get(p['parent'])
    layers = {p['id']: p['layer'] for p in motion['collisionLayers']}
    collision_nodes = {p['id']: p['node'] for p in source['colliders']}
    mechanism_bodies = set(motion['boarding']['colliders'] + motion['freight']['colliders'])
    bindings = []
    for r in imported['parts'] + imported['labels'] + imported['colliders']:
        node_id = collision_nodes[r['id']] if r['kind'] == 'collision' else r['id'].removeprefix('text_')
        p = parts[node_id]
        mechanism = False
        attach = None
        while p:
            mechanism |= p['sourceId'] in mechanism_bodies
            if attach is None and p['id'] in needed:
                attach = p['id']
            p = parts.get(p['parent'])
        bindings.append(dict(actor=r['id'],node=attach or '',kind=r['kind'],mechanism=mechanism,
                             collisionEnabled=r['kind']=='collision' and not r.get('trigger',False),
                             blocksPawn=r['kind']=='collision' and not r.get('trigger',False) and layers.get(parts[node_id]['sourceId'],1)!=16))
    # Light orientation is already authored in the comparison map. Keep-world attachment.
    for light in source['lights']:
        p=parts[light['id']]
        while p and p['id'] not in needed:
            p=parts.get(p['parent'])
        bindings.append(dict(actor='light_'+light['id'],node=p['id'] if p else '',kind='light',mechanism=False,blocksPawn=False))
    out=dict(schema=1,sourcePrefabHash=source['sourcePrefabHash'],motionHash=sha(motion_path),
             coordinateSpace='Unity metres -> Unreal centimetres (z,x,y)',
             nodes=[dict(id=p['id'],source=p['sourceId'],parent=p['parent'],world=p['matrix']) for p in parts.values() if p['id'] in needed],
             actors=bindings,motion={k:motion[k] for k in ['boarding','freight','doors']})
    dest=LAB/'SourceData/runtime-bindings.json'
    dest.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    report=dict(task='MAIN-131',phase='P1',nodes=len(needed),drivers=len(drivers),actors=len(bindings),
                colliders=sum(b['kind']=='collision' for b in bindings),ignoredDecorativeContacts=sum(b['kind']=='collision' and not b['blocksPawn'] for b in bindings),
                bindingHash=sha(dest),sourcePrefabHash=source['sourcePrefabHash'],motionHash=sha(motion_path),
                runtimeCompiled=False,physicsVerified=False,saveFilesAccessed=False)
    (LAB/'Automation/Evidence/runtime-source-contract.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))

if __name__=='__main__':
    main()
