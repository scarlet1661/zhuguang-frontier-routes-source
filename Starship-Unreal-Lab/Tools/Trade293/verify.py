"""Replay the collected-parts campaign in a disposable UE host; capture Slate when idle."""
import ctypes, datetime, importlib.util, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'World279'))
import native as runner
from shipping import LAB,E,SOURCE,base,read,write,sha,guard
sys.path.insert(0,str(HERE.parent))
from Workflow.resource_budget import reserve
OUT=E/'Trade293-20261101'
INPUT=E/'Flight291-20261101/native/182552/flight291-native.json'

def write_if_changed(path,data):
    if path.is_file() and path.read_bytes()==data:
        return False
    path.write_bytes(data)
    return True

def restore_binary(source,destination):
    # Windows can retain an image section briefly after the child has exited.
    # Retry only sharing/image-section errors; do not mask permissions or I/O errors.
    deadline=time.monotonic()+15
    while True:
        try:
            shutil.copy2(source,destination)
            return
        except OSError as exc:
            if getattr(exc,'winerror',None) not in (32,1224) or time.monotonic()>=deadline:
                raise
            time.sleep(.25)

def one(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

def picture(args,host,env,out):
    spec=importlib.util.spec_from_file_location('gate293',HERE.parent/'World272/render.py')
    gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
    try:gate.low_load(out)
    except RuntimeError as exc:return {'captured':False,'reason':str(exc)}
    reader=guard.GpuLoad()
    flags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS
    with (out/'slate.log').open('wb') as log:
        proc=subprocess.Popen(args,cwd=host,env=env,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,creationflags=flags)
        started=time.monotonic();busy=None
        try:
            while proc.poll() is None:
                assert guard.normal_token(guard.W.HANDLE(int(proc._handle))) and not guard.windows(proc.pid) and not guard.endpoints(proc.pid)
                snap=guard.processes();guard.require_no_authorization(snap,out/'authorization-slate.json',proc.pid)
                if guard.player_activity(snap,proc.pid) or (LAB/'Automation/stop-shipping-acceptance').exists():return {'captured':False,'reason':'player active or hold requested'}
                busy=(busy or time.monotonic()) if reader.sample(proc.pid)['externalBusyPercent']>40 else None
                if busy and time.monotonic()-busy>10:return {'captured':False,'reason':'external GPU busy'}
                if time.monotonic()-started>150:return {'captured':False,'reason':'viewport capture timeout'}
                time.sleep(.6)
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
            reader.close()
    image=out/'trade-1080.png'
    return {'captured':proc.returncode==0 and image.is_file(),'exitCode':proc.returncode,'image':str(image),'type':'actual Unreal Slate rendered offscreen, no 3D backdrop'}

def main(*,suite=None):
    h=runner.HOST;runner.idle(h)
    input_file=getattr(suite,'INPUT',INPUT)
    input_sha=getattr(suite,'INPUT_SHA','c0d90772973970bc91c4295c465cc0f654269c49eec0c6143d59df71603ffb59')
    assert sha(input_file)==input_sha
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    evidence=suite.OUT if suite else OUT
    out=evidence/datetime.datetime.now().strftime('%H%M%S-%f');out.mkdir(parents=True)
    module=h/SOURCE/'WayfarerRuntime';priv=module/'Private'
    game=LAB/SOURCE/'WayfarerRuntime'
    edits={module/k:(game/k).read_bytes() for k in ['Public/WayfarerTradeRoutes.h','Private/WayfarerTradeRoutes.cpp','Private/WayfarerClientHUD.cpp']}
    if suite:
        edits.update({module/k:(game/k).read_bytes() for k in suite.SOURCES})
        if hasattr(suite,'prepare_isolated_sources'):
            suite.prepare_isolated_sources(module,edits)
    cmd=priv/'WayfarerFlight275AuditCommandlet.cpp';hud=priv/'WayfarerClientHUD.cpp'
    assert sha(cmd)==sha(HERE.parent/'Flight275'/cmd.name)
    command=cmd.read_text('utf-8-sig').split('    auto Plan=WFTransit::Plan',1)[0]
    command=one(command,'!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))','(!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))&&!FParse::Param(FCommandLine::Get(),TEXT("WF293Slate")))')
    command=one(command,'TEXT("Automation/Verification/save_flight275_")','TEXT("Automation/Verification/save_trade293_")')
    command+='''
    extern Map RunOutlets293(AWayfarerGameRuntime&,bool);
    auto Out=RunOutlets293(*R,FParse::Param(FCommandLine::Get(),TEXT("WF293Slate")));
    if(!Out) return 7;
    Set(Out,"passStartup",Passed);
    FFileHelper::SaveStringToFile(Json(Out),*FPlatformMisc::GetEnvironmentVariable(TEXT("WF293_REPORT")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    R->Game.Reset();R->Save.Reset();P->Runtime=nullptr;
    return Passed&&B(Out,"passed")?0:6;
}
'''
    if suite and hasattr(suite,'prepare_command'):
        command=suite.prepare_command(command)
    edits[cmd]=command.encode()
    inc=['WayfarerCargoPresentation.h','AssetCompilingManager.h','ContentStreaming.h','Misc/FileHelper.h','Misc/ScopeExit.h','Null/NullApplication.h','ImageUtils.h','RenderingThread.h',
         'Slate/WidgetRenderer.h','Engine/TextureRenderTarget2D.h','Modules/ModuleManager.h']
    for type_ in ('SlateNullRenderer','SlateRHIRenderer'):
        inc.append((base.ENGINE/f'Source/Runtime/{type_}/Public/Interfaces/I{type_}Module.h').as_posix())
    text=''.join('#include "'+i+'"\n' for i in inc)+edits[hud].decode('utf-8-sig').replace('\r\n','\n')
    widget=getattr(suite,'WIDGET',(suite.HERE if suite else HERE)/'widget.inl')
    text=one(text,'    void PartsOutlets(', widget.read_text('utf8')+'\n    void PartsOutlets(')
    text=one(text,'if(WFPackageAudit::Requested()){AuditButtons.Add(Text,Widget);','if(IsRunningCommandlet()||WFPackageAudit::Requested()){AuditButtons.Add(Text,Widget);')
    text=one(text,'if(WFPackageAudit::Requested())AuditButtons.Add(TEXT("trade:")+Good','if(IsRunningCommandlet()||WFPackageAudit::Requested())AuditButtons.Add(TEXT("trade:")+Good')
    sales=(HERE/'sales.inl').read_text('utf8')
    if suite:text,sales=suite.instrument(text,sales)
    # UBT checks the matching header even for the instrumented translation unit.
    matching_header='#include "WayfarerClientHUD.h"\n'
    text=matching_header+one(text,matching_header,'')
    edits[hud]=(text+'\n'+sales).encode()
    original={p:p.read_bytes() if p.exists() else None for p in edits}
    binary=h/'Plugins/WayfarerRuntime/Binaries/Win64'
    files=[p for p in [*binary.glob('UnrealEditor*'),h/'Binaries/Win64/UnrealEditor.target'] if p.is_file()]
    assert len(files)>=3
    project=str(h/'HostProject.uproject')
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_FLIGHT275_FIXED='MAIN275',WF293_INPUT=str(input_file),WF293_REPORT=str(out/'native.json'),DOTNET_CLI_TELEMETRY_OPTOUT='1')
    build=[str(base.ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(base.ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),
           'UnrealEditor','Win64','Development','-Project='+project,'-NoHotReload','-NoUBA','-NoXGE','-MaxParallelActions=3','-log='+str(out/'build-details.log')]
    cmdline=[str(base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),project,'-run=WayfarerFlight275Audit']
    # Keep the recovery copy if restoring fails, instead of deleting it while
    # unwinding a failed acceptance run.
    tmp=tempfile.mkdtemp(prefix='wf293-restore-')
    restored=False
    try:
        for p in files:shutil.copy2(p,Path(tmp)/p.name)
        try:
            with reserve('build',timeout=getattr(suite,'BUILD_WAIT',35),three_action_compile=True):
                for p,data in edits.items():write_if_changed(p,data)
                assert runner.hidden(build,h,env,'compile',out)==0,out
            assert runner.hidden(cmdline+runner.FLAGS,h,env,'run',out)==0,out
            r=read(out/'native.json');assert r['passed'] and r['passStartup'] and r['readOnlyProjection']
            result=dict(native=str(out/'native.json'),inputSHA=sha(input_file),sales=r['receipts'],passed=True,picture={'captured':False,'state':'pending'})
            if suite and hasattr(suite,'validate_native'):
                result.update(suite.validate_native(r))
            params=[s for s in runner.FLAGS if s!='-nullrhi']+['-AllowCommandletRendering','-RenderOffScreen','-WF293Slate','-NoSplash','-NoScreenMessages']
            view=(picture(cmdline+params,h,dict(env,WF293_PICTURE=str(out/'trade-1080.png'),WF293_REPORT=str(out/'slate.json')),out)
                  if getattr(suite,'CAPTURE',True) else {'captured':False,'reason':getattr(suite,'CAPTURE_REASON','CPU-only negative control')})
        finally:
            for p,b in original.items():
                if b is not None:write_if_changed(p,b)
                elif p.exists():p.unlink()
            for p in files:restore_binary(Path(tmp)/p.name,p)
            assert all((p.read_bytes()==b if b is not None else not p.exists()) for p,b in original.items()) and all(sha(p)==sha(Path(tmp)/p.name) for p in files)
            restored=True
    finally:
        write(out/'host-recovery.json',dict(restored=restored,backup=str(tmp),retained=not restored,
            files={str(p):sha(Path(tmp)/p.name) for p in files if (Path(tmp)/p.name).is_file()}))
        if restored:
            # Only the exact temporary backup files created above may be removed.
            backup=Path(tmp).resolve();temp_root=Path(tempfile.gettempdir()).resolve()
            assert backup.parent==temp_root and backup.name.startswith('wf293-restore-')
            assert {p.name for p in backup.iterdir()}=={p.name for p in files}
            for p in files:(backup/p.name).unlink()
            backup.rmdir()
    result.update(picture=view,hostRestored=True);write(evidence/'verified.json',result)
    print(result,flush=True)
if __name__=='__main__':
    # The historical entry still runs all three settled routes, with today's
    # widgets and separate evidence so the accepted MAIN293 receipt stays intact.
    from UI295.verify import main as current_suite
    current_suite()
