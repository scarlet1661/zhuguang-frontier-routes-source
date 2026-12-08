"""Bind current station/space snapshot without altering any Unity or ship asset."""
import json,hashlib
from pathlib import Path
LAB=Path(__file__).resolve().parents[1];DATA=LAB/'SourceData/RuntimeWorld'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def main():
    source=read(DATA/'ship.json');manifest=read(DATA/'import-manifest.json')
    motion=read(LAB.parent/'Starship-Unity-Lab/Assets/Wayfarer/World/world-presentation.json')
    parts={p['id']:p for p in source['parts']};named={p['sourceId']:p for p in parts.values() if p['sourceId']}
    layers={r['id']:r['layer'] for r in read(DATA/'layers.json')['rows']}
    needed={p['id'] for p in parts.values() if not p['parent']}
    for h in motion['hangars']:
        for sid in h['leaves']+[h['warehouse'],h['root']]:
            p=named[sid]
            while p:
                needed.add(p['id']);p=parts.get(p['parent'])
    contacts={c['id']:c for c in source['colliders']};actors=[]
    for r in manifest['parts']+manifest['labels']+manifest['colliders']+manifest['lights']:
        light='type' in r
        collision=r['id'] in contacts
        pid=contacts[r['id']]['node'] if collision else r['id'].removeprefix('text_')
        p=parts[pid]
        while p['id'] not in needed:p=parts[p['parent']]
        actors.append(dict(actor=('light_' if light else '')+r['id'],node=p['id'],
            kind='light' if light else r['kind'],blocksPawn=collision and not contacts[r['id']]['trigger'] and layers[pid] not in [8,12],
            blocksCamera=collision and not contacts[r['id']]['trigger'] and layers[pid] in [10,12]))
    result=dict(schema=1,actors=actors,hangars=motion['hangars'],
        nodes=[dict(id=p['id'],source=p['sourceId'],parent=p['parent'],world=p['matrix'],group=p['group']) for p in parts.values() if p['id'] in needed])
    path=DATA/'bindings.json'
    with path.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,separators=(',',':'))
    report=dict(nodes=len(needed),actors=len(actors),collisionActors=sum(a['kind']=='collision' for a in actors),
        blocksPawn=sum(a['blocksPawn'] for a in actors),blocksCamera=sum(a['blocksCamera'] for a in actors),
        bindingHash=hashlib.sha256(path.read_bytes()).hexdigest(),sourceAssets=source['sourceAssets'],savesAccessed=False)
    (LAB/'Automation/Evidence/runtime-world-source.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))
if __name__=='__main__':main()
