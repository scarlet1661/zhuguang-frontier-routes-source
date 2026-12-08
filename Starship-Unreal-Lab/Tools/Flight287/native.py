"""Measure both docking controllers inside the isolated actual-map NullRHI harness."""
import datetime, importlib.util, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'World279'))
spec=importlib.util.spec_from_file_location('guard287',HERE.parent/'World279/native.py')
native=importlib.util.module_from_spec(spec);spec.loader.exec_module(native)
from shipping import LAB, E, base, sha, write, read
HOST=native.HOST
OUT=E/'Dock287-20261101'
PRIV=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private')
def sub(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def main():
    takeover=sys.argv[1:]==['takeover']
    assert takeover or not sys.argv[1:]
    evidence=(E/'Dock288-20261101') if takeover else OUT
    assert HOST.resolve()==Path(os.environ['TEMP']).resolve()/'WayfarerRuntimeBuild/20261029-200714-340daa6c'
    assert (HOST/'flight275-marker.json').is_file()
    # Process paths may contain non-ASCII. An inaccessible inventory must fail closed.
    cmd="$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false); @(Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('UnrealEditor.exe','UnrealEditor-Cmd.exe','dotnet.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object Name,ProcessId,CommandLine) | ConvertTo-Json -Compress -AsArray"
    # Windows PowerShell 5 has no ConvertTo-Json -AsArray.
    cmd=cmd.replace(' -AsArray','')
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',cmd],capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    procs=json.loads(q.stdout.decode('utf-8-sig').strip() or '[]')
    assert not any(str(HOST).casefold() in (p.get('CommandLine') or '').casefold() for p in ([procs] if isinstance(procs,dict) else procs))
    src=HOST/PRIV;live=LAB/PRIV
    flight='WayfarerFlight.cpp';audit='WayfarerSmoothFlightAudit.cpp';harness='WayfarerFlight275AuditCommandlet.cpp'
    orig={k:(src/k).read_bytes() for k in [flight,audit,harness]}
    assert sha(src/flight).lower()=='0bc8fee92dee9df3e037dbd58baf7873ee147aa4c4028b8b01637e4015b995e8'
    assert sha(src/audit)==sha(live/audit) and sha(src/harness)==sha(HERE.parent/'Flight275'/harness)
    revised=(live/flight).read_bytes()
    out=evidence/datetime.datetime.now().strftime('%H%M%S-%f')
    out.mkdir(parents=True)
    task=orig[harness].decode('utf-8-sig');task=sub(task,'auto Journey=',(HERE/'DockProbe.inl').read_text('utf-8')+'\n    auto Journey=')
    task=sub(task,'{"task","MAIN275"}','{"task","MAIN287"},{"dockingProfiles",DockProbes}')
    report=HOST/'Automation/Evidence/dock287-native.json'
    task=sub(task,'flight275-native.json',report.name)
    task=sub(task,'save_flight275_','save_dock287_')
    journey=orig[audit].decode('utf-8-sig');step='auto Step=[&](FVector3f Input=FVector3f::ZeroVector){R.Simulate(.1f,Input,0);};'
    journey=sub(journey,step,'''List BerthFrames;bool ReopenedInBerth=false;
    auto Step=[&](FVector3f Input=FVector3f::ZeroVector){
        const bool WasDocking=R.Game->Flight.Docking;R.Simulate(.1f,Input,0);
        const auto& F=R.Game->Flight;
        if(WasDocking)BerthFrames.Add(V(Make({{"port",F.Destination},{"distance",F.Distance()},{"speed",F.Speed},{"docked",!F.State.Dock.IsEmpty()}})).Data);
    };''')
    key='Step();if(R.Game->StellarSample(CP,CS))CandidateSeen'
    journey=sub(journey,key,'''Step();if(I0==0&&!ReopenedInBerth&&R.Game->Flight.Docking&&R.Game->Flight.Distance()<22){
        ReopenedInBerth=Reload()&&R.Game->Travel();
        Check(TEXT("genuine saved approach reopened at same pose and C resumes"),ReopenedInBerth);
        if(!ReopenedInBerth)break;
    }if(R.Game->StellarSample(CP,CS))CandidateSeen''')
    journey=sub(journey,'{"trips",Trips}','{"trips",Trips},{"berthFrames",BerthFrames},{"reopenedInBerth",ReopenedInBerth}')
    header=src.parent/'Public/WayfarerFlight.h'
    prior_header=header.read_bytes()
    before=orig[flight]
    if takeover:
        before=(evidence/'baseline287.cpp').read_bytes()
        assert sha(evidence/'baseline287.cpp')==read(OUT/'native.json')['sourceSHA']
        task=sub(task,'{"task","MAIN287"}','{"task","MAIN288"}')
        task=sub(task,'dock287-native.json','dock288-native.json')
        report=report.with_name('dock288-native.json')
        journey=sub(journey,'List BerthFrames;','Map BrakeEvidence;bool BrakeObserved=false;List BerthFrames;')
        journey=sub(journey,'if(J%100==0)WorldOK', (HERE/'Brake288.inl').read_text('utf8')+'\n        if(J%100==0)WorldOK')
        journey=sub(journey,'{"berthFrames",BerthFrames}','{"berthFrames",BerthFrames},{"takeover",BrakeEvidence}')
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WAYFARER_FLIGHT275_FIXED='MAIN275',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
    proj=str(HOST/'HostProject.uproject')
    build=[str(base.ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(base.ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+proj,'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=4']
    run=[str(base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),proj,'-run=WayfarerFlight275Audit',*native.FLAGS]
    # Restore host executable/debug symbols along with the instrumented sources.
    binary=HOST/'Plugins/WayfarerRuntime/Binaries/Win64'
    host_files=[*binary.glob('UnrealEditor*'),HOST/'Binaries/Win64/UnrealEditor.target']
    host_files=[p for p in host_files if p.is_file()]
    assert len(host_files)>=3
    if report.exists():raise RuntimeError('Unexpected prior host report; do not overwrite')
    with tempfile.TemporaryDirectory(prefix='wayfarer287-revert-') as scratch:
        backup=Path(scratch)
        for p in host_files:shutil.copy2(p,backup/p.name)
        try:
            (src/harness).write_text(task,'utf-8');(src/audit).write_text(journey,'utf-8')
            for name,code in [('before',before),('after',revised)]:
                folder=out/name;folder.mkdir()
                (src/flight).write_bytes(code)
                if takeover and name=='after':header.write_bytes((live.parent/'Public'/header.name).read_bytes())
                print('Building',name,folder,flush=True)
                sys.path.insert(0,str(HERE.parent))
                from Workflow.resource_budget import reserve
                with reserve('build'):
                    assert native.hidden(build+['-log='+str(folder/'ubt.log')],HOST,env,'compile',folder)==0,folder
                print('Full map + synthetic save',name,flush=True)
                rc=native.hidden(run,HOST,env,'gameplay',folder)
                if report.is_file():shutil.copy2(report,folder/report.name);report.unlink()
                result=read(folder/report.name)
                assert rc==0 and result['passed'] and result['journey']['reopenedInBerth'],folder
        finally:
            if takeover:header.write_bytes(prior_header);assert header.read_bytes()==prior_header
            for k,v in orig.items():
                (src/k).write_bytes(v);assert (src/k).read_bytes()==v
            for p in host_files:
                shutil.copy2(backup/p.name,p);assert sha(p)==sha(backup/p.name)
    report2=[read(out/n/report.name) for n in ('before','after')]
    old,new=[r['dockingProfiles'] for r in report2]
    if takeover:
        a,b=[r['journey']['takeover'] for r in report2]
        assert a['first0_1sMetres']<0 and b['first0_1sMetres']>0 and a['brakeDistanceM']<0
        assert abs(b['brakeDistanceM']-b['expectedM'])<.02 and b['lateralDriftM']<.02 and b['stoppedUndocked']
        assert old==new,'uninterrupted docking changed'
        write(evidence/'native.json',dict(task='MAIN288',passed=True,runs=str(out),before=a,after=b,
            fixtureReopens=report2[1]['journey']['reopens'],trips=report2[1]['journey']['trips'],
            sourceSHA=sha(live/flight),headerSHA=sha(live.parent/'Public'/header.name),
            hostRestored=True,cpuOnly=True,personalSaveAccessed=False))
        return
    assert all(x['firstSpeed']>23 and x['at5']>23 for x in old)
    assert all(x['firstSpeed']<=8*x['dt']+.001 and 0<x['at5']<x['at20']<24 and x['lastSpeed']<2.5 for x in new)
    assert all(abs(x['seconds']-8.)<=x['dt']+.025 for x in new)
    write(OUT/'native.json',dict(passed=True,task='MAIN287',runs=str(out),before=old,after=new,
        fixtureReopens=report2[1]['journey']['reopens'],trips=report2[1]['journey']['trips'],
        sourceSHA=sha(live/flight),hostRestored=True,cpuOnly=True,personalSaveAccessed=False))
    print(out,flush=True)
if __name__=='__main__':main()
