"""Two fixed native ramp diagnostic views, using the already built MAIN280 host."""
import sys,os,time,math,ctypes,subprocess,shutil,datetime
from verify import LAB,OUT,R,W,B,G,sha
sys.path.insert(0,str(LAB/'Tools/World280'))
import preview as P
HOST=P.HOST;P.OUT=OUT
ENGINE=P.ENGINE

def main():
    assert R(OUT/'status.json')['passed'] and R(OUT/'status.json')['inputsUnchanged']
    assert R(OUT/'independent-review.json')['passed']
    assert R(LAB/'Automation/Evidence/MiningTrial280-20261101/preview-build.json')['passed']
    src=HOST/'Plugins/Mining280Preview/Source/Mining280Preview'
    assert all(sha(src/n)==sha(LAB/'Tools/World280'/n) for n in ('Mining280Preview.h','Mining280Preview.cpp'))
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',"Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('UnrealEditor.exe','UnrealEditor-Cmd.exe','dotnet.exe')} | Select-Object -ExpandProperty CommandLine"],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert str(HOST).lower() not in q.stdout.decode(errors='replace').lower()
    if not P.gate():print('GPU deferred; no render launched',flush=True);return
    # Original MAIN280 plan and assets stay recoverable; only this transient diagnostic plan changes.
    plan=HOST/'Input280/preview-plan.json';old=plan.read_bytes();(OUT/'host-plan-before.json').write_bytes(old)
    eye=[38640.,44230.,3200.];look=[39410.,39730.,2300.];d=[b-a for a,b in zip(eye,look)]
    rot=[math.degrees(math.atan2(d[2],math.hypot(d[0],d[1]))),math.degrees(math.atan2(d[1],d[0])),0]
    shots=[dict(id='ramp-r2-'+mode,eyeCm=eye,rotation=rot,hfov=50,lod=0,mask=mode=='mask') for mode in ('pbr','mask')]
    W(plan,dict(task='MAIN280',reviewTask='MAIN281',shots=shots));W(OUT/'visual-plan.json',dict(task='MAIN281',shots=shots))
    e=OUT/('render-'+datetime.datetime.now().strftime('%H%M%S'));e.mkdir()
    before=B.snapshot();prior=set((HOST/'GPU280').glob('*/preview.json'));p=None;meter=G.GpuLoad();obs=[];state=dict(passed=False,pid=None,evidence=str(e),reusedNativeHost=True)
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    try:
        cmd=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(HOST/'HostProject.uproject'),'-run=Mining280Preview','-RenderOffScreen','-AllowCommandletRendering','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(e/'render.log')]
        env=os.environ.copy();env['WAYFARER_COMMANDLET']='1'
        with (e/'stdout.log').open('wb') as log:
            p=subprocess.Popen(cmd,cwd=HOST,env=env,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            state['pid']=p.pid;W(OUT/'visual-status.json',state);start=time.monotonic();busy=None;print('Ramp diagnostic',p.pid,flush=True)
            while p.poll() is None:
                assert time.monotonic()-start<600
                assert G.normal_token(G.W.HANDLE(int(p._handle))) and not G.windows(p.pid) and not G.endpoints(p.pid)
                ps=G.processes();G.require_no_authorization(ps,e/'authorization.json',p.pid)
                assert not G.player_activity(ps) and not (LAB/'Automation/stop-shipping-acceptance').exists()
                assert not any(n in ('wayfarer.exe','wayfarer-win64-shipping.exe','wayfarerlab-win64-shipping.exe','逐光.exe') for n in ps.values())
                s=meter.sample(p.pid);obs.append(s)
                if s['externalBusyPercent']>40:
                    if busy is None:busy=time.monotonic()
                    assert time.monotonic()-busy<15
                else:busy=None
                time.sleep(.5)
            assert p.returncode==0,p.returncode
        reports=set((HOST/'GPU280').glob('*/preview.json'))-prior;assert len(reports)==1
        for f in next(iter(reports)).parent.iterdir():shutil.copy2(f,e/f.name)
        report=R(e/'preview.json');assert len(report['images'])==2 and all(r['visiblePixels']>10000 for r in report['images'])
        assert all(len(r['actualMeshes'])==8 for r in report['images'])
        state.update(passed=True,windows=0,endpoints=0,ordinaryToken=True,fullGameAcceptance=False)
    except BaseException as ex:state['error']=str(ex);raise
    finally:
        if p and p.poll() is None:p.kill();p.wait()
        meter.close();plan.write_bytes(old)
        state.update(pid=None,productionUnchanged=B.snapshot()==before,hostPlanRestored=plan.read_bytes()==old)
        W(e/'gpu-observation.json',obs);W(OUT/'visual-status.json',state)

if __name__=='__main__':main()
