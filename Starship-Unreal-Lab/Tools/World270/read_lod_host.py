"""Run the fixed CPU-only readback against the retained material host."""
import os,sys,shutil,subprocess,time
from pathlib import Path
sys.dont_write_bytecode=True
from verify import OUT,PREVIOUS,ENGINE,read,write,sha,guard
import ctypes
assert not ctypes.windll.shell32.IsUserAnAdmin()
ctypes.windll.kernel32.SetErrorMode(0x8003)
review=read(PREVIOUS/"review.json");host=Path(review["native"]["readyAssetHost"])
assert host.parent==Path(os.environ["TEMP"])/"WayfarerRuntimeBuild" and read(host/"world269-marker.json")["task"]=="MAIN269"
reader=Path(__file__).with_name("read_lod.py");inspect=host/"read_lod270.py"
shutil.copy2(reader,inspect);assert sha(reader)==sha(inspect)
env=os.environ.copy();env.update(WAYFARER_COMMANDLET="1",WAYFARER_WORLD270_READ="1",PYTHONDONTWRITEBYTECODE="1")
args=[str(ENGINE/"Binaries/Win64/UnrealEditor-Cmd.exe"),str(host/"HostProject.uproject"),"-run=pythonscript","-script="+str(inspect),
      "-nullrhi","-unattended","-nosplash","-nosound","-NoAudio","-NoLoadingScreen","-NoCrashDialog","-notraceserver","-notracethreading",
      "-traceautostart=0","-DDC=InstalledNoZenLocalFallback","-DDC-ForceMemoryCache","-stdout","-FullStdOutLogOutput",
      "-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities"]
with (OUT/f"lod-editor-{time.strftime('%H%M%S')}.log").open("wb") as log:
    p=subprocess.Popen(args,cwd=host,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    start=time.monotonic()
    try:
        while p.poll() is None:
            assert guard.windows(p.pid)==0 and not guard.endpoints(p.pid) and guard.normal_token(guard.W.HANDLE(int(p._handle)))
            guard.require_no_authorization(guard.processes(),OUT/"lod-reader-authorization.json",p.pid)
            assert time.monotonic()-start<150
            time.sleep(.25)
        assert p.returncode==0
    finally:
        if p.poll() is None:p.kill();p.wait()
rows=read(host/"screen-read270.json");assert len(rows)==38
write(OUT/"lod-editor.json",rows)
print(rows[0],next(r for r in rows if r["name"]=="SM_W02_Relay_DishA"))
