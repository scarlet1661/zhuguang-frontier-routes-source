"""Create and reopen the star material without using the GPU or launching Play."""
import ctypes, os, shutil, subprocess, sys, time
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"World278"))
from shipping import base,E,read,write,sha,guard
OUT=E/"World279-20261101"
HOST=Path(os.environ["TEMP"])/"WayfarerRuntimeBuild/20261029-200714-340daa6c"
FLAGS=["-nullrhi","-unattended","-nosplash","-nosound","-NoAudio","-NoLoadingScreen","-NoCrashDialog","-notraceserver","-notracethreading","-traceautostart=0","-DDC=InstalledNoZenLocalFallback","-DDC-ForceMemoryCache","-stdout","-FullStdOutLogOutput","-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities"]
def idle(host):
    q="Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('UnrealEditor.exe','UnrealEditor-Cmd.exe','dotnet.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object -ExpandProperty CommandLine"
    r=subprocess.run(["powershell","-NoProfile","-NonInteractive","-Command",q],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert str(host).lower() not in r.stdout.decode(errors="replace").lower(),"Isolated host in use"

def hidden(args,host,env,label,output):
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    output.mkdir(exist_ok=True,parents=True)
    with (output/(label+".log")).open("wb") as log:
        p=subprocess.Popen(args,cwd=host,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        started=time.monotonic();samples=0
        try:
            while p.poll() is None:
                assert time.monotonic()-started<900 and guard.normal_token(guard.W.HANDLE(int(p._handle)))
                assert not guard.windows(p.pid) and not guard.endpoints(p.pid),"Unexpected native window or endpoint"
                guard.require_no_authorization(guard.processes(),output/"authorization.json",p.pid)
                samples+=1;time.sleep(.5)
        finally:
            if p.poll() is None:p.kill();p.wait()
    write(output/(label+"-safety.json"),dict(exitCode=p.returncode,samples=samples,windows=0,endpoints=0))
    return p.returncode

def main():
    idle(HOST)
    tex="Content/World261/R9aa674b2/Textures/T_W01_StarField_equirect.uasset"
    assert sha(HOST/tex)==read(E/"World261-20261031/acceptance-summary.json")["native"]["assets"][tex]
    work=HOST/"Input279";work.mkdir(exist_ok=True)
    for name in ("material.py","Stars.hlsl"):shutil.copy2(HERE/name,work/name)
    args=[str(base.ENGINE/"Binaries/Win64/UnrealEditor-Cmd.exe"),str(HOST/"HostProject.uproject"),"-run=pythonscript","-script="+str(work/"material.py"),*FLAGS]
    env=os.environ.copy();env.update(WAYFARER_STARS_FIXED="MAIN279",WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
    asset="Content/World279/Materials/M_InertialStars.uasset"
    phases=("create","reload") if not (HOST/asset).exists() else ("reload",)
    if phases==("reload",):assert sha(HOST/asset)=="a4f14316c8e931c2a97eaf9a914dcae3640a11c0dbd9e3fe196f0478c274d172"
    for phase in phases:
        if phase=="create" and (work/"create.json").exists() and read(work/"create.json")["passed"]:
            assert (HOST/"Content/World279/Materials/M_InertialStars.uasset").is_file();continue
        env["WAYFARER_STARS_PHASE"]=phase
        code=hidden(args,HOST,env,phase,OUT/"native")
        result=work/(phase+".json")
        if result.exists():shutil.copy2(result,OUT/"native"/result.name)
        assert code==0 and result.exists() and read(result)["passed"],str(result)
    write(OUT/"native-assets.json",{tex:sha(HOST/tex),asset:sha(HOST/asset)})
    print("Star material created and reopened.",flush=True)
if __name__=="__main__":main()
