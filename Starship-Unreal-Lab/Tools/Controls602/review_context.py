"""Close current binding/AO dependencies from owning source, without rebaking."""
from prepare import L,P,E,read,sha,write
from pathlib import Path
import re
import numpy as np

c=read(E/'cpu.json'); manifest={r['id']:r for r in read(L/'SourceData/import-manifest.json')['parts']}
binds={r['actor']:r for r in read(L/'SourceData/runtime-bindings.json')['actors']}
parts=c['parts']; ids=set(parts); kept={'part_00135','part_00136','part_00137'}
source=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
binding_file=L/'SourceData/runtime-cabin-bindings.json'; cabin=read(binding_file)
for pid in ids|kept:
    r=binds[pid];assert r['kind']=='visual' and not r['mechanism'] and not r['collisionEnabled']
    assert not any(pid in str(r) for key in ('pivots','items','hideAlways','texts') for r in cabin.get(key,[])),pid
production=[]
for f in source.glob('*'):
    if f.suffix not in ('.h','.cpp','.inl') or 'Audit' in f.name:continue
    hits=sorted(ids&set(re.findall(r'part_\d{5}',f.read_text('utf-8-sig'))))
    if hits:production.append(dict(path=str(f),sha256=sha(f),parts=hits))
assert [Path(r['path']).name for r in production]==['WayfarerControls602.h']
bake=P/'staging-p3/source/p34_bake.py';build=P/'staging-p3/source/p34_build.py'
assert 'SC.world.light_settings.distance = 0.15' in bake.read_text('utf-8')
assert 'same top face and chamfer, a 0.3 cm embedding seam round the visible side' in build.read_text('utf-8')
display=read(L/'Automation/Evidence/Cockpit600/cpu.json')['parts']
def gap(a,b):
    return float(np.linalg.norm(np.maximum(0,np.maximum(np.array(a['boundsMin'])-b['boundsMax'],np.array(b['boundsMin'])-a['boundsMax']))))
distances=[dict(control=a,display=b,minimumBoxDistanceCm=gap(manifest[a],manifest[b])) for a in ids for b in display]
nearest=min(distances,key=lambda r:r['minimumBoxDistanceCm']);assert nearest['minimumBoxDistanceCm']>15
proof=[]
for row in c['reusedChecks']:
    f=Path(row['path']);assert sha(f)==row['sha256'] and read(f)['passed'];proof.append(row)
for h in (720,1080):
    r=read(E/f'normal/client{h}.json');assert r['passed'] and r['pid'] is None
    m=read(E/f'terminal/shipping/{h}/phase-108.json')['presentationMetrics']
    assert m['passed'] and m['otherAssetsUnchanged'] and m['screens']['passed']
write(E/'current-context.json',dict(passed=True,method='Owning-source review plus existing immutable geometry proof and current ordinary component/visual evidence; not acceptance of unfinished MAIN601 author map.',
    inputs={str(f):sha(f) for f in (L/'SourceData/import-manifest.json',L/'SourceData/runtime-bindings.json',binding_file,bake,build)},
    staticControls=sorted(ids),keptOriginalRings=sorted(kept),productionReferences=production,
    displayAO=dict(bakeRangeCm=15,nearestBoxes=nearest,conclusion='Accepted MAIN600 display shells remain inside original boxes; they lie outside P3 AO range in either direction.'),
    p4=dict(installed=False,dependency='P3 was baked with P4 candidates; P4 changes only a side seam below its preserved top support and chamfer. Existing MAIN204/206 geometry evidence reused, with no visible stale contact band in the two-resolution ordinary views.',requiredForP3=False),
    support=dict(throttleBars='Original top support restored by MAIN204; unchanged bars and transforms retained.',boot='Only previously authorised skirt extension retained; three original hidden rings retained.'),
    geometryProof=proof,visualEvidence=[str(E/f'normal/client{h}.json') for h in (720,1080)],
    limits=['AO neighbourhood is bounded analytically for accepted display shells; no new AO bake or continuous ray proof is claimed.','No moving joystick/throttle gameplay exists or is added.','P4 pads are independent backup, not accepted or installed here.']))
print('Current16 static bindings and original support retained; display AO nearest box:',nearest)
