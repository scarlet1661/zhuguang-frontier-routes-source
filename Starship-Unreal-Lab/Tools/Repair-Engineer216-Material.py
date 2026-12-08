"""One fixed importer material usage correction; preserves first GPU failure."""
from pathlib import Path
import importlib,os,ctypes,json,shutil,subprocess
V=importlib.import_module('Verify-EngineerCharacter216');L=V.LAB;O=V.OUT;E=L/'Automation/Evidence'
read=V.read;write=V.write;sha=V.sha
assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
V.guard();assert V.snapshot()==read(O/'protected-before.json')
plan=read(O/'plan.json');h=Path(plan['host']);n=Path(read(O/'native-run.json')['host'])
assert h==Path(os.environ['TEMP'])/'WayfarerPackaging/20261028-164512-62f62708'
assert n==Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/engineer216-20261028-163243-8c4d12'
assert read(E/'ShippingAcceptance/20261028-164851-2ea17541/status.json')['passed']
assert read(L/'Automation/shipping-acceptance-authorization.json')['consumed']
assert 'candidateVariant' not in plan
b=O/'material-before';b.mkdir()
for name in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(E/name,b/name)
shutil.copy2(O/'plan.json',b/'plan.json');shutil.copy2(O/'authorization.json',b/'authorization.json')
rel='Content/Engineer216/Materials/M_Engineer.uasset'
assert sha(n/rel)==sha(h/rel)==plan['engineerAssets'][rel]
shutil.copy2(n/rel,b/'M_Engineer.uasset')
shutil.copytree(h/'UATLogs',b/'UATLogs')
before={p.relative_to(n).as_posix():sha(p) for p in (n/'Content/Engineer216').rglob('*.uasset')}
shutil.copy2(L/'Tools/Engineer216-material.py',n/'material216.py')
env=os.environ.copy();env.update(WAYFARER_ENGINEER216_FIXED='MAIN216',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(n/'HostProject.uproject'),'-run=pythonscript','-script='+str(n/'material216.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoCrashDialog','-notraceserver','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(n/'material216.log')]
with (O/'material.stdout.log').open('wb') as f:r=subprocess.run(args,cwd=n,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False,timeout=360)
shutil.copy2(n/'material216.log',O/'material.log');assert r.returncode==0
d=read(n/'material216-result.json');assert d['passed']
after={p.relative_to(n).as_posix():sha(p) for p in (n/'Content/Engineer216').rglob('*.uasset')}
assert before.keys()==after.keys() and [p for p in before if before[p]!=after[p]]==[rel]
shutil.copy2(n/rel,h/rel);plan['engineerAssets'][rel]=sha(n/rel)
write(O/'material-fix.json',dict(**d,changedAssets=[rel],beforeSha256=before[rel],afterSha256=after[rel]))
plan['candidateVariant']='engineer-material1';write(O/'plan.json',plan);write(E/'runtime-package-plan.json',plan)
(h/'uat-started.json').rename(h/'uat-started-material-before.json')
V.guard();assert V.snapshot()==read(O/'protected-before.json')
print('Skeletal usage corrected only in isolated material; original GPU evidence retained')
