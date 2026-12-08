"""Fixed isolated MAIN237 material generation and independent reopen; no GPU."""
from pathlib import Path
import importlib,os,ctypes,datetime,json,shutil,subprocess,uuid
V=importlib.import_module('Verify-FlightVisuals237');E=V.O
def main():
    V.guard();assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    prior=V.read(E/'native-run.json');host=Path(prior['host']);old=V.read(Path(prior['evidence'])/'status.json')
    assert old['state']=='completed' and old['passed'] and old['productionUnchanged'] and old['pid'] is None
    assert host==Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/20261030-100928-58449d1d'
    before=V.V.snapshot();ev=E/('materials-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'));ev.mkdir()
    V.write(ev/'protected-before.json',before)
    if (host/'Content/Flight237/Materials').exists():shutil.copytree(host/'Content/Flight237/Materials',ev/'previous-materials')
    script=host/'flight237_materials.py';shutil.copy2(V.L/'Tools/FlightVisuals237-materials.py',script)
    V.write(ev/'script-identity.json',dict(sha256=V.sha(script)))
    state=dict(task='MAIN237-materials',host=str(host),evidence=str(ev),pid=None,gpu=False,installed=False)
    def status(**kw):state.update(kw);V.write(ev/'status.json',state)
    env=os.environ.copy();env.update(WAYFARER_FLIGHT237_FIXED='MAIN237',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    args=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(script),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    try:
        for phase in ('materials','material-reload'):
            env['WAYFARER_FLIGHT237_PHASE']=phase;status(state=phase)
            with (ev/(phase+'.stdout.log')).open('wb') as out:
                proc=subprocess.Popen(args+['-abslog='+str(ev/(phase+'.log'))],cwd=host,env=env,stdout=out,stderr=subprocess.STDOUT,shell=False,creationflags=subprocess.CREATE_NO_WINDOW);status(pid=proc.pid)
                try:code=proc.wait(360)
                except BaseException:proc.kill();proc.wait();raise
            status(pid=None);result=host/(phase+'-result.json');shutil.copy2(result,ev/result.name);r=V.read(result)
            print(phase,r.get('passed'),r.get('error'),flush=True);assert code==0 and r['passed'],r
        assets={p.relative_to(host).as_posix():V.sha(p) for p in (host/'Content/Flight237').rglob('*.uasset')};V.write(ev/'assets.json',assets)
        V.write(E/'materials-run.json',dict(host=str(host),evidence=str(ev)));status(state='completed',passed=True)
    except BaseException as ex:status(state='failed',passed=False,error=str(ex));raise
    finally:V.guard();same=V.V.snapshot()==before;status(productionUnchanged=same,artSourceUnchanged=True);assert same
if __name__=='__main__':main()
