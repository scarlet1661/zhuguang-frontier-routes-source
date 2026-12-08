"""Assemble MAIN177 delta evidence; keep prior full-game/GPU history separate."""
from pathlib import Path
import json,hashlib,shutil,datetime
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence/MarkerPatch-20261026'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
marker=E/'20261026-181023-955d41e4';native=E/'qinghe-20261026-181405-2b13eed2'
mi=read(marker/'marker-import.json');mr=read(marker/'marker-reload.json');ms=read(marker/'status.json');qs=read(native/'status.json');qr=read(native/'qinghe-native-collision.json');source=read(E/'qinghe-source-review-r2.json');supp=read(E/'qinghe-supplement-review.json')
assert mi['passed'] and mr['passed'] and ms['passed'] and ms['productionAndBaseUnchanged']
assert qs['passed'] and qs['productionUnchanged'] and qr['passed'] and source['sourceChecksPassed'] and supp['passed']
asset=Path(ms['retainedCandidate']);receipt=read(asset/'candidate.json');assert all(sha(asset/p)==v for p,v in receipt['assets'].items())
warnings={}
for p in (marker/'import.stdout.log',marker/'reload.stdout.log',native/'native.stdout.log'):
    lines=p.read_text(encoding='utf-8-sig',errors='replace').splitlines();warnings[str(p.relative_to(E))]=[x for x in lines if any(t in x for t in ('Warning:','Error:','Fatal error'))]
assert not any(warnings.values()),warnings
before=read(marker/'production-before.json');after=read(marker/'production-after.json');assert before==after
normal=read(E/'terrain-normal-detail.json')
result=dict(task='MAIN177',state='marker-native-delta-passed-qinghe-source-and-convex-passed-normal-revision-required',
    marker=dict(importChecks=len(mi['checks']),reloadChecks=len(mr['checks']),vertices=48,triangles=72,slotTriangles=[24,48],
                socketsUnchanged=2,contactBoxesUnchanged=2,candidateAssets=3,candidate=str(asset),
                nativeComparedAttributes='positions/normals/tangents/UV/winding; saved and reopened',
                priorFullGameEvidence='../HavenIntegration-20261026/review.json',fullGameRerunThisDelta=False),
    qinghe=dict(parts=11,fbxFiles=13,sourceChecks=77,packageFiles=source['package']['count'],previewFiles=source['previews']['count'],evidenceFiles=supp['package']['count'],
                solidTriangles=supp['totals']['solid'],solidOwnProxyCoverage=supp['totals']['ownElementCovered'],decorationTriangles=supp['totals']['decorative'],
                nativeConvexes=len(qr['hulls']),nativeQueries=sum(r['queryCount'] for r in qr['hulls']),
                maxNativeSupportErrorCm=max(r['supportErrorCm'] for r in qr['hulls']),maxAxisRayErrorCm=max(ray['errorCm'] for r in qr['hulls'] for ray in r['axisRays']),
                nearPositionColourUvSeamsPassed=True,maxSharedNormalAngleDeg=max(p['worst']['angleDeg'] for p in normal['pairs']),
                nativeTriangleSurfaceVerified=False,fullGameIntegrationVerified=False,farPackageReviewed=False),
    protection=dict(productionAssets=sum(p.startswith('Content/') for p in before),runtimeSourceFiles=sum(p.startswith('Plugins/WayfarerRuntime/Source/') for p in before),
                    originalHashesUnchanged=True,base67AssetsUnchanged=True,claudeSourceWritten=False,unityTouched=False,personalSaveAccessed=False,desktopChanged=False),
    execution=dict(gpu=False,normalWindowsToken=True,windowsAdminRequested=False,osInputUsed=False,processErrorModeLocalOnly=True,compilerCachePreflight=True,ownTestProcessesFinished=True,finalRuntimeWarnings=warnings),
    retainedFailures=[dict(path='20261026-180734-a2d6d170',reason='QA loaded existing widget material instance as UMaterial instead of UMaterialInterface; fixture corrected, no asset defect'),
                     dict(path='qinghe-source-review.json',reason='Rounded decimal string comparison falsely rejected <0.01mm FBX/OBJ differences; direct per-vertex max error check corrected in r2, no source change')],
    requiredNext=['Claude minimal near terrain normal-only r2 with full near/far global normal continuity evidence',
                  'Codex triangleSurface/native whole near+far additive import and complete-game collision integration after source revision',
                  'GPU text, seams, lighting and LOD acceptance before installation; no graphics verification in MAIN177'])
out=E/'review.json';assert not out.exists();write(out,result)
checkpoint=LAB/'Automation/Evidence/navigation-acceptance.json';backup=E/'navigation-acceptance-before-main177.json';assert not backup.exists();shutil.copy2(checkpoint,backup)
c=read(checkpoint);c.update(task='MAIN177',head='736bf6a',status=result['state'],currentCpuDelta=dict(evidence=str(out),gpuVerified=False,installed=False,markerCandidate=str(asset),qingheNormalRevisionRequired=True),currentRequiredNext=result['requiredNext'])
c['art']['limitations']=['Prior MAIN176 full-game and earlier GPU/executable fields remain historical, not proof of MAIN177 graphics acceptance.', '07 native delta accepted only in isolation; 65 Qinghe convexes accepted, terrain normals require revision.', 'No near/far native terrain or gameplay integration claim; desktop remains MAIN141.'];write(checkpoint,c)
print(json.dumps(dict(markerChecks=len(mi['checks'])+len(mr['checks']),nativeConvexes=len(qr['hulls']),nativeQueries=result['qinghe']['nativeQueries'],maxAxisRayErrorCm=result['qinghe']['maxAxisRayErrorCm'],productionAssets=result['protection']['productionAssets'])))
