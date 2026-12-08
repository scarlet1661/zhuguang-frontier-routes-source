"""Validate the concurrent delivery's identities and stated scope, not NPC placement."""
from pathlib import Path
import importlib.util,json
LAB=Path(__file__).resolve().parents[1];ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
spec=importlib.util.spec_from_file_location('hashes',LAB/'Tools/Verify-StellarCollision.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
root=ART/'ART-FUT-MOD-01-layout-r2/staging';inventory=h.verify_package(root);d=h.read(root/'data/mod01-r2-checks.json')
for row in d['sources'].values():assert h.sha(LAB.parent/row['path'])==row['sha256']
cpp=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCharacter.cpp'
assert h.sha(cpp)==d['capsule']['sourceSha256']
assert d['capsule']['radiusCm']==32 and d['capsule']['halfHeightCm']==89
for key in ('W1','W2'):assert d['candidates'][key]['sharesPlayerTerminalSpace'] and d['candidates'][key]['protectedZones']
assert d['candidates']['S2']['boxSmallerThanCapsule']
m=h.read(ART/'ART-GP-006-main175-marker-slot/staging/manifest.json')
refs=[]
for row in m['collision']['unchangedFiles']:
    p=ART/'ART-GP-006-main173-closeout/staging'/row['file'];assert h.sha(p)==row['sha256'];refs.append(row)
report=dict(task='MAIN176',packageIdentityPassed=True,modPackage=inventory,sourceHashesPassed=True,unchangedMarkerCollisionReferences=refs,
    closed=['W1/W2 no longer claimed permanently clear','S2 55cm limitation explicit','static/source/runtime-unknown layers distinguished'],
    remaining=['S3 and yield positions are only proposals; do not install NPC before actual runtime collision and full movement validation',
               'Floor top below MaxStepHeight is not sufficient proof of walkability: collision slopes, step side face, head clearance and continuous route must be tested',
               '1.7cm yield margin is not robust placement evidence; prefer 20cm candidates for a later pathfinding prototype',
               'One engineering review is needed for the marker two-slot native import; do not alter currently tested MAIN175 assets'],
    artModified=False,geometryIndependentlyRecomputed=False,gpuVerified=False)
out=LAB/'Automation/Evidence/HavenIntegration-20261026/delivery-followup.json';assert not out.exists();out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(dict(passed=True,files=inventory['count'],collisionReferences=len(refs))))
