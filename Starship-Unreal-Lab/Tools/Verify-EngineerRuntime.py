"""MAIN213: fixed engineer rules audit build, full-map synthetic CPU checks."""
from pathlib import Path
import ctypes, datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile, uuid
LAB=Path(__file__).resolve().parents[1]
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def snapshot():
    paths=[p for p in (LAB/'Content').rglob('*') if p.suffix in ('.uasset','.umap')]
    paths += [p for p in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*') if p.is_file()]
    paths += list((LAB/'Plugins/WayfarerRuntime/Binaries/Win64').glob('*.dll'))
    paths += list((LAB/'Config').glob('Default*.ini'))
    return {p.relative_to(LAB).as_posix():sha(p) for p in paths}
def main():
    assert sys.platform=='win32' and not ctypes.windll.shell32.IsUserAnAdmin()
    # Retain the existing fixed Run-Headless selector; this extends that audit.
    assert os.environ.get('WAYFARER_TRANSIT_PRESENTATION_FIXED')=='MAIN183'
    # Process-local error policy inherited only by this runner's children. Do
    # not change WER/UAC/registry or the user's other applications. Native GUI
    # exception dialogs otherwise bypass CREATE_NO_WINDOW after a .NET crash.
    ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool'
    try:
        list(cache.iterdir())
        probe=cache/('wayfarer183-access-'+uuid.uuid4().hex+'.tmp')
        with probe.open('x',encoding='utf-8') as f:f.write('MAIN183 compiler-cache access probe')
        probe.unlink()
    except PermissionError as ex:
        print('Compiler cache unavailable in this execution sandbox; no .NET process started.',flush=True)
        return 10
    if '--preflight-only' in sys.argv:
        print('Compiler cache access passed; no child process started.',flush=True)
        return 0
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    robot243=sys.argv[1:]==['--robot-duty-main243']
    robot240=sys.argv[1:]==['--robot-support-main240'] or robot243
    processing268=sys.argv[1:]==['--processing-main268']
    presentation265=sys.argv[1:]==['--presentation-main265']
    docking264=sys.argv[1:]==['--docking-main264']
    camera263supp=sys.argv[1:]==['--camera-main263-supplement']
    camera263=sys.argv[1:]==['--camera-main263'] or camera263supp
    arrival272=sys.argv[1:]==['--arrival-main272']
    world271=sys.argv[1:]==['--near-stations-main271']
    world269=sys.argv[1:]==['--near-stations-main269']
    world262=sys.argv[1:]==['--near-stations-main262']
    world261=sys.argv[1:]==['--world-layers-main261']
    flight256=sys.argv[1:]==['--flight-pilot-main256'] or world261 or world262 or world269 or world271 or camera263 or docking264 or presentation265 or processing268 or arrival272
    flight255=sys.argv[1:]==['--flight-path-main255'] or flight256
    encounter252=sys.argv[1:]==['--encounter-presentation-main252'] or flight255
    encounter242=sys.argv[1:]==['--encounter-ui-main242'] or encounter252
    robot239=sys.argv[1:]==['--robot-visual-main239'] or robot240
    robot238=sys.argv[1:]==['--robot-runtime-main238'] or robot239
    visuals237=sys.argv[1:]==['--flight-visuals-main237'] or robot238
    space235=sys.argv[1:]==['--flight-space-main235'] or visuals237
    flight233=sys.argv[1:]==['--flight-main233'] or space235
    interface231=sys.argv[1:]==['--interface-main231'] or flight233
    repair_retry=sys.argv[1:]==['--retry-repair-main230'] or interface231 or encounter242
    repair230=sys.argv[1:]==['--repair-main230'] or repair_retry
    pose_retry=sys.argv[1:]==['--retry-presentation-main217']
    interface227=sys.argv[1:]==['--interface-main227']
    interface226=sys.argv[1:]==['--interface-main226'] or interface227
    interface_retry=sys.argv[1:]==['--retry-interface-main225'] or interface226
    interface225=sys.argv[1:]==['--interface-main225'] or interface_retry
    installed223=sys.argv[1:]==['--installed-main223'] or interface225
    lod222=sys.argv[1:]==['--lod-main222'] or installed223
    pose=sys.argv[1:]==['--presentation-main217'] or pose_retry or lod222
    gait_retry=sys.argv[1:]==['--retry-gait-main215']
    commands_retry=sys.argv[1:]==['--retry-commands-main220']
    retry=sys.argv[1:]==['--retry-main213'] or gait_retry or pose_retry or commands_retry or interface_retry or repair_retry
    gait=sys.argv[1:]==['--gait-main215'] or gait_retry
    commands=sys.argv[1:]==['--commands-main220'] or commands_retry
    assert len(sys.argv)==1 or retry or gait or pose or commands or repair230, 'Fixed audited scope only'
    host=Path(tempfile.gettempdir())/'WayfarerRuntimeBuild'/stamp
    if retry:
        prior='Interface225-20261029/20261029-160243-bc38a6a3' if interface226 else 'Interface225-20261029/20261029-155239-3d3350c7' if interface_retry else 'EngineerCommands-20261028/20261028-234703-3c7449a6' if commands_retry else 'EngineerPresentation-20261028/20261028-190502-92f8270d' if pose_retry else 'EngineerGait-20261028/20261028-161342-9cc4b83f' if gait_retry else 'EngineerRuntime-20261028/20261028-144006-e44ee644'
        if repair_retry:prior='RepairRuntime230-20261029/20261029-200714-340daa6c'
        if interface231:prior='RepairRuntime230-20261029/20261029-202003-e9f00463'
        old=read(LAB/'Automation/Evidence'/prior/'status.json')
        assert old['state'] in (('completed','failed') if interface226 or interface231 or encounter242 else ('failed',)) and old['productionUnchanged'] and old['pid'] is None
        host=Path(tempfile.gettempdir())/('WayfarerRuntimeBuild/20261029-154730-ebb1df1b' if interface_retry else 'WayfarerRuntimeBuild/20261028-234703-3c7449a6' if commands_retry else 'WayfarerRuntimeBuild/20261028-190502-92f8270d' if pose_retry else 'WayfarerRuntimeBuild/20261028-161342-9cc4b83f' if gait_retry else 'WayfarerRuntimeBuild/20261028-144006-e44ee644')
        if repair_retry:host=Path(tempfile.gettempdir())/'WayfarerRuntimeBuild/20261029-200714-340daa6c'
        assert host==Path(old['host'])
    evidence=LAB/('Automation/Evidence/Interface226-20261029' if interface226 else 'Automation/Evidence/Interface225-20261029' if interface225 else 'Automation/Evidence/EngineerInstall223-20261029' if installed223 else 'Automation/Evidence/EngineerLOD222-20261029' if lod222 else 'Automation/Evidence/EngineerCommands-20261028' if commands else 'Automation/Evidence/EngineerPresentation-20261028' if pose else 'Automation/Evidence/EngineerGait-20261028' if gait else 'Automation/Evidence/EngineerRuntime-20261028')/stamp
    if repair230:evidence=LAB/'Automation/Evidence/RepairRuntime230-20261029'/stamp
    if interface231:evidence=LAB/'Automation/Evidence/RepairUI231-20261029'/stamp
    if flight233:evidence=LAB/'Automation/Evidence/Flight233-20261029'/stamp
    if space235:evidence=LAB/'Automation/Evidence/FlightSpace235-20261029'/stamp
    if visuals237:evidence=LAB/'Automation/Evidence/FlightVisuals237-20261030'/('runtime-'+stamp)
    if robot238:evidence=LAB/'Automation/Evidence/RobotRuntime238-20261030'/('runtime-'+stamp)
    if robot239:evidence=LAB/'Automation/Evidence/RobotP1239-20261030'/('runtime-'+stamp)
    if robot240:evidence=LAB/'Automation/Evidence/RobotSupport240-20261030'/('runtime-'+stamp)
    if encounter242:evidence=LAB/'Automation/Evidence/EncounterRuntime242-20261030'/('runtime-'+stamp)
    if robot243:evidence=LAB/'Automation/Evidence/RobotDuty243-20261030'/('runtime-'+stamp)
    if encounter252:evidence=LAB/'Automation/Evidence/EncounterPresentation252-20261030'/('runtime-'+stamp)
    if flight255:evidence=LAB/'Automation/Evidence/FlightPath255-20261030'/('runtime-'+stamp)
    if flight256:evidence=LAB/'Automation/Evidence/FlightPilot256-20261030'/('runtime-'+stamp)
    if world261:evidence=LAB/'Automation/Evidence/World261-20261031'/('runtime-'+stamp)
    if camera263:evidence=LAB/'Automation/Evidence/Camera263-20261031'/('runtime-'+stamp)
    if world262:evidence=LAB/'Automation/Evidence/World262-20261031'/('runtime-'+stamp)
    if world269:evidence=LAB/'Automation/Evidence/World269-20261031'/('runtime-'+stamp)
    if world271:evidence=LAB/'Automation/Evidence/Stations271-20261031'/('runtime-'+stamp)
    if arrival272:evidence=LAB/'Automation/Evidence/Arrival272-20261031'/('runtime-'+stamp)
    if docking264:evidence=LAB/'Automation/Evidence/Docking264-20261031'/('runtime-'+stamp)
    if processing268:evidence=LAB/'Automation/Evidence/Processing268-20261031'/('runtime-'+stamp)
    if presentation265:evidence=LAB/'Automation/Evidence/Presentation265-20261031'/('runtime-'+stamp)
    assert str(host).isascii() and (retry or not host.exists())
    host.mkdir(parents=True,exist_ok=retry);evidence.mkdir(parents=True)
    status=dict(task='MAIN226' if interface226 else 'MAIN225' if interface225 else 'MAIN223' if installed223 else 'MAIN222' if lod222 else 'MAIN220' if commands else 'MAIN217' if pose else 'MAIN215' if gait else 'MAIN213',contract='MAIN183',host=str(host),evidence=str(evidence),gpu=False,normalToken=True,personalSaveAccessed=False,desktopChanged=False)
    if repair230:status['task']='MAIN230'
    if interface231:status['task']='MAIN231'
    if flight233:status['task']='MAIN233'
    if space235:status['task']='MAIN235'
    if visuals237:status['task']='MAIN237'
    if robot238:status['task']='MAIN238'
    if robot239:status['task']='MAIN239'
    if robot240:status['task']='MAIN240'
    if encounter242:status['task']='MAIN242'
    if robot243:status['task']='MAIN243'
    if encounter252:status['task']='MAIN252'
    if flight255:status['task']='MAIN255'
    if flight256:status['task']='MAIN256'
    if world261:status['task']='MAIN261'
    if world262:status['task']='MAIN262'
    if world269:status['task']='MAIN269'
    if world271:status['task']='MAIN271'
    if arrival272:status['task']='MAIN272'
    if camera263:status['task']='MAIN263'
    if docking264:status['task']='MAIN264'
    if presentation265:status['task']='MAIN265'
    if processing268:status['task']='MAIN268'
    def state(**kw):status.update(kw);write(evidence/'status.json',status)
    state(state='preparing');print(json.dumps(status),flush=True)
    before=snapshot();write(evidence/'production-before.json',before)
    if camera263supp:
        reuse=LAB/'Automation/Evidence/Camera263-20261031/runtime-20261031-142723-28d67ae8'
        prior=read(reuse/'status.json')
        assert prior['state']=='completed' and prior['passed'] and prior['productionUnchanged'] and prior['pid'] is None
        assert before==read(reuse/'production-after.json'),'Core source/assets changed; run full regression'
        write(evidence/'regression-evidence-reused.json',dict(path=str(reuse),reason='Only tool audit cases added; protected source/assets/config/binaries byte-identical',productionIdentical=True))
    try:
        if encounter252:
            import importlib.util,time
            spec=importlib.util.spec_from_file_location('guard252',LAB/'Tools/Verify-ShippingRuntime.py');guard252=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard252)
            pw=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe'
            busy=subprocess.run([str(pw),'-NoProfile','-NonInteractive','-Command',"$ErrorActionPreference='Stop'; Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*20261029-200714-340daa6c*' -and ($_.Name -like '*Unreal*' -or $_.Name -eq 'dotnet.exe') } | Select-Object -ExpandProperty ProcessId"],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
            assert busy.returncode==0 and not busy.stdout.strip(),'Fixed CPU host is busy or process query failed'
            assert host.resolve()==Path(tempfile.gettempdir()).resolve()/'WayfarerRuntimeBuild/20261029-200714-340daa6c'
            write(host/'encounter252-marker.json',dict(task='MAIN252',host=str(host)))
            if flight255:write(host/'flight255-marker.json',dict(task='MAIN255',host=str(host)))
            if flight256:write(host/'flight256-marker.json',dict(task='MAIN256',host=str(host)))
            for oldlog in ('build.stdout.log','integration.stdout.log','build.log','integration.log'):
                if (host/oldlog).exists():shutil.copy2(host/oldlog,evidence/('previous-'+oldlog))
            source=LAB/'Automation/Evidence/Deliveries251-20261030'
            for oldname,newname in [('combat-policy-fixtures.json','encounter-presentation252-fixtures.json'),('GP008-runtime-candidate.json','encounter-tracer252-fixtures.json')]:
                shutil.copy2(source/oldname,host/'SourceData'/newname)
            write(evidence/'fixed-inputs.json',{n:sha(source/n) for n in ('combat-policy-fixtures.json','GP008-runtime-candidate.json')})
        if pose:
            import importlib
            v=importlib.import_module('Verify-Engineer218' if lod222 else 'Verify-EngineerCharacter216');v.guard()
            if lod222:
                run=read(v.O/'native-run.json');native=Path(run['host']);assets=read(Path(run['evidence'])/'assets.json')
                assert read(v.O/'skin-review.json')['passed']
                sourceManifest=v.sha(v.A/'SHA256SUMS.txt')
            else:
                a=read(v.OUT/'plan.json');native=Path(read(v.OUT/'native-run.json')['host']);assets=a['engineerAssets'];sourceManifest=v.HASH
                assert read(v.OUT/'review.json')['blocker']['id']=='E216-01' and a['testOnly']
            for rel,digest in assets.items():
                assert rel.startswith('Content/Engineer216/') and sha(native/rel)==digest
                dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(native/rel,dst)
            write(evidence/'isolated-art-inputs.json',dict(assets=assets,sourceManifest=sourceManifest,visualAcceptancePassed=False,productionInstallAllowed=False))
        # Explicit reviewed source assets only; no Saved/user folders or personal data.
        for rel,digest in before.items():
            if not rel.startswith('Content/'):continue
            dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/rel,dst);assert sha(dst)==digest
        if interface225:
            ui=read(LAB/'Automation/Evidence/Interface225-20261029/native-run.json');uihost=Path(ui['host']);uiev=Path(ui['evidence'])
            assert read(uiev/'status.json')['passed'] and read(uiev/'reload-result.json')['passed']
            uiassets=read(uiev/'assets.json');assert len(uiassets)==7
            for rel,digest in uiassets.items():
                assert rel.startswith('Content/Wayfarer/Runtime/Interface225/') and sha(uihost/rel)==digest
                dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(uihost/rel,dst)
            write(evidence/'ui-assets.json',uiassets)
        if interface227:
            sig=read(LAB/'Automation/Evidence/Interface227-20261029/native-run.json');sighost=Path(sig['host']);sigev=Path(sig['evidence'])
            assert read(sigev/'status.json')['passed'] and read(LAB/'Automation/Evidence/Interface227-20261029/native-review.json')['passed']
            signassets=read(sigev/'assets.json');assert len(signassets)==23
            for rel,digest in signassets.items():
                assert rel.startswith('Content/Wayfarer/Runtime/FreightArt132/Signs/SIGN_') and sha(sighost/rel)==digest
                dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(sighost/rel,dst)
            write(evidence/'sign-assets.json',signassets)
        if visuals237:
            art=read(LAB/'Automation/Evidence/FlightVisuals237-20261030/materials-run.json');native=Path(art['host']);nativeev=Path(art['evidence'])
            assert read(nativeev/'status.json')['passed'] and read(nativeev/'material-reload-result.json')['passed']
            assets=read(nativeev/'assets.json')
            for rel,digest in assets.items():
                assert rel.startswith('Content/Flight237/') and sha(native/rel)==digest
                dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(native/rel,dst)
            write(evidence/'flight-assets.json',assets)
        if robot239:
            import importlib
            robot=importlib.import_module('Verify-Robot239');robot.guard();rr=read(robot.OUT/'native-run.json');native=Path(rr['host']);rev=Path(rr['evidence'])
            assert read(rev/'status.json')['passed'] and read(rev/'reload-result.json')['passed']
            assets=read(rev/'assets.json')
            for rel,h in assets.items():
                assert rel.startswith('Content/Robot239/') and sha(native/rel)==h
                dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(native/rel,dst)
            write(evidence/'robot-assets.json',assets)
        plugin=host/'Plugins/WayfarerRuntime';plugin.mkdir(parents=True,exist_ok=retry)
        if interface226 or repair_retry:
            shutil.copytree(plugin/'Source',evidence/'previous-host-source')
        shutil.copytree(LAB/'Plugins/WayfarerRuntime/Source',plugin/'Source',dirs_exist_ok=retry)
        shutil.copy2(LAB/'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin',plugin)
        for rel in ('runtime-cargo-bindings.json','runtime-cabin-bindings.json','ship.json','RuntimeWorld/ship.json','SurfacePorts162/import-plan.json'):
            dest=host/'SourceData'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/'SourceData'/rel,dest)
        (host/'Automation/Evidence').mkdir(parents=True,exist_ok=retry)
        (host/'Automation/Evidence/SurfacePortArt-20261025').mkdir(exist_ok=retry)
        config=host/'Config';config.mkdir(exist_ok=retry)
        sections={'[/Script/EngineSettings.GameMapsSettings]','[/Script/Engine.RendererSettings]','[/Script/WindowsTargetPlatform.WindowsTargetSettings]'}
        lines=[];keep=False
        for line in (LAB/'Config/DefaultEngine.ini').read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('['):keep=line.strip() in sections
            if keep:lines.append(line)
        (config/'DefaultEngine.ini').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        lines=[];keep=False
        for line in (LAB/'Config/DefaultGame.ini').read_text(encoding='utf-8-sig').splitlines():
            if line.startswith('['):keep=line.strip()=='[WayfarerLighting]'
            if keep:lines.append(line)
        (config/'DefaultGame.ini').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        shutil.copy2(LAB/'Config/DefaultInput.ini',config)
        project=host/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name='WayfarerRuntime',Enabled=True)]+[dict(Name=n,Enabled=False) for n in ('PythonScriptPlugin','EditorScriptingUtilities','UdpMessaging','TcpMessaging','TraceUtilities')]))
        if world261:
            import importlib
            world=importlib.import_module('Prepare-World261');world.setup(host,evidence)
        if world269:
            import importlib
            near269=importlib.import_module('Prepare-World269');near269.setup(host,evidence)
        if world271:
            import importlib
            near271=importlib.import_module('Prepare-World271');near271.setup(host,evidence)
        if world262:
            import importlib
            near=importlib.import_module('Prepare-World262');near.setup(host,evidence)
        if camera263:
            import importlib
            camera=importlib.import_module('Prepare-Camera263');camera.setup(host,evidence)
        if docking264:
            import importlib
            docking=importlib.import_module('Prepare-Docking264');docking.setup(host,evidence)
        if presentation265:
            import importlib
            presentation=importlib.import_module('Prepare-Presentation265');presentation.setup(host,evidence)
        if processing268:
            import importlib
            processing=importlib.import_module('Prepare-Processing268');processing.setup(host,evidence)
        env=os.environ.copy()
        for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
        env.update(WAYFARER_COMMANDLET='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
        if world261:env['WAYFARER_WORLD261_FIXED']='MAIN261'
        if world262:env['WAYFARER_WORLD262_FIXED']='MAIN262'
        if world269:env['WAYFARER_WORLD269_FIXED']='MAIN269'
        if world271:env['WAYFARER_WORLD271_FIXED']='MAIN271'
        if camera263:env['WAYFARER_CAMERA263_FIXED']='MAIN263'
        if docking264:env['WAYFARER_DOCKING264_FIXED']='MAIN264'
        if presentation265:env['WAYFARER_PRESENTATION265_FIXED']='MAIN265'
        if processing268:env['WAYFARER_PROCESSING268_FIXED']='MAIN268'
        def run(args,name,timeout):
            state(state=name,command=args)
            with (host/(name+'.stdout.log')).open('wb') as f:
                proc=subprocess.Popen(args,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False);state(pid=proc.pid)
                try:
                    if encounter252:
                        start=time.monotonic();samples=0
                        while proc.poll() is None:
                            assert time.monotonic()-start<timeout,'Fixed CPU timeout'
                            assert guard252.normal_token(guard252.W.HANDLE(int(proc._handle))) and guard252.windows(proc.pid)==0
                            sockets=guard252.endpoints(proc.pid)
                            if sockets:write(evidence/(name+'-unexpected-endpoints.json'),dict(pid=proc.pid,endpoints=sockets))
                            assert not sockets,'Unexpected network endpoint'
                            guard252.require_no_authorization(guard252.processes(),evidence/'authorization.json',proc.pid)
                            samples+=1;time.sleep(.5)
                        code=proc.returncode;write(evidence/(name+'-safety.json'),dict(normalToken=True,windows=0,endpoints=0,samples=samples))
                    else:code=proc.wait(timeout=timeout)
                except BaseException:proc.kill();proc.wait();raise
            shutil.copy2(host/(name+'.stdout.log'),evidence/(name+'.stdout.log'))
            for p in (host/'Automation/Evidence').rglob('*.json'):
                dest=evidence/p.relative_to(host/'Automation/Evidence');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
            return code
        code=run([str(ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(project),'-Plugin='+str(plugin/'WayfarerRuntime.uplugin'),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8','-log='+str(host/'build.log')],'build',1800 if world271 else 600)
        assert code==0,f'build exit {code}'
        diagnostics=(evidence/'build.stdout.log').read_text(encoding='utf-8',errors='replace')
        assert not re.search(r'(?im)^.*\berror(?:\s+[A-Z]+\d+)?\s*:',diagnostics),'Native build emitted an error diagnostic despite successful exit'
        base=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-run=WayfarerClientAudit','-RoutePreview179','-TransitPresentation183','-FarmTrade191','-MineTrade209','-Engineer212','-Engineer213','-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
        if pose:base+=['-Engineer217']
        if installed223:base+=['-Engineer223']
        if repair230:base+=['-Engineer217','-Engineer223','-Repair230']
        if interface231:base+=['-Repair231']
        if flight233:base+=['-Flight233']
        if space235:base+=['-FlightSpace235']
        if visuals237:base+=['-FlightVisuals237']
        if robot238:base+=['-Robot238']
        if robot239:base+=['-Robot239']
        if robot240:base+=['-Robot240']
        if encounter242:base+=['-Encounter242']
        if encounter252:base+=['-Encounter252','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache']
        if robot243:base+=['-Robot243','-Encounter242']
        if flight255:base+=['-FlightPath255']
        if flight256:base+=['-FlightPilot256']
        if processing268:
            native=[a for a in base if a!='-run=WayfarerClientAudit']+['-run=WayfarerProcessing268Audit','-abslog='+str(host/'processing268.log')]
            code=run(native,'processing268-native',360)
            assert code==0 and read(evidence/'processing268-native.json')['passed'],f'Processing268 native audit failed: {code}'
            base+=['-Flight233','-Repair231']
        if presentation265:
            native=[a for a in base if a!='-run=WayfarerClientAudit']+['-run=WayfarerPresentation265Audit','-abslog='+str(host/'presentation265.log')]
            code=run(native,'presentation265-native',360)
            assert code==0 and read(evidence/'presentation265-native.json')['passed'],f'Presentation265 native audit failed: {code}'
            base+=['-Flight233','-Repair231']
        if docking264:
            native=[a for a in base if a!='-run=WayfarerClientAudit']+['-run=WayfarerDocking264Audit','-abslog='+str(host/'docking264.log')]
            code=run(native,'docking264-native',360)
            assert code==0 and read(evidence/'docking264-native.json')['passed'],f'Docking264 native audit failed: {code}'
            base+=['-Flight233']
        if camera263:
            native=[a for a in base if a!='-run=WayfarerClientAudit']+['-run=WayfarerCamera263Audit','-abslog='+str(host/'camera263.log')]
            code=run(native,'camera263-native',360)
            assert code==0 and read(evidence/'camera263-native.json')['passed'],f'Camera263 native audit failed: {code}'
            if camera263supp:
                expected=plugin/'Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
                assert Path(read(evidence/'camera263-native.json')['moduleFile']).resolve()==expected.resolve()
                write(evidence/'module-identity.json',dict(path=str(expected),sha256=sha(expected)))
                state(state='completed',passed=True,exitCode=0,pid=None)
                return 0
            base+=['-Flight233'] # Existing first/third-person and input regression.
        if world271:
            native=[a for a in base if a!='-run=WayfarerClientAudit']+['-run=WayfarerWorld271Audit']
            for phase in ('prepare','native'):
                args=native+['-abslog='+str(host/('world271-'+phase+'.log'))]
                if phase=='prepare':args+=['-Prepare271']
                code=run(args,'world271-'+phase,360)
                assert code==0 and read(evidence/('world271-'+phase+'.json'))['passed'],f'WORLD271 {phase} failed: {code}'
            write(evidence/'contact-assets.json',{p.relative_to(host).as_posix():sha(p) for p in (host/'Content/World271').rglob('*.uasset')})
            shutil.copy2(host/'SourceData/world271-runtime.json',evidence/'runtime-manifest.json')
        if world262 or world269:
            tag='world269' if world269 else 'world262'
            native=[a for a in base if a!='-run=WayfarerClientAudit']+['-run=WayfarerWorld269Audit' if world269 else '-run=WayfarerWorld262Audit','-abslog='+str(host/(tag+'.log'))]
            code=run(native,tag+'-native',360)
            result=read(evidence/(tag+'-native.json'))
            assert code==0 and result['passed'],f'WORLD262 native probe failed: {code}'
            expected=plugin/'Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
            assert Path(result['moduleFile']).resolve()==expected.resolve()
            write(evidence/'module-identity.json',dict(path=str(expected),sha256=sha(expected)))
            state(state='completed',passed=True,exitCode=0,pid=None)
            return 0 # Tool-only read probe; unchanged gameplay does not need repeated full regressions.
        if world261:
            native=[a for a in base if a not in ('-run=WayfarerClientAudit',)]
            native+=['-run=WayfarerWorld261Audit']
            for phase in ('import','reload'):
                args=native+['-abslog='+str(host/('world261-'+phase+'.log'))]
                if phase=='reload':args+=['-ReloadWorld261']
                code=run(args,'world261-'+phase,360)
                assert code==0 and read(evidence/('world261-'+phase+'.json'))['passed'],f'WORLD261 {phase} failed: {code}'
            write(evidence/'world261-assets.json',{p.relative_to(host).as_posix():sha(p) for p in (host/'Content/World261').rglob('*.uasset')})
        code=run(base+['-abslog='+str(host/'integration.log')],'integration',600)
        assert code==0,f'integration exit {code}'
        for name in ('client-integration','stellar-client','route-preview','transport-chain','transit-presentation','farm-trade','mine-trade','engineer','engineer-runtime'):
            assert read(evidence/(name+'-verification.json'))['passed'],name
        if interface225:assert read(evidence/'interface225-verification.json')['passed']
        if interface226:assert read(evidence/'interface226-verification.json')['passed']
        if repair230:
            for name in ('repair230','interface225','interface226'):
                assert read(evidence/(name+'-verification.json'))['passed'],name
        if interface231:assert read(evidence/'interface231-verification.json')['passed']
        if presentation265 or processing268:assert read(evidence/'interface231-verification.json')['passed']
        if flight233 or camera263 or docking264 or presentation265 or processing268:assert read(evidence/'flight233-verification.json')['passed']
        if space235:assert read(evidence/'flight-space235-verification.json')['passed']
        if visuals237:assert read(evidence/'flight-visual237-verification.json')['passed']
        if robot238:assert read(evidence/'engineer-runtime-verification.json')['robot238']['passed']
        if robot239:assert read(evidence/'engineer-runtime-verification.json')['robot239']['passed']
        if encounter242:assert read(evidence/'encounter242-verification.json')['passed']
        if encounter252:assert read(evidence/'encounter252-verification.json')['passed']
        if flight255:assert read(evidence/'flight-path255-verification.json')['passed']
        if flight256:assert read(evidence/'flight-pilot256-verification.json')['passed']
        if robot243:
            assert read(evidence/'encounter242-verification.json')['passed']
            assert read(evidence/'engineer-runtime-verification.json')['robot239']['duty243']['passed']
        loaded=Path(read(evidence/'transit-presentation-verification.json')['moduleFile'])
        expected=plugin/'Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
        assert loaded.resolve()==expected.resolve(),'Wrong runtime module loaded'
        write(evidence/'module-identity.json',dict(path=str(loaded),sha256=sha(expected)))
        write(evidence/'build-status.json',dict(task='BuildRuntime',state='completed',exitCode=0,package=str(host),runtimeVerification=str(evidence/'client-integration-verification.json'),routeVerification=str(evidence/'route-preview-verification.json'),presentationVerification=str(evidence/'transit-presentation-verification.json')))
        state(state='completed',passed=True,exitCode=0,pid=None)
        return 0
    except BaseException as ex:state(state='failed',passed=False,error=str(ex),pid=None);raise
    finally:
        if world261 and 'world' in locals():world.guard()
        if world262 and 'near' in locals():near.guard()
        if world269 and 'near269' in locals():near269.guard()
        if world271 and 'near271' in locals():near271.guard()
        if encounter252:
            for logname in ('build.stdout.log','integration.stdout.log','build.log','integration.log'):
                if (host/logname).exists():shutil.copy2(host/logname,evidence/logname)
        if pose:v.guard()
        after=snapshot();write(evidence/'production-after.json',after);state(productionUnchanged=before==after)
        assert before==after,'Live project changed; inspect without reverting concurrent edits'
if __name__=='__main__':sys.exit(main())
