"""Summarize completed MAIN176 evidence; no engine launch, no source writes."""
from pathlib import Path
import json,hashlib,datetime
LAB=Path(__file__).resolve().parents[1];ROOT=LAB/'Automation/Evidence/HavenIntegration-20261026'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
OUT=ROOT/'review.json';assert not OUT.exists()
runs=[(p.parent,read(p)) for p in ROOT.glob('*/status.json')]
good=[(p,s) for p,s in runs if s.get('passed') and s['state']=='completed' and s.get('productionUnchanged')]
assert good,'No fully completed run'
e,s=max(good,key=lambda r:r[0].name);host=Path(s['host'])
client=read(e/'client-integration-verification.json');stellar=read(e/'stellar-client-verification.json');haven=read(e/'haven-integration-verification.json')
assert client['passed'] and stellar['passed'] and haven['passed']
before=read(e/'production-before.json');after=read(e/'production-after.json');assert before==after
assert all(sha(LAB/k)==v for k,v in after.items()),'Live baseline changed after run; inspect without reverting'
def check_rows(x):
    rows=[]
    if isinstance(x,dict):
        if 'name' in x and ('pass' in x or 'passed' in x):rows.append(x)
        for v in x.values():rows.extend(check_rows(v))
    elif isinstance(x,list):
        for v in x:rows.extend(check_rows(v))
    return rows
checks=check_rows(client)+check_rows(haven);assert checks and all(x.get('pass',x.get('passed')) for x in checks)
log=(e/'integration.stdout.log').read_text(encoding='utf-8',errors='replace')
issues=[l for l in log.splitlines() if ': Error:' in l or ': Warning:' in l or ' FAIL' in l]
assert not issues,issues[:10]
stage=LAB/'Staging/Haven175/20261026-170329-b5f2a75a';receipt=read(stage/'candidate.json')
assert all(sha(host/k)==v and sha(stage/k)==v for k,v in receipt['assets'].items())
reports={str(p.relative_to(e)):sha(p) for p in e.rglob('*.json')}
result=dict(task='MAIN176',completedAt=datetime.datetime.now().astimezone().isoformat(),passed=True,run=str(e),host=str(host),
    currentMap='/Game/Wayfarer/Maps/WayfarerPlay',candidateAssetCount=67,candidatePartCount=21,originalAssetCount=sum(k.startswith('Content/') for k in before),
    originalRuntimeSourceCount=sum(k.startswith('Plugins/WayfarerRuntime/Source/') for k in before),productionIdentityUnchanged=True,
    checks=len(checks),fullStellarFreightTrips=stellar['trips'],stellarDiskReopens=stellar['reopens'],
    fullGameIntegration=haven,reportHashes=reports,engineWarningErrorLines=issues,
    attempts=[dict(run=str(p),state=r['state'],passed=r.get('passed',False),error=r.get('error')) for p,r in runs],
    graphicalErrorIncident=dict(occurred=True,process='dotnet.exe',likelyCause='UnrealBuildTool cache access denied in sandbox caused unhandled .NET exception',
        fixedRunnerGuards=['cache read/write preflight before dotnet','process-local error mode inherited by own child processes'],
        negativePreflightVerified=True,systemSettingsModified=False),
    limits=['NullRHI actual game simulation, not GPU or human Play acceptance','No glyph rasterization / lighting / seams / LOD visual approval','Continuous arbitrary-angle pilot clearance not certified by sampled observer; existing navigation guard remains active',
            'Fixture-only runtime overlay; no live map/plugin/assets installed','New Claude two-slot marker reviewed as source only; not mixed into this fixed MAIN175 candidate'],
    desktopChanged=False,personalSaveAccessed=False,unityModified=False,claudeSourcesModified=False)
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(passed=True,checks=len(checks),run=e.name,stellarDiskReopens=stellar['reopens'],samples=haven['samples'],mechanismEnvelopeSamples=haven['mechanismEnvelopeSamples'])))
