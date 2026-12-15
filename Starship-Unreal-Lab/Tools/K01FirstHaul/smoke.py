"""Check the portable entry and launch its Shipping target with isolated offscreen arguments."""
from edition import *
from rig import guard,BLOCK,Owned,reserve,acceptance_session
import time,ctypes
sys.path.insert(0,str(LAB/'Tools'))
from gpu_load import GpuLoad

def route(DST=DST):
    # Call Prepare on the delivered EXE itself. No shell or graphical session needed.
    check = r"""using System;
using System.Text;
using System.Diagnostics;
using System.Reflection;
class Probe {
    public static void Main(string[] args) {
        var entry = Assembly.LoadFile(args[0]).GetType("Departure").GetMethod("Prepare");
        var req = (ProcessStartInfo)entry.Invoke(null, new object[]{args[1]});
        Console.OutputEncoding = new UTF8Encoding(false);
        Console.WriteLine(req.FileName);
        Console.WriteLine(req.WorkingDirectory);
        Console.WriteLine(req.Arguments);
        Console.WriteLine(req.UseShellExecute ? "yes" : "no");
    }
}"""
    with TemporaryDirectory(dir=OUT, prefix='verify-entry-') as wd:
        src=Path(wd)/'Probe.cs'
        exe=src.with_suffix('.exe')
        src.write_text(check,encoding='utf8')
        subprocess.run([str(CSC),'/nologo','/target:exe','/platform:x64','/codepage:65001',
            '/out:'+str(exe),str(src)],creationflags=subprocess.CREATE_NO_WINDOW,check=True)
        binary,folder,args,shell=subprocess.check_output([str(exe),str(DST/APP),str(DST)],
            creationflags=subprocess.CREATE_NO_WINDOW).decode('utf-8-sig').splitlines()
        result=dict(FileName=binary,WorkingDirectory=folder,Arguments=args,UseShellExecute=shell!='no')
    assert Path(result['FileName'])==DST/'Windows'/EXE
    assert Path(result['WorkingDirectory'])==DST/'Windows' and not result['UseShellExecute']
    assert result['Arguments']=='-NoEpicPortal -notraceserver -UserDir="'+str(DST/'PlayerData')+'" -WayfarerDesktopProfile'
    return result

def smoke(v,test):
    if not __debug__ or BLOCK.exists() or not guard.normal_token(guard.kernel.GetCurrentProcess()):
        raise RuntimeError("Require normal isolated user")
    rec=validate(v,test)
    assert rec['launcherSource']==digest(HERE/'Departure.cs')
    DST=destination(v)
    launch=route(DST)
    assert not (DST/'PlayerData').exists()
    with acceptance_session(),reserve('cook'),TemporaryDirectory(dir=OUT,prefix='portable ') as space:
        temp=Path(space)
        # Do not allow any generated file in the player's installation.
        root=temp/'Windows'
        for entry in rec['files']:
            if not entry.startswith('Windows/'):continue
            f=temp/entry
            f.parent.mkdir(parents=True,exist_ok=True)
            if entry.startswith(('Windows/Engine/','Windows/WayfarerCandidate/Content/')):os.link(DST/entry,f)
            else:shutil.copyfile(DST/entry,f)
        profile=temp/'PlayerData'
        profile.mkdir()
        args=launch['Arguments'].replace(str(DST/'PlayerData'),str(profile))
        command='"'+str(root/EXE)+'" '+args+' -RenderOffScreen -windowed -ForceRes -ResX=1920 -ResY=1080 -unattended -nosplash -NoCrashDialog -nosound'
        count=0
        readings=[]
        start=time.monotonic()
        proc=subprocess.Popen(command,cwd=root,creationflags=subprocess.CREATE_NO_WINDOW,
                    stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        mine=Owned(proc.pid)
        gpu=None
        try:
            # A fresh stock boot need not write GameUserSettings until settings are
            # applied. Check the active game's per-PID render work after startup.
            gpu=GpuLoad()
            while True:
                if BLOCK.exists() or time.monotonic()-start>85:raise RuntimeError('Timeout/stop')
                if proc.poll() is not None:raise RuntimeError('Exited on boot '+str(proc.returncode))
                guard.processes();mine.discover(guard._last_process_metadata)
                for pid,(h,birth) in mine.active().items():
                    if guard.windows(pid) or not guard.normal_token(h):raise RuntimeError('Visible or elevated')
                count+=1
                elapsed=time.monotonic()-start
                if elapsed>9:
                    readings.append((round(elapsed,2),gpu.sample(proc.pid)['ownedBusyPercent']))
                if elapsed>=20 and len(readings)>=9 and sum(v>0 for t,v in readings[-9:])>=7:break
                time.sleep(.33)
            products={p.relative_to(profile).as_posix():p.stat().st_size for p in profile.rglob('*') if p.is_file()}
            assert list((profile/'Saved/Config/CrashReportClient').glob('*/CrashReportClient.ini'))
            assert not list((profile/'Saved/Crashes').glob('**/*.dmp'))
            assert not (root/'WayfarerCandidate/PlayerData').exists()
            assert not list(root.rglob('campaign-unreal*.json'))
        finally:
            if gpu is not None:gpu.close()
            mine.stop();mine.close()
            proc.wait(timeout=15)
        assert not (DST/'PlayerData').exists()
        verify(DST,rec['files'])
        result=dict(tag=v,entry=launch,hashesBeforeAfter=len(rec['files']),validatedAgainst=test,
            normalWindowChecks=count,pid=proc.pid,runtimeSeconds=time.monotonic()-start,files=products,
            own3DPercent=readings,
            check='Shipping startup only. UserDir engine config and sustained per-PID GPU work after loading. Stopped by owner, not a natural exit.',exit=proc.returncode)
        store(OUT/(v+'-play')/'startup.json',result)
        print('Opened isolated non-observer target',count,'checks',len(products),'files')
if __name__=='__main__':smoke(clean_name(sys.argv[1]),sys.argv[2])
