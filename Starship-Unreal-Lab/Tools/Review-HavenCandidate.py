"""Review MAIN175 receipts and latest complete Claude supplements, read-only inputs."""
from pathlib import Path
import json,hashlib,importlib.util,collections
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent;E=LAB/'Automation/Evidence/HavenCandidate-20261026'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
spec=importlib.util.spec_from_file_location('fixed_package_checks',LAB/'Tools/Verify-StellarCollision.py');checks=importlib.util.module_from_spec(spec);spec.loader.exec_module(checks)
attempts=[]
for directory in sorted(p for p in E.iterdir() if p.is_dir()):
    s=read(directory/'status.json');attempts.append(dict(directory=directory.name,state=s['state'],error=s.get('error'),passed=s.get('passed',False)))
    if s.get('passed') and s['state']=='completed':latest=(directory,s)
d,s=latest
reports={name:read(d/f'haven-{name}.json') for name in ('import','reload')}
for name,r in reports.items():
    assert r['passed'] and all(x['passed'] for x in r['checks'])
    assert len(r['meshes'])==35 and len(r['contacts'])==21 and r['bodyRayPositiveHits']==r['worldBroadphasePositiveHits']==21
    assert r['lodSwitches']==14 and r['outboundSweeps']==2 and r['outerRotationSamples']==120
    assert sum(x['boxes'] for x in r['contacts'])==480 and sum(x['convex'] for x in r['contacts'])==57
    assert not r['gpuVerified'] and not r['gameplayOrSaveLoaded']
assert read(d/'production-before.json')==read(d/'production-after.json')
for rel,h in read(d/'production-after.json').items():assert sha(LAB/rel)==h,rel
stage=Path(s['retainedCandidate']);receipt=read(stage/'candidate.json');assert len(receipt['assets'])==67
for rel,h in receipt['assets'].items():assert sha(stage/rel)==h,rel
art=ROOT/'Starship-Interior/artifacts/gameplay-art';supplements={}
for name in ('ART-FUT-KIT-01-index-r2','ART-FUT-NAV-01-concept-r2'):
    i=checks.verify_package(art/name/'staging');supplements[name]=dict(count=i['count'],integrityPassed=True)
kit=read(art/'ART-FUT-KIT-01-index-r2/staging/data/kit-index.json')
for row in kit['rows']:assert sha(ROOT/row['file'])==row['sha256']
source_manifest={r['file']:r for r in read(ROOT/'Starship-Interior/assets/pbr/manifest.json')}
provenance=[]
for row in kit['rows']:
    if not row.get('pixelCheck'):continue
    pc=row['pixelCheck'];p=ROOT/pc['against'];md5=hashlib.file_digest(p.open('rb'),'md5').hexdigest()
    assert md5==pc['sourceMd5']==source_manifest[p.name]['md5']
    provenance.append(dict(file=row['name'],source=pc['against'],md5=md5,documentedLicense=source_manifest[p.name]['license'],pixelComparison='author evidence, not independently repeated'))
oldnav=read(art/'ART-FUT-NAV-01-concept/staging/icons/icons.json');newnav=read(art/'ART-FUT-NAV-01-concept-r2/staging/icons/icons.json')
changed=[]
for new in newnav:
    old=next(x for x in oldnav if x['key']==new['key'])
    if new['sha256']!=old['sha256']:changed.append(new['key'])
assert set(changed)=={'nav_q_exit','nav_approach','nav_brake'}
out=dict(task='MAIN175',status='formal-haven-candidate-import-reload-cpu-passed-not-installed',evidence=str(d),candidate=str(stage),
         formalParts=21,lodFiles=35,materialInstances=11,collisionBoxes=480,collisionConvexes=57,stagedAssets=67,
         importChecks=len(reports['import']['checks']),reloadChecks=len(reports['reload']['checks']),
         maxBoundsErrorCm=max(m['boundsErrorCm'] for r in reports.values() for m in r['meshes']),
         worldBroadphasePositiveHits=21,lodAlternativesChecked=14,fixedHeadingDepartureSweeps=2,outerApproachRotations=120,
         productionUnchanged=True,sourceArtWritten=False,personalSaveAccessed=False,unityChanged=False,desktopChanged=False,gpuVerified=False,
         supplements=supplements,kit=dict(referencesChecked=len(kit['rows']),layers=dict(collections.Counter(r['layer'] for r in kit['rows'])),provenance=provenance),
         nav=dict(changedKeys=changed,unchangedKeys=10,grayscaleBoardViewed=True,conceptReadabilityAccepted=True,actualHudVerified=False),
         limitations=['Candidate contains new A/B art only, not full current ship/map/door/stair gameplay.',
                      'Rotation checks sample outer approach at UE(70000,0,0)cm; not continuous arbitrary rotations or hangar maneuver approval.',
                      'Widget material, mount and safe area verified; NullRHI did not render glyphs or occlusion pixels.',
                      'Steady emission is a conservative candidate (source colour x1), not calibrated final lighting; Blender preview strength is not copied.',
                      'LOD assets remain separate candidates; no final distance or Nanite policy frozen.',
                      'Four concept-only native precision findings from MAIN174 remain open.'],attempts=attempts,activeBackgroundTasks=[])
p=E/'review.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:out[k] for k in ('status','formalParts','stagedAssets','importChecks','reloadChecks','maxBoundsErrorCm','supplements','nav')},ensure_ascii=False))
