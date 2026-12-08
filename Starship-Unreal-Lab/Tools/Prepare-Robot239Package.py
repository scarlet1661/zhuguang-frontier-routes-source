"""Reuse finished fixed shipping host for robot visual candidate only."""
from pathlib import Path
import os,ctypes,importlib,shutil,subprocess
V=importlib.import_module('Verify-Robot239');L=V.LAB;O=V.OUT;E=L/'Automation/Evidence';read,write,sha=V.read,V.write,V.sha
def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin();V.guard()
    plan=read(E/'runtime-package-plan.json');host=Path(plan['host'])
    assert plan['task']=='MAIN237-flight-visual-package' and host==Path(os.environ['TEMP'])/'WayfarerPackaging/20261029-164902-511a2708'
    prior=read(E/'runtime-package-verification.json');assert prior['passed']
    for rel,h in prior['fileHashes'].items():assert sha(Path(prior['candidate'])/rel)==h
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',"Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    assert str(host).replace('\\','\\\\').lower() not in q.stdout.lower()
    runs=sorted(O.glob('runtime-*/status.json'),key=lambda p:p.stat().st_mtime,reverse=True)
    run=next(p for p in runs if (p.parent/'gpu-inspection-scope.json').exists())
    status=read(run);assert status['productionUnchanged'] and status['pid'] is None and status['task']=='MAIN239'
    cpu=run.parent;compiled=Path(status['host']);proof=read(cpu/'gpu-inspection-scope.json');assert proof['visualInspectionMayProceed'] and not proof['installationAllowed'] and proof['cpuReportSha256']==sha(cpu/'engineer-runtime-verification.json')
    for p in (L/'Plugins/WayfarerRuntime/Source').rglob('*'):
        if p.is_file():assert sha(p)==sha(compiled/p.relative_to(L))
    backup=O/'package-before';backup.mkdir()
    for n in ('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json'):shutil.copy2(E/n,backup/n)
    for n in ('uat-started.json','UATLogs/Log.txt','Config/DefaultGame.ini'):
        if (host/n).exists():d=backup/n;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(host/n,d)
    shutil.copytree(host/'Plugins/WayfarerRuntime/Source',backup/'Source')
    for n in ('Source','Binaries'):shutil.copytree(compiled/'Plugins/WayfarerRuntime'/n,host/'Plugins/WayfarerRuntime'/n,dirs_exist_ok=True)
    assets=read(cpu/'robot-assets.json')
    for rel,h in assets.items():
        assert rel.startswith('Content/Robot239/') and sha(compiled/rel)==h
        d=host/rel;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(compiled/rel,d)
    private=host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';audit=private/'WayfarerPackageAudit.cpp';base=sha(audit);s=audit.read_text('utf-8-sig')
    edits=[('#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "WayfarerRobotVisual.h"\n#include "Components/PoseableMeshComponent.h"\n#include "Engine/SkeletalMesh.h"'),
        ('void Finish(AWayfarerGameRuntime& R)','#include "WayfarerRobot239.inl"\nvoid Finish(AWayfarerGameRuntime& R)'),
        ('&&Phase!=29)','&&Phase!=29&&Phase!=30)'),('||Phase==28){','||Phase==28||Phase==30){'),
        ('    if(Phase==28||Phase==29){','    if(Phase==30){if(auto Result=RobotTick239(R)){PresentationMetrics=Result;Check(TEXT("fixed robot candidate acceptance"),B(Result,"passed"));ShotPath=Directory/TEXT("robot-30-34.png");Finish(R);}return;}\n    if(Phase==28||Phase==29){')]
    for a,b in edits:assert s.count(a)==1,a;s=s.replace(a,b)
    audit.write_text(s,encoding='utf-8');shutil.copy2(L/'Tools/Robot239-runtime.inc',private/'WayfarerRobot239.inl')
    cfg=host/'Config/DefaultGame.ini';s=cfg.read_text('utf-8-sig');s=s.replace('[WayfarerLighting]','+DirectoriesToAlwaysCook=(Path="/Game/Robot239")\n[WayfarerLighting]');cfg.write_text(s,encoding='utf-8')
    plan.update(task='MAIN239-robot-package',packageRevision='main239-r1',buildStatus=(cpu/'build-status.json').relative_to(L).as_posix(),robotAssets=assets,robotConfigSha256=sha(cfg),robotAuditBaseSha256=base,robotAuditSha256=sha(audit),robotIncludeSha256=sha(private/'WayfarerRobot239.inl'),testOnly=True,desktopEligible=False,robotViews=35,robotScopeSha256=sha(cpu/'gpu-inspection-scope.json'))
    write(E/'runtime-package-plan.json',plan);write(O/'package-plan.json',plan)
    marker=host/'uat-started.json'
    if marker.exists():assert sha(marker)==sha(backup/'uat-started.json');marker.unlink()
    print(str(host))
if __name__=='__main__':main()
