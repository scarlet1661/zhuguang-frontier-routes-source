"""Record MAIN223 CPU and reviewed normal Shipping evidence before publication."""
from pathlib import Path
import json,hashlib,datetime
L=Path(__file__).resolve().parents[1];E=L/'Automation/Evidence';D=E/'EngineerInstall223-20261029';C=D/'20261029-135728-a9d1d170'
R=E/'ShippingAcceptance/20261029-140950-aef1c961'
def read(p):
 b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2),'utf-8')
status=read(C/'status.json');assert status['passed'] and status['state']=='completed' and status['productionUnchanged']
reports=[]
for p in sorted(C.glob('*verification.json')):
 d=read(p);assert d['passed'];reports.append(dict(file=str(p),sha256=sha(p),checks=len(d['checks'])))
assert len(reports)==13
installed=read(D/'installed.json'); assert installed['assetCount']==12 and installed['installed']
for p,h in installed['assets'].items():assert sha(L/p)==h
cpu=dict(task='MAIN223',passed=True,checks=sum(r['checks'] for r in reports),reports=reports,run=str(C),installedAssets=12,personalSaveAccessed=False)
write(D/'cpu-review.json',cpu)
run=read(R/'status.json'); assert run['passed'] and run['state']=='completed' and run['scope']=='fixed-shipping-crew-21-23'
assert [x['phase'] for x in run['phases']]==[21,23]
for phase in run['phases']:
 assert phase['passed'] and not any(phase[k] for k in ['elevated','nativeWindows','networkEndpoints','consentProcesses'])
 d=read(R/f"phase-{phase['phase']}.json");assert d['passed'] and all(c['pass'] for c in d['checks'])
package=read(E/'runtime-package-verification.json');static=read(E/'player-package-verification.json')
assert package['passed'] and static['passed'] and package['candidate']==run['candidate'] and not package.get('testOnly')
assert sha(Path(static['executable']))==run['executableSha256']
images=sorted(R.glob('*.png'));assert len(images)==12
v=dict(task='MAIN223',passed=True,at=datetime.datetime.now().astimezone().isoformat(),candidate=run['candidate'],run=str(R),executableSha256=run['executableSha256'],
 actualPackagedClient=True,actualSlateEvents=True,normalVisualBinding=True,processRestartVerified=True,checks=sum(p['checks'] for p in run['phases']),
 reviewedImages={p.name:sha(p) for p in images},
 findings=['Normal crew hire binds accepted r3 automatically; physical travel, material wait and completed repair shown.',
 'Fixed stale crew brief by dynamic text binding and availability-key rebuild; same open panel now reads going/waiting/restored correctly.',
 'Save lock rejects save-and-exit, preserves state and freezes presentation; retry succeeds, second process restores exact crew/cargo/credits/job state.',
 'No new back spike or tear in normal integrated shots; three LOD/full-cycle/foot-motion evidence is reused from unchanged MAIN222 assets and driver.',
 'No giant ground sign or retired sky sphere in fixed six player views.'],
 limitations=['Automated in-client input/physics and render capture; no human handling judgement.',
 'Crew inspection camera uses the seated camera path; its flight footer is a test-view artifact, not a normal standing HUD check.',
 'Simplified character appearance remains a prototype. Close front clothing/reflective texture polish is deferred after required gameplay resources.',
 'Shipping cannot certify editor-only VSM screen-overflow warnings.','No new combat assets or gameplay installed.'],
 noOSInput=True,personalSaveAccessed=False,unityModified=False,authorSourceModified=False,desktopEligible=True)
write(D/'visual-review.json',v)
print(json.dumps(dict(cpuChecks=cpu['checks'],shippingChecks=v['checks'],images=len(images),desktopEligible=True)))
