"""Record reviewed MAIN224 evidence; author packages remain read-only."""
from pathlib import Path
import json, hashlib, datetime
L=Path(__file__).resolve().parents[1]; E=L/'Automation/Evidence/CombatFeedback224-20261029'
read=lambda p:json.loads(p.read_text('utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2),'utf-8')
cpu=read(E/'cpu-review.json'); native=read(E/'native-run.json'); gpu=read(E/'gpu-run224.json')
N=Path(native['evidence']); G=Path(gpu['evidence'])
assert cpu['passed'] and len(cpu['checks'])==72
for p in (N/'status.json',G/'status.json'):
 d=read(p); assert d['passed'] and d['state']=='completed' and d['productionUnchanged'] and d['pid'] is None
security=read(G/'security-after.json'); assert security['readable'] and not security['firewallEvents'] and security['uacEventCount']==0
images=sorted(G.glob('*.png')); assert len(images)==20
pixels=read(G/'pixel-check.json'); assert pixels['depthBrightPixelsBefore']>0 and pixels['depthBrightPixelsRemaining']==0
freezes=[]
for rel,expected in [
 ('ART-GP-008-combat-feedback-v1/staging-p1','c01ee58e1985b21209e477facfcba7f197cbe6adc713740be84e94e8c98d8b99'),
 ('ART-GP-007-interceptor-visual-v1/staging-p2','da17ab6a61bf1ff9e1fc0fcfdabe8afa8522e60dbd416cad6b1137b30fbba557'),
 ('ART-GP-006-NPC-engineer-v1/staging-p1-r3','8623baf2cf7caa3acdebdff06da8b842069bb7452468524ada6901b07a3c5364')]:
 root=L.parent/'Starship-Interior/artifacts/gameplay-art'/rel
 assert sha(root/'SHA256SUMS.txt')==expected
 count=0
 for line in (root/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
  h,r=line.split(maxsplit=1); p=(root/r.lstrip('*')).resolve(); assert p.is_relative_to(root.resolve()) and sha(p)==h; count+=1
 freezes.append(dict(package=str(root),manifestSha256=expected,verifiedFiles=count))
result=dict(task='MAIN224',at=datetime.datetime.now().astimezone().isoformat(),prototypeAccepted=True,
 scope='Frozen GP008 source, native import/reopen, isolated UE SceneCapture appearance. Not full Play/combat integration.',
 cpuChecks=72,nativeEvidence=str(N),gpuEvidence=str(G),gpuImages=len(images),imageHashes={p.name:sha(p) for p in images},
 sourcePackagesUnchanged=freezes,installed=False,gameplayEnabled=False,personalSaveAccessed=False,authorFlagsChanged=False,
 importDecision=dict(texture='RGBA BC7, sRGB RGB, retained linear coverage alpha, clamp',material='Unlit additive; depth test on; Enabled default 0',atlas='4x4 top-left row major; 0.25 tile UV; bounded preview has no mipmaps',size='Use delivered cm/pivots; main thrust 1.5x; no extra FBX rotation after importer'),
 visualFindings=['Standard/low, warm/cool tint, one-shot terminal frames show no black alpha rectangle or excessive white bloom in tested views.',
 'Nominal muzzle and tail sizes fit the 12m P2 prototype; muzzle remains small but visible at 45m; thrust readable at 45m and 80m.',
 'Depth occluder removes all 2921 sampled bright effect pixels; no through-wall effect remains in this test.',
 'Exact rear view exposes the flat-sheet edge. Keep side sheets plus optional cone for rear readability; cone is visible but has a dark center.',
 'Mounted surface sparks are angle-dependent; runtime billboarding/normal alignment remains engineering work.'],
 blockingAuthorRepairs=[],nonBlockingAfterRequiredResources=['Consider softer rear cone/nozzle transition only after runtime integration and ordinary chase-view review. Do not repackage now.'],
 unverified=['Actual gameplay triggers, pauses, cancellation, duration playback and pooled lifecycle','Timed full-animation playback and full encounter HUD compositing','High effect counts, atlas mip/filter strategy and target-hardware performance','Real combat or final aesthetic quality'],
 retainedFailures=['Three native material API issues corrected by Codex, not author repair.','First GPU run stopped at low-tier material first-use compilation. All 10 materials preloaded, recompiled, then 20 captures rerun; previous evidence retained.'],
 nextClaude='ART-GP-009-P1 encounter HUD source kit; freeze GP008/P2/engineer r3; no blocking repackage.')
write(E/'review.json',result); write(L/'Docs/ArtContracts/ART-GP-008-P1-main224-engineering.json',result)
print(json.dumps(dict(prototypeAccepted=True,images=20,blockingAuthorRepairs=0,freezes=[f['verifiedFiles'] for f in freezes])))
