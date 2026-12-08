"""One retry after sandbox denied DDC before asset import. Ordinary token only."""
from pathlib import Path
import importlib,ctypes,os,subprocess,shutil
V=importlib.import_module('Verify-Engineer218');V.guard();O=V.O
assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
record=V.read(O/'native-run.json');h=Path(record['host']);old=Path(record['evidence'])
assert h==Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/engineer218-20261028-193951-78c292'
assert V.read(old/'status.json')['state']=='failed' and not (h/'import-result.json').exists()
assert 'no writable nodes' in (old/'import.stdout.log').read_text('utf-8',errors='replace')
ev=old/'retry-cache';ev.mkdir();shutil.copy2(h/'engineer_native.py',ev/'native-script.py')
V.write(O/'native-first-run.json',record);V.write(O/'native-run.json',dict(host=str(h),evidence=str(ev)))
for name in ('inherited-assets.json',):shutil.copy2(old/name,ev/name)
plan=V.read(h/'Input/plan.json');assert all(V.sha(h/'Input'/r)==d for r,d in plan['files'].items())
before=V.read(O/'protected-before.json');assert V.V.snapshot()==before
status=dict(task='MAIN218',host=str(h),evidence=str(ev),gpu=False,installed=False,pid=None)
def state(**kw):status.update(kw);V.write(ev/'status.json',status)
env=os.environ.copy();env.update(WAYFARER_ENGINEER218_FIXED='MAIN218',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(h/'HostProject.uproject'),'-run=pythonscript','-script='+str(h/'engineer_native.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
try:
    results=[]
    for phase in ('import','reload'):
        state(state=phase)
        with (ev/(phase+'.stdout.log')).open('xb') as out:
            p=subprocess.Popen(args+['-abslog='+str(h/(phase+'.log'))],cwd=h,env=env,stdout=out,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW);state(pid=p.pid)
            try:code=p.wait(360)
            except BaseException:p.kill();p.wait();raise
        state(pid=None,exitCode=code)
        for f in (h/(phase+'-result.json'),h/(phase+'.log')):
            if f.exists():shutil.copy2(f,ev/f.name)
        r=V.read(ev/(phase+'-result.json'));results.append(r);assert code==0 and r['completed'],r.get('error')
        print(phase+' passed='+str(r['passed']),flush=True)
    current={p.relative_to(h).as_posix():V.sha(p) for p in (h/'Content').rglob('*.uasset')}
    unchanged={p:d for p,d in V.read(ev/'inherited-assets.json').items() if not any(p.endswith(f'/SK_Engineer_LOD{i}.uasset') for i in range(3))}
    assert all(current[p]==d for p,d in unchanged.items()),'unexpected inherited asset write'
    V.write(ev/'assets.json',current);V.write(ev/'inherited-check.json',dict(passed=True,unchanged=unchanged));state(state='completed',passed=all(r['passed'] for r in results))
except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
finally:V.guard();same=V.V.snapshot()==before;state(productionUnchanged=same,artSourceUnchanged=True);assert same
