"""Read-only Blender corroboration and same-importer r2 warning control."""
from pathlib import Path
import importlib,os,ctypes,subprocess,shutil,datetime,uuid,re,sys
V=importlib.import_module('Verify-Engineer218');V.guard();O=V.O;L=V.L
assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
before=V.V.snapshot();assert before==V.read(O/'protected-before.json')
def run(args,log,cwd,env=None):
    with log.open('xb') as f:
        p=subprocess.Popen([str(a) for a in args],cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW)
        V.write(O/'probe-running.json',dict(pid=p.pid,log=str(log)))
        try:code=p.wait(360)
        except BaseException:p.kill();p.wait();raise
    V.write(O/'probe-running.json',dict(pid=None,exitCode=code,log=str(log)));assert code==0,(code,str(log))
def source():
    assert not (O/'blender-source-probe.json').exists()
    for source,name in [('Engineer216-blender-probe.py','Engineer218-blender-probe.py'),('Engineer216-back-source.py','Engineer218-back-source.py')]:
        code=(L/'Tools'/source).read_text('utf-8').replace('EngineerCharacterR2-20261028','EngineerCharacterR3-20261028').replace('staging-p1-r2/','staging-p1-r3/').replace('MAIN216','MAIN218')
        script=L/'Tools'/name;assert not script.exists();script.write_text(code,encoding='utf-8')
        run(['C:/Program Files/Blender Foundation/Blender 5.2/blender.exe','--background',V.A/'source/Engineer_source.blend','--python-exit-code','1','--python',script],O/(name+'.log'),L)
    source_result()
def source_result():
    r=V.read(O/'blender-source-probe.json');assert abs(r['sceneUnitScale']-.01)<1e-8 and len(r['clips'])==9
    assert all(i['relative'] and i['exists'] for i in r['images'])
    assert all(c['radiusCm']<=30 and c['loopMaxCm']<.01 for c in r['clips'])
    V.write(O/'source-corroboration.json',dict(passed=True,clips=9,relativeTextures=True,readOnly=True,gpu=False))
def warning_control():
    actual=V.read(O/'native-run.json');native=Path(actual['host']);ev=Path(actual['evidence']);assert V.read(ev/'status.json')['passed']
    h=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild'/('engineer218-control-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6]);h.mkdir();(h/'Input').mkdir();out=O/'warning-control';out.mkdir()
    old=V.read(V.OLDOUT/'native-run.json');oldhost=Path(old['host']);assets=V.read(ev/'inherited-assets.json')
    for rel,d in assets.items():
        assert V.sha(oldhost/rel)==d;dst=h/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(oldhost/rel,dst)
    for f in ['HostProject.uproject','engineer218-marker.json','engineer_native.py']:shutil.copy2(native/f,h/f)
    V.write(h/'engineer218-marker.json',dict(task='MAIN218',role='r2-same-importer-control',sourceManifest='98739bfbe7c6e3485c3604f408bf32494345d956b2b52adcd98ba91b8694ea4f'))
    shutil.copytree(native/'Config',h/'Config');plan=V.read(native/'Input/plan.json')
    for name in plan['files']:shutil.copy2(V.OLD/'fbx'/name,h/'Input'/name);plan['files'][name]=V.sha(h/'Input'/name)
    V.write(h/'Input/plan.json',plan)
    env=os.environ.copy();env.update(WAYFARER_ENGINEER218_FIXED='MAIN218',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
    try:
        run(['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',h/'HostProject.uproject','-run=pythonscript','-script='+str(h/'engineer_native.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(h/'import.log')],out/'stdout.log',h,env)
        shutil.copy2(h/'import.log',out/'import.log');shutil.copy2(h/'import-result.json',out/'import-result.json')
        assert V.read(out/'import-result.json')['passed']
        def warnings(p):
            lines=[]
            for line in p.read_text('utf-8',errors='replace').splitlines():
                if 'Warning:' not in line or not ('LogFbx' in line or 'LogInterchange' in line):continue
                s=re.sub(r'^.*?Log(?:Init: Display: Log)?','Log',line)
                s=re.sub(r'C:/[^\]]+/Input/','<INPUT>/',s);lines.append(s)
            return sorted(set(lines))
        rw=warnings(ev/'import.log');cw=warnings(out/'import.log')
        report=dict(passed=rw==cw,r3=rw,r2SameReimportRoute=cw,added=sorted(set(rw)-set(cw)),removed=sorted(set(cw)-set(rw)),note='Existing-mesh reimport selects Interchange; original r2 fresh import used legacy FBX. Same-route r2 control separates importer warnings from asset changes.')
        V.write(O/'warning-review.json',report);assert report['passed'],report
        V.write(out/'status.json',dict(task='MAIN218',host=str(h),state='completed',passed=True,pid=None,productionUnchanged=V.V.snapshot()==before))
    except BaseException as ex:
        V.write(out/'status.json',dict(task='MAIN218',host=str(h),state='failed',passed=False,error=str(ex),pid=None,productionUnchanged=V.V.snapshot()==before));raise
try:
    assert sys.argv[1:] in (['source'],['source-result'],['warning-control'])
    {'source':source,'source-result':source_result,'warning-control':warning_control}[sys.argv[1]]()
finally:V.guard();assert V.V.snapshot()==before
