"""Fixed MAIN245 same-source Shipping continuation. No install or publication.

Uses existing ordinary-token, no-window/input/network/UAC and player/GPU gates.
Only starts a new package when the GPU gate succeeds, avoiding unused large builds.
"""
from pathlib import Path
import ctypes, importlib, json, os, shutil, subprocess, sys
L=Path(__file__).resolve().parents[1];E=L/'Automation/Evidence';O=E/'RobotShipping245-20261030'
V=importlib.import_module('Verify-ShippingRuntime');read,sha=V.read,V.sha
NAMES=('runtime-package-plan.json','runtime-package-verification.json','player-package-verification.json')
PS=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe'

def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin()
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert not sys.argv[1:]
    plan=read(O/'package-plan.json');assert plan['task']=='MAIN245-robot-package' and plan['testOnly'] and not plan['desktopEligible']
    assert Path(plan['host'])==Path(os.environ['TEMP'])/'WayfarerPackaging/20261029-164902-511a2708'
    status=dict(task='MAIN245',state='checking-gpu',desktopChanged=False,installed=False,personalSaveAccessed=False)
    try:gate=V.wait_for_low_gpu()
    except BaseException as ex:
        status.update(state='deferred-before-build',error=str(ex));V.write(O/'resume-status.json',status);raise
    status.update(gpuGate=str(gate))
    current={n:(E/n).read_bytes() for n in NAMES}
    for n in NAMES:assert current[n]==(O/'package-before'/n).read_bytes(),'Concurrent package task changed pointers'
    auth=L/'Automation/shipping-acceptance-authorization.json';old_auth=auth.read_bytes() if auth.exists() else None
    source=L/'Plugins/WayfarerRuntime/Source';host=Path(plan['host'])
    cpu=read((L/plan['buildStatus']).parent/'status.json');assert cpu['passed'] and cpu['pid'] is None and cpu['productionUnchanged']
    for p in source.rglob('*'):
        if p.is_file():
            assert sha(p)==sha(Path(cpu['host'])/p.relative_to(L))
            assert sha(host/p.relative_to(L))==(plan['robotAuditSha256'] if p.name=='WayfarerPackageAudit.cpp' else sha(p))
    for r,h in plan['robotCpuBufferAssets'].items():assert sha(host/r)==h
    assert sha(host/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRobot245.inl')==plan['robotIncludeSha256']==sha(L/'Tools/Robot245-runtime.inc')
    try:
        shutil.copy2(O/'package-plan.json',E/NAMES[0])
        commands=[
          [str(PS),'-NoProfile','-File',str(L/'Tools/Run-Headless.ps1'),'-Task','PackageRuntime','-TimeoutSeconds','1800'],
          [str(PS),'-NoProfile','-File',str(L/'Tools/Run-Headless.ps1'),'-Task','InspectRuntimePackage'],
          [sys.executable,'-B',str(L/'Tools/verify_runtime_package.py')],
          [sys.executable,'-B',str(L/'Tools/verify_player_package.py')]]
        for i,args in enumerate(commands):
            status.update(state='package',step=i,pid=None);V.write(O/'resume-status.json',status)
            with (O/f'package-step-{i}.log').open('xb') as out:
                p=subprocess.Popen(args,cwd=L,stdout=out,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW)
                status['pid']=p.pid;V.write(O/'resume-status.json',status)
                try:code=p.wait(1900)
                except BaseException:p.kill();p.wait();raise
            status['pid']=None;assert code==0,('Packaging stopped',i,code)
        for n in NAMES[1:]:shutil.copy2(E/n,O/n)
        exe=Path(read(E/NAMES[2])['executable'])
        V.write(auth,dict(task='MAIN245',scope='fixed-shipping-robot-30',executableSha256=sha(exe),consumed=False,lowGpuGate=True,noUAC=True,noOSInput=True,personalSaveAccessed=False,resolution=[1920,1080],verifierSha256=sha(L/'Tools/Verify-ShippingRuntime.py')))
        status.update(state='gpu',pid=None);V.write(O/'resume-status.json',status)
        V.run()
        status.update(state='completed',gpuEvidence=read(auth).get('evidence'))
    except BaseException as ex:
        status.update(state='stopped',error=str(ex));raise
    finally:
        if auth.exists() and read(auth).get('task')=='MAIN245':
            shutil.copy2(auth,O/'gpu-authorization-last.json')
            if old_auth is not None:auth.write_bytes(old_auth)
            else:auth.unlink()
        for n in NAMES:
            active=read(E/n)
            owned=(active.get('task')=='MAIN245-robot-package' if n==NAMES[0] else active.get('isolatedTask')=='MAIN245-robot-package' if n==NAMES[1] else 'main245-r1' in active.get('candidate',''))
            if owned:(E/n).write_bytes(current[n])
        status['pid']=None;V.write(O/'resume-status.json',status)
if __name__=='__main__':main()
