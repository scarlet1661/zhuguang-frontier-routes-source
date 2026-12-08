"""CPU-only Windows shader/texture build of the fixed isolated MAIN274 assets."""
from pathlib import Path
import sys,os,subprocess,time,datetime,json,ctypes,re
sys.dont_write_bytecode=True
from verify import LAB,OUT,PKG,P0,M,G
def main():
    assert len(sys.argv)==1 and G.normal_token(G.kernel.GetCurrentProcess())
    run=M.R(OUT/'native-run.json');assert run['passed'] and run['pid'] is None
    host=Path(run['host']);assert host.resolve().parent==(Path(os.environ['TEMP'])/'WayfarerRuntimeBuild').resolve()
    assert M.R(host/'mining274-marker.json')['task']=='MAIN274'
    assert all(M.sha(host/r)==h for r,h in M.R(Path(run['evidence'])/'assets.json').items())
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S');e=OUT/('cook-'+stamp);e.mkdir()
    cfg=host/'Config/DefaultEngine.ini';shutil_copy=cfg.read_bytes();(e/'DefaultEngine-before.ini').write_bytes(shutil_copy)
    cfg.write_text(shutil_copy.decode('utf-8')+'\n[DevOptions.Shaders]\nNumUnusedShaderCompilingThreads='+str(max(1,(os.cpu_count() or 4)-2))+'\nNumUnusedShaderCompilingThreadsDuringGame='+str(max(1,(os.cpu_count() or 4)-2))+'\nShaderCompilerCoreCountThreshold=9999\nWorkerProcessPriority=-1\n','utf-8')
    (host/'Config/DefaultGame.ini').write_text('[/Script/UnrealEd.ProjectPackagingSettings]\nbUseZenStore=False\nIncludeCrashReporter=False\nbShareMaterialShaderCode=False\n','utf-8')
    state=dict(task='MAIN274',host=str(host),evidence=str(e),state='running',gpu=False,pid=None,passed=False,installed=False)
    def put():M.W(OUT/'cook-run.json',state);M.W(e/'status.json',state)
    cmd=['C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe',str(host/'HostProject.uproject'),'-run=Cook','-TargetPlatform=Windows','-CookDir='+str(host/'Content/Mining274'),'-NoZenStore','-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-unversioned','-nop4']
    put();ctypes.windll.kernel32.SetErrorMode(0x8003)
    try:
        with (e/'cook.log').open('wb') as log:
            proc=subprocess.Popen(cmd,cwd=host,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            state.update(pid=proc.pid);put();start=time.monotonic();samples=0
            try:
                while proc.poll() is None:
                    assert time.monotonic()-start<900,'CPU cook timeout'
                    assert G.normal_token(G.W.HANDLE(int(proc._handle))) and G.windows(proc.pid)==0
                    ep=G.endpoints(proc.pid)
                    if ep:state['unexpectedEndpoints']=ep;raise RuntimeError('Unexpected endpoints; owned cook stopped')
                    G.require_no_authorization(G.processes(),e/'authorization.json',proc.pid)
                    samples+=1;time.sleep(.5)
            except BaseException:proc.kill();proc.wait();raise
        state.update(exitCode=proc.returncode,safetySamples=samples,nativeWindows=0,networkEndpoints=0)
        assert proc.returncode==0,'CPU cook failed'
        logs=(e/'cook.log').read_text('utf-8',errors='replace')
        errors=[s for s in logs.splitlines() if ('LogShaderCompilers: Error' in s or 'Failed to compile Material' in s or 'Error:' in s)]
        assert not errors,errors[-15:]
        rows=[]
        for setname in ('Regolith','Rock'):
            for suffix in ('BC','N','ORM'):
                name='T_W03_'+setname+'_'+suffix
                files=list((host/'Saved/Cooked/Windows').rglob(name+'.uasset'));assert len(files)==1,(name,files)
                raw=files[0].read_bytes();expected='PF_BC5' if suffix=='N' else 'PF_DXT1'
                formats=[f for f in ('PF_BC5','PF_DXT1','PF_DXT5','PF_B8G8R8A8','PF_BC7') if f.encode() in raw]
                assert formats==[expected],(name,formats)
                rows.append(dict(name=name,format=expected,cooked=str(files[0]),sha256=M.sha(files[0])))
        state.update(state='completed',passed=True,textures=rows,shaderErrors=[],estimatedAllMipsMiB=21.333389282226562,estimatedNotResidentMeasurement=True)
    except BaseException as ex:state.update(state='failed',error=str(ex));raise
    finally:
        cfg.write_bytes(shutil_copy)
        state.update(pid=None,packageUnchanged=all(M.sha(PKG/p)==h for p,h in M.R(OUT/'package-before.json').items()),p0Unchanged=all(M.sha(P0/p)==h for p,h in M.R(OUT/'p0-before.json').items()));put()
    print(json.dumps(state,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
