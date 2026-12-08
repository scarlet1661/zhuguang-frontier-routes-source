"""MAIN184 consolidate completed evidence without touching runtime/art/saves."""
from pathlib import Path
import datetime,hashlib,json,re
from zoneinfo import ZoneInfo
LAB=Path(__file__).resolve().parents[1];E=LAB/'Automation/Evidence/QingheR5-20261026';run=E/'20261026-222711-68c63f4a'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
s=read(run/'status.json');assert s['passed'] and s['productionUnchanged'] and s['claudeDeliveryUnchanged']
src=read(E/'source-review.json');proj=read(E/'projection-review.json');edge=read(E/'driver-edge-review.json');assert src['passed'] and proj['passed'] and edge['passed']
reports={p.name:read(p) for p in run.glob('*-verification.json')}
assert all(r['passed'] for r in reports.values())
native={n:read(run/(n+'.json')) for n in ('material-import','material-reload')};assert all(v['passed'] for v in native.values())
stage=Path(s['retainedCandidate']);candidate=read(stage/'candidate.json');assert all(sha(stage/rel)==h for rel,h in candidate['assets'].items())
logs={}
for name in ('material-import','material-reload','integration'):
    lines=(run/(name+'.stdout.log')).read_text(encoding='utf-8',errors='replace').splitlines();issues=[x for x in lines if re.search(r'\b(?:Warning|Error):',x)];logs[name]=dict(warningsOrErrors=issues);assert not issues,(name,issues[:3])
now=datetime.datetime.now(ZoneInfo('America/New_York')).isoformat()
before=read(run/'production-before.json');after=read(run/'production-after.json');assert before==after
result=dict(task='MAIN184',time=now,status='material-cpu-isolated-passed-tool-report-fix-and-gpu-pending',sourceChecks=len(src['checks']),projectionChecks=proj['checks'],driverChecks=edge['checks'],nativeChecks={k:len(v['checks']) for k,v in native.items()},fullGameChecks={n:len(v['checks']) for n,v in reports.items()},fullGameCheckTotal=sum(len(v['checks']) for v in reports.values()),candidateAssets=len(candidate['assets']),candidate=str(stage),candidateSha256=sha(stage/'candidate.json'),run=str(run),host=s['host'],currentCode='MAIN183',variant='B, distance + pixel-footprint fade, analytic UV gradients',materialBindingsVerified=8,sourceArtWritten=False,formalArtInstalled=False,formalRuntimeChanged=False,desktopChanged=False,unityChanged=False,personalSaveAccessed=False,gpuVerified=False,temporalFlickerVerified=False,productionUnchanged=True,protectedProductionFiles=len(before),protectedContentFiles=sum(k.startswith('Content/') for k in before),claudeDeliveryUnchanged=True,originalQingheCandidateAssetsUnchanged=79,toolRemaining=src['toolRobustnessGap'],logs=logs,activeBackgroundTasks=[],transitR3=read(E/'transit-r3-receipt.json'),limitations=['CPU previews are authored Cycles/numpy, not new Unreal GPU captures','CPU sampler/compile checks do not measure GPU cost or temporal aliasing','Malformed child statistics stops batch but lacks structured failure report; delegated local tool-only revision','Only the six authored terrain sample chunks, G1 greenhouse and W1 river; no whole-port material rollout'],failuresPreserved=['source-221654-68d6e67d: Codex expected FieldParcel filename typo','20261026-222125-ee905446: Codex preparation reference typo before engine start','20261026-222222-b04969c0: Codex float4-to-float2 material UV hookup rejected by SM6'],visualEvidence=[str((LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006D-qinghe-terrain-material/staging-r5/boards'/f).resolve()) for f in ('v006D-5-compare-1.png','v006D-5-compare-2.png','v006D-5-crops.png','checks-512/r5-512-oblique.png','checks-512/r5-512-layout.png')])
write(E/'review.json',result)
cp=LAB/'Automation/Evidence/navigation-acceptance.json';write(E/'navigation-acceptance-before-main184.json',read(cp));current=read(cp)
current.update(task='MAIN184',time=now,status=result['status'],currentCode='MAIN183',gpuVerified=False,actualSlateClicksVerified=False,desktopChanged=False,desktopVersion='MAIN141',unityChanged=False,personalSaveAccessed=False,sourceArtWritten=False,artInstalled=False,sourceChecks=len(src['checks']),nativeImportChecks=166,nativeReloadChecks=127,candidateAssets=len(candidate['assets']),candidate=str(stage.relative_to(LAB)),integrationReceipt=str((run/'status.json').relative_to(LAB)),integrationReview=str((E/'review.json').relative_to(LAB)),fullGameChecks=result['fullGameCheckTotal'],materialBindingsVerified=8,activeBackgroundTasks=[],next='Claude tool-only malformed-statistics/startup failure receipt fix; GPU visual acceptance remains deferred by user. Transit r3 received, D1-D7 not approved.')
current['latestConceptReceipt']=dict(delivery='TRANSIT-01 r3',receipt=str((E/'transit-r3-receipt.json').relative_to(LAB)),reviewed=False,installed=False)
write(cp,current)
print(json.dumps({k:result[k] for k in ('status','sourceChecks','nativeChecks','fullGameCheckTotal','candidateAssets','protectedContentFiles','protectedProductionFiles','activeBackgroundTasks')}))
