"""Run one fixed NullRHI correction in the ended MAIN250 candidate."""
from pathlib import Path
import sys,os,ctypes,subprocess,shutil,json,importlib.util,datetime
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1];OUT=LAB/'Automation/Evidence/Turret250-20261030'
s=importlib.util.spec_from_file_location('v248',LAB/'Tools/Verify-Turret248.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
p=M.R(OUT/'gpu-run.json');assert p['pid'] is None;host=Path(p['host']);assert host.parent==Path(os.environ['TEMP'])/'WayfarerRuntimeBuild';assert M.R(host/'turret250-marker.json')['task']=='MAIN250'
ev=OUT/('decal-fix-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'));ev.mkdir();before=M.snap();asset=host/'Content/Turret250/Materials/M_Hazard250.uasset';shutil.copy2(asset,ev/'M_Hazard250.before.uasset');shutil.copy2(LAB/'Tools/Turret250-decal-fix.py',host/'Turret250-decal-fix.py')
env=os.environ.copy();env.update(WAYFARER_COMMANDLET='1',WAYFARER_TURRET250_FIXED='MAIN250',PYTHONDONTWRITEBYTECODE='1')
cmd=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(host/'Turret250-decal-fix.py'),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
with (ev/'run.log').open('wb') as f:
    r=subprocess.run(cmd,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,timeout=180)
assert r.returncode==0
shutil.copy2(host/'decal-fix-result.json',ev/'result.json');assert M.R(ev/'result.json')['passed'];M.W(ev/'status.json',dict(passed=True,productionUnchanged=M.snap()==before,beforeSHA=M.sha(ev/'M_Hazard250.before.uasset'),afterSHA=M.sha(asset)))
print(str(ev))
