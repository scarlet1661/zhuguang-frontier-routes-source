"""Intersect the secondary map light rays with ship shadow casters at measured hatch pixels."""
from functools import lru_cache
import sys
import numpy as np
from sun_paths import hits
from probe import L, module, read, ref, write

ev=L/'Automation/Evidence'
wall=read(ev/'Cabin632/boundary.json')
sys.path.insert(0,str(L/'Tools/Foundation574'))
from check_views import ue_basis
direction=-ue_basis(wall['fill']['rotation'])[0]
points=np.array([r['worldCm'] for r in wall['views']['720']['readings']])
parser=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p1/source/fbx_raw.py'
raw=module('fill_source',parser)
raw.parse_fbx=lru_cache(maxsize=2)(raw.parse_fbx)
manifest=read(L/'SourceData/import-manifest.json')
materials={m['id']:m for m in manifest['materials']}
active={r['actor'] for r in read(L/'SourceData/runtime-bindings.json')['actors']}
liner=read(ev/'Cabin608/native/reopen.json')
rows=[[] for p in points]
for item in manifest['parts']:
    pid=item['id']
    if pid not in active or not item.get('shadow') or item['kind']!='visual' or not item.get('fbx'):
        continue
    if any(materials[s]['transparent'] for s in item['slots']):
        continue
    extent=np.array([item['boundsMin'],item['boundsMax']])
    near,far=np.sort((extent[:,None,:]-points[None,:,:])/direction,axis=0)
    within=np.flatnonzero(np.maximum(.03,near.max(1))<=np.minimum(1200.,far.min(1)))
    if not len(within):continue
    if pid in liner:
        meshes=liner[pid]['lods'][0]
        tris=np.asarray(meshes['positions'])[np.asarray(meshes['indices']).reshape(-1,3)]+item['origin']
        kind='reopened liner LOD0'
    elif pid=='part_02463':
        with np.load(ev/'Hood588/expected.npz') as a:tris=a['positions']*[100,-100,100]+item['origin']
        kind='installed hood source'
    else:
        m=raw.model_mesh(L/'SourceData/FBX'/item['fbx'],pid)
        tris=(np.asarray(m['vertices'])*[100,-100,100]+item['origin'])[np.asarray(m['polygons'])]
        kind='original ship source'
    for i in within:
        for face,d in hits(points[i],direction,tris):
            if d<=.03 or d>1200:continue
            rows[i].append(dict(part=pid,name=item['name'],distanceCm=round(d,2),face=face,mesh=kind))
for r in rows:r.sort(key=lambda a:a['distanceCm'])
result=[dict(pixel=r['pixel'],side=r['side'],hits=h) for r,h in zip(wall['views']['720']['readings'],rows)]
write(ev/'Cabin633/fill-paths.json',dict(source=ref(ev/'Cabin632/boundary.json'),toFill=direction.tolist(),samples=result,
    scope='Two-sided opaque ship source geometry up to 12m, baseline bounds and default local part poses. Omits station, translucent slots, component visibility and shadow render LOD; nearest ray hit is a possible blocker only.'))
print([(r['pixel'],[(v['part'],v['distanceCm']) for v in r['hits'][:3]]) for r in result])
