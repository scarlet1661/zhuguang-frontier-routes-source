"""Single fixed repair of MAIN206 diagnostic timing and isolated screen sizes."""
from pathlib import Path
import json,os,shutil,subprocess,ctypes,hashlib
L=Path(__file__).resolve().parents[1];E=L/'Automation/Evidence';O=E/'CockpitBatches-20261028'
def read(p):
    b=p.read_bytes();return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False),'utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def guard():
    for name in ('protected-before.json','sources-before.json'):
        assert all(sha(L/p)==v for p,v in read(O/name).items())
assert not ctypes.windll.shell32.IsUserAnAdmin()
ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
guard();plan=read(O/'plan.json');assert plan['candidateVariant']=='cockpit-lod1'
assert read(L/'Automation/shipping-acceptance-authorization.json')['consumed']
h=Path(plan['host']);n=Path(read(O/'native-run.json')['host'])
assert h.parent==Path(os.environ['TEMP'])/'WayfarerPackaging'
assert n.parent==Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'
b=O/'lod1';b.mkdir()
for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):
    shutil.copy2(E/name,b/name)
shutil.copy2(L/'Tools/Cockpit206-runtime-supplement.inc',b/'runtime-body.inc')
write(b/'native-before.json',{p.name:sha(p) for p in (n/'Content/Cockpit206').glob('*.uasset')})
shutil.copytree(n/'Content/Cockpit206',b/'native-before')
shutil.copy2(L/'Tools/Cockpit206-calibrate.py',n/'calibrate206.py')
env=os.environ.copy();env.update(WAYFARER_COCKPIT206_ASSEMBLY='MAIN206',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(n/'HostProject.uproject'),'-run=pythonscript','-script='+str(n/'calibrate206.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoCrashDialog','-notraceserver','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(n/'calibration206.log')]
with (O/'calibration.stdout.log').open('wb') as f:
    r=subprocess.run(args,cwd=n,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False,timeout=360)
shutil.copy2(n/'calibration206.log',O/'calibration.log');assert r.returncode==0
d=read(n/'calibration206-result.json');assert d['passed'];write(O/'calibration.json',d)
for p in (n/'Content/Cockpit206').glob('*.uasset'):
    rel=p.relative_to(n).as_posix();assert rel in plan['cockpitAssets']
    shutil.copy2(p,h/rel);plan['cockpitAssets'][rel]=sha(p)
body=(b/'runtime-body.inc').read_text('utf-8')
edits=[
    ('TArray<TStrongObjectPtr<UStaticMesh>> CockpitProbes206;','TArray<TStrongObjectPtr<UStaticMesh>> CockpitProbes206;\ndouble CockpitSettle206=0;'),
    ('if(CockpitFrames206==0){','if(CockpitFrames206==0){\n        CockpitSettle206=FPlatformTime::Seconds();'),
    ('if(!CockpitPending206&&CockpitFrames206>(Colour?16:90)){','if(!CockpitPending206&&CockpitFrames206>90&&(!Isolated||FPlatformTime::Seconds()-CockpitSettle206>=.6)){'),
    ('{"colourDiagnostic",Colour},','{"colourDiagnostic",Colour},{"settledRealSeconds",FPlatformTime::Seconds()-CockpitSettle206},')]
for old,new in edits:assert body.count(old)==1,old;body=body.replace(old,new)
(L/'Tools/Cockpit206-runtime-supplement.inc').write_text(body,'utf-8')
shutil.copy2(L/'Tools/Cockpit206-runtime-supplement.inc',h/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerCockpit206.inl')
plan['candidateVariant']='cockpit-lod2';write(O/'plan.json',plan);write(E/'runtime-package-plan.json',plan)
assert (h/'uat-started.json').exists();(h/'uat-started.json').rename(h/'uat-started-lod1.json')
guard();print('isolated calibration complete; source geometry and production unchanged')
