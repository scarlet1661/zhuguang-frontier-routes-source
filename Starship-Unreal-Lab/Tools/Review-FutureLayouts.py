"""MAIN175 metadata and occupancy review only; never executes author scripts."""
from pathlib import Path
import importlib.util,json,hashlib
LAB=Path(__file__).resolve().parents[1];ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
spec=importlib.util.spec_from_file_location('package_checks',LAB/'Tools/Verify-StellarCollision.py')
checks=importlib.util.module_from_spec(spec);spec.loader.exec_module(checks)
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def overlap(a,b):
    dimensions=[min(a['max'][i],b['max'][i])-max(a['min'][i],b['min'][i]) for i in range(3)]
    return dimensions if min(dimensions)>0 else None
roots=[ART/x/'staging' for x in ('ART-FUT-MOD-01-layout','ART-FUT-SHIP-7A-layout')]
inventory=[checks.verify_package(p) for p in roots]
mod=read(roots[0]/'data/mod01-conflicts.json');zones=mod['protectedZones'];rows=[]
for candidate in mod['candidates']:
    if candidate['id'] not in ('W1','W2','S2'):continue
    use=candidate['states']['use'];hits=[]
    for name,z in zones.items():
        if name.startswith('front of terminal'):
            size=overlap(use,z)
            if size:hits.append(dict(zone=name,overlapCm=size))
    rows.append(dict(id=candidate['id'],declaredClear=candidate['clear'],useSizeCm=[use['max'][i]-use['min'][i] for i in range(3)],terminalOverlapWithoutExemption=hits))
assert all(r['terminalOverlapWithoutExemption'] for r in rows if r['id'].startswith('W'))
assert next(r for r in rows if r['id']=='S2')['useSizeCm'][:2]==[55,55]
result=dict(task='MAIN175',packages=[dict(root=i['root'],count=i['count']) for i in inventory],
            packageIntegrityPassed=True,visualOrNativeGameplayVerified=False,conceptOnly=True,occupancyReview=rows,
            currentPlayerCapsule=dict(radiusCm=32,halfHeightCm=89,sourceSha256=sha(LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCharacter.cpp')),
            findings=['W1/W2 author test exempts terminal-front zones: shared occupation needs runtime player/NPC arbitration; cannot call unrestricted clear.',
                      'S2 55x55cm is smaller than current player capsule diameter64cm; NPC capsule not frozen. No placement approval.',
                      'Source snapshot references need SHA and runtime-generated collision/interaction exclusion inventory before engineering handoff.',
                      'Ship layout lengths/heights/wing clearances remain concepts; cargo/door/landing envelopes and dynamics not verified.'],
            artWritten=False,saveAccessed=False)
out=LAB/'Automation/Evidence/HavenCandidate-20261026/future-layout-review.json';assert not out.exists();out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
