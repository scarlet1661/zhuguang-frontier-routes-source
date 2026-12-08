"""MAIN245: same-source MAIN243 robot candidate, no production install."""
from pathlib import Path
import os,ctypes,importlib,shutil,subprocess,json,sys
V=importlib.import_module('Verify-Robot239');L=V.LAB;E=L/'Automation/Evidence';O=E/'RobotShipping245-20261030'
read,write,sha=V.read,V.write,V.sha
NAMES=('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json')

def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003);V.guard()
    plan=read(E/NAMES[0]);host=Path(plan['host'])
    assert plan['task']=='MAIN237-flight-visual-package' and host==Path(os.environ['TEMP'])/'WayfarerPackaging/20261029-164902-511a2708'
    prior=read(E/NAMES[1]);assert prior['passed']
    for r,h in prior['fileHashes'].items():assert sha(Path(prior['candidate'])/r)==h
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',"Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    assert str(host).replace('\\','\\\\').lower() not in q.stdout.lower()
    cpu=E/'RobotDuty243-20261030/runtime-20261030-163307-e685b289';status=read(cpu/'status.json')
    assert status['passed'] and status['productionUnchanged'] and status['pid'] is None and status['task']=='MAIN243'
    compiled=Path(status['host']);proof=read(cpu/'engineer-runtime-verification.json')['robot239']['duty243']
    assert proof['passed'] and len(proof['checks'])==32
    for p in (L/'Plugins/WayfarerRuntime/Source').rglob('*'):
        if p.is_file():assert sha(p)==sha(compiled/p.relative_to(L)),p
    resume=sys.argv[1:]==['resume-cook'];assert sys.argv[1:] in ([],['resume-cook'])
    backup=O/'package-before'
    if resume:
        old=read(O/'cook-result.json');assert not old['passed'] and old['selected']==0 and "has no attribute 'is_hidden'" in old['error']
        assert read(O/'cook-status.json')['pid'] is None
        for r,h in read(O/'assets-before.json').items():assert sha(host/r)==h
        for n in ('cook-result.json','cook.log','cook-prep.stdout.log'):shutil.copy2(O/n,O/('first-'+n))
    else:backup.mkdir(parents=True)
    if not resume:
        for n in NAMES:shutil.copy2(E/n,backup/n)
        for n in ('uat-started.json','UATLogs/Log.txt','Config/DefaultGame.ini','WayfarerCandidate.uproject'):
            if (host/n).exists():d=backup/n;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(host/n,d)
        shutil.copytree(host/'Plugins/WayfarerRuntime/Source',backup/'Source')
    for n in ('Source','Binaries'):shutil.copytree(compiled/'Plugins/WayfarerRuntime'/n,host/'Plugins/WayfarerRuntime'/n,dirs_exist_ok=True)
    assets=read(cpu/'robot-assets.json')
    for rel,h in assets.items():
        assert rel.startswith('Content/Robot239/') and sha(compiled/rel)==h
        d=host/rel;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(compiled/rel,d)
    private=host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';audit=private/'WayfarerPackageAudit.cpp';base=sha(audit);s=audit.read_text('utf-8-sig')
    edits=[('#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "WayfarerRobotVisual.h"\n#include "Components/PoseableMeshComponent.h"\n#include "Engine/SkeletalMesh.h"'),
        ('void Finish(AWayfarerGameRuntime& R)','#include "WayfarerRobot245.inl"\nvoid Finish(AWayfarerGameRuntime& R)'),
        ('&&Phase!=29)','&&Phase!=29&&Phase!=30)'),('||Phase==28){','||Phase==28||Phase==30){'),
        ('    if(Phase==28||Phase==29){','    if(Phase==30){if(auto Result=RobotTick239(R)){PresentationMetrics=Result;Check(TEXT("fixed robot candidate acceptance"),B(Result,"passed"));ShotPath=Directory/TEXT("robot-30-34.png");Finish(R);}return;}\n    if(Phase==28||Phase==29){')]
    for a,b in edits:assert s.count(a)==1,a;s=s.replace(a,b)
    audit.write_text(s,encoding='utf-8');shutil.copy2(L/'Tools/Robot245-runtime.inc',private/'WayfarerRobot245.inl')
    cfg=host/'Config/DefaultGame.ini';s=cfg.read_text('utf-8-sig')
    if '+DirectoriesToAlwaysCook=(Path="/Game/Robot239")' not in s:s=s.replace('[WayfarerLighting]','+DirectoriesToAlwaysCook=(Path="/Game/Robot239")\n[WayfarerLighting]')
    cfg.write_text(s,encoding='utf-8')
    write(host/'robot245-marker.json',dict(task='MAIN245',testOnly=True))
    script=host/'robot245_cook.py';shutil.copy2(L/'Tools/Robot245-cook.py',script)
    project=host/'WayfarerCandidate.uproject';project_bytes=project.read_bytes();pd=read(project)
    for p in pd['Plugins']:
        if p['Name'] in ('PythonScriptPlugin','EditorScriptingUtilities'):p['Enabled']=True
    write(project,pd)
    before={p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*.uasset')};write(O/'assets-before.json',before)
    args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(project),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(host/'robot245-cook.log')]
    env=os.environ.copy();env.update(WAYFARER_ROBOT245_FIXED='MAIN245',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    try:
        with (O/'cook-prep.stdout.log').open('wb') as out:
            p=subprocess.Popen(args,cwd=host,env=env,stdout=out,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW)
            write(O/'cook-status.json',dict(pid=p.pid,state='running',gpu=False))
            try:code=p.wait(600)
            except BaseException:p.kill();p.wait();raise
        r=read(host/'robot245-cook-result.json');write(O/'cook-result.json',r)
        assert code==0 and r['passed'],r.get('error')
    finally:
        project.write_bytes(project_bytes)
        if (host/'robot245-cook.log').exists():shutil.copy2(host/'robot245-cook.log',O/'cook.log')
        write(O/'cook-status.json',dict(pid=None,state='ended',gpu=False))
    after={p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*.uasset')}
    changed={r:dict(before=before[r],after=h) for r,h in after.items() if h!=before[r]}
    assert changed and all(r.startswith(('Content/Wayfarer/Meshes/','Content/Wayfarer/Runtime/')) for r in changed)
    write(O/'cpu-buffers-assets.json',changed)
    plan.update(task='MAIN245-robot-package',packageRevision='main245-r1',buildStatus=(cpu/'build-status.json').relative_to(L).as_posix(),robotAssets=assets,robotConfigSha256=sha(cfg),robotAuditBaseSha256=base,robotAuditSha256=sha(audit),robotIncludeSha256=sha(private/'WayfarerRobot245.inl'),testOnly=True,desktopEligible=False,robotViews=35,robotCpuBufferAssets={r:v['after'] for r,v in changed.items()})
    write(E/NAMES[0],plan);write(O/'package-plan.json',plan)
    marker=host/'uat-started.json'
    if marker.exists():assert sha(marker)==sha(backup/'uat-started.json');marker.unlink()
    V.guard();print(json.dumps(dict(host=str(host),changedCpuAssets=len(changed),task=plan['task'])))
if __name__=='__main__':main()
