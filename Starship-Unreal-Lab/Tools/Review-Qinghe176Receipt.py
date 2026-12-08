"""Receipt-only checkpoint for Claude's concurrently completed Qinghe near pack."""
from pathlib import Path
import importlib.util,json
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006C-qinghe/staging-near'
spec=importlib.util.spec_from_file_location('hashes',LAB/'Tools/Verify-StellarCollision.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
inventory=h.verify_package(ROOT);m=h.read(ROOT/'manifest.json')
for path,key in [('coordinateContract','coordinateContractSha256'),('productionHandoff','productionHandoffSha256')]:assert h.sha(LAB.parent/m[path])==m[key]
assert m['coordinateContractRevision']==2 and len(m['parts'])==11
report=dict(task='MAIN176',delivery=m['deliveryId'],packageIntegrityPassed=True,package=inventory,parts=len(m['parts']),
    fbxFiles=len(list((ROOT/'fbx').glob('*.fbx'))),objFiles=len(list((ROOT/'obj').glob('*.obj'))),contractRevision=2,
    geometryIndependentlyVerified=False,nativeCollisionVerified=False,installed=False,gpuVerified=False,
    findings=['Author coverage exempts 60 window triangles by a decoration bounding box. Supply exact component/triangle ownership; do not expand the exemption volume.',
              'Seven CPU view renders are declared pending and separate from this immutable pack. Deliver their own manifest, camera/exposure parameters and hashes; do not claim an engine screenshot.',
              'Keep both near/far terrain source complete and seams independently comparable. No replacement of the current ground until both packs pass engineering review.'],
    nextEngineeringReview='Raw FBX topology/colour/UV, primitive ownership, whole terrain/near-far seams, collision cooking and original approach envelopes; not yet performed in MAIN176')
out=LAB/'Automation/Evidence/HavenIntegration-20261026/qinghe-receipt.json';assert not out.exists();out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(dict(files=inventory['count'],parts=report['parts'],fbx=report['fbxFiles'],receiptPassed=True)))
