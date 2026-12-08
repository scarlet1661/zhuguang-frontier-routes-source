"""Fixed r2 read-only compressed pose and Blender source evaluation, CPU only."""
from pathlib import Path
import importlib,os,ctypes,subprocess,shutil,json
V=importlib.import_module('Verify-EngineerCharacter216');V.guard()
assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
p=V.read(V.OUT/'native-run.json');host=Path(p['host']);ev=Path(p['evidence'])
assert host==Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/engineer216-20261028-163243-8c4d12'
assert V.read(ev/'status.json')['passed'] and V.read(ev/'status.json')['productionUnchanged']
assert not (V.OUT/'probe-status.json').exists()
before=V.snapshot();V.write(V.OUT/'probe-protected-before.json',before)
status=dict(task='MAIN216',state='preparing',gpu=False,personalSaveAccessed=False,pid=None)
def state(**kw):status.update(kw);V.write(V.OUT/'probe-status.json',status)
def run(args,log):
    env=os.environ.copy();env.update(WAYFARER_ENGINEER216_FIXED='MAIN216',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for key in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(key,None)
    with log.open('wb') as f:
        proc=subprocess.Popen([str(x) for x in args],cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False);state(pid=proc.pid)
        try:code=proc.wait(360)
        except BaseException:proc.kill();proc.wait();raise
    state(pid=None);assert code==0,(log,code)
try:
    script=host/'pose-probe.py';shutil.copy2(V.LAB/'Tools/Engineer216-pose-probe.py',script)
    state(state='compressed-pose')
    run(['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',host/'HostProject.uproject','-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(host/'pose.log')],ev/'pose.stdout.log')
    shutil.copy2(host/'pose-probe.json',ev/'pose-probe.json');assert V.read(ev/'pose-probe.json')['completed']
    print('Compressed native poses collected',flush=True)
    state(state='source-probe')
    run(['C:/Program Files/Blender Foundation/Blender 5.2/blender.exe','--background',V.ART/'source/Engineer_source.blend','--python-exit-code','1','--python',V.LAB/'Tools/Engineer216-blender-probe.py'],V.OUT/'blender-source-probe.log')
    assert V.read(V.OUT/'blender-source-probe.json')['clips']
    state(state='completed',passed=True)
except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
finally:
    V.guard();after=V.snapshot();V.write(V.OUT/'probe-protected-after.json',after);state(productionUnchanged=before==after,artSourceUnchanged=True);assert before==after
