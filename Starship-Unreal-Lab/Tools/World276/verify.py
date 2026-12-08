"""Fixed MAIN276: reuse an ended CPU host, create/reopen/cook visual adapter."""
from pathlib import Path
import ctypes,datetime,importlib.util,json,os,shutil,subprocess,sys,time,uuid
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];TOOLS=LAB/'Tools';HERE=Path(__file__).parent
sys.path.insert(0,str(TOOLS))
HOST=Path(os.environ['TEMP'])/'WayfarerRuntimeBuild/20261029-200714-340daa6c'
OUT=LAB/'Automation/Evidence/World276-20261031'
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
SOURCE=Path('Plugins/WayfarerRuntime/Source')
def mod(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=mod('base276',TOOLS/'Verify-EngineerRuntime.py');G=mod('guard276',TOOLS/'Verify-ShippingRuntime.py')
read,write,sha=B.read,B.write,B.sha
def main():
    assert len(sys.argv)==1 and G.normal_token(G.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    query='Get-CimInstance Win32_Process | Select-Object Name,ProcessId,CommandLine | ConvertTo-Json -Compress'
    q=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',query],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert q.returncode==0,'Process observation unavailable'
    processes=json.loads(q.stdout.decode('utf-8',errors='replace').lstrip('\ufeff'))
    assert not any(str(HOST).lower() in (p.get('CommandLine') or '').lower() for p in processes),'Fixed host busy'
    assert read(LAB/'Automation/Evidence/Flight275-20261031/run.json')['passed']
    old=read(LAB/'Automation/Evidence/World261-20261031/acceptance-summary.json')
    assert all(sha(HOST/rel)==h for rel,h in old['native']['assets'].items()),'Frozen native texture changed'
    pkg=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p1'
    assert sha(pkg/'SHA256SUMS.txt')=='34114ce699291a1f9f52df243c1be757954ba08738efaf37b540935dc24b7d9c'
    package_before={p.relative_to(pkg).as_posix():sha(p) for p in pkg.rglob('*') if p.is_file()}
    assert package_before==read(LAB/'Automation/Evidence/World260-20261031/package-after.json')
    assert shutil.disk_usage(HOST).free>12*1024**3
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8];e=OUT/stamp;e.mkdir(parents=True)
    before=B.snapshot();write(e/'production-before.json',before);write(e/'package-before.json',package_before)
    for rel in ('Automation/Evidence/world276-native.json','Automation/Evidence/world276-projection-inputs.json'):
        if (HOST/rel).exists():shutil.copy2(HOST/rel,e/('previous-'+Path(rel).name))
    material=HOST/'Content/World276/Materials/M_WorldReference.uasset'
    reuse=material.exists()
    if reuse:
        assert sha(material)=='91dcb6b26deb13a3aac0f07537a1c1d26905fe6e61a7988ff8d433a3dab35bf7'
        assert read(OUT/'20261031-231102-4a4766e9/world276-create.json')['passed']
        assert sha(HERE/'Reference.hlsl')==sha(HOST/'SourceData/Reference276.hlsl')
        assert sha(HERE/'native.py')==sha(HOST/'SourceData/world276-native.py')
        write(e/'material-reuse.json',dict(source='20261031-231102-4a4766e9',sha256=sha(material),unchanged=True))
    shutil.copytree(HOST/SOURCE,e/'previous-host-source');shutil.copytree(HOST/'Config',e/'previous-host-config');shutil.copy2(HOST/'HostProject.uproject',e/'previous-host.uproject')
    shutil.copytree(LAB/SOURCE,HOST/SOURCE,dirs_exist_ok=True)
    for name in ('DefaultEngine.ini','DefaultGame.ini','DefaultInput.ini'):shutil.copy2(LAB/'Config'/name,HOST/'Config'/name)
    with (HOST/'Config/DefaultGame.ini').open('a',encoding='utf-8') as f:f.write('\n[WayfarerFlightExperience]\nContinuousRoutes=True\nChaseCamera=True\nWorldReferences=True\n\n[/Script/UnrealEd.ProjectPackagingSettings]\nbUseZenStore=False\nbShareMaterialShaderCode=False\n')
    with (HOST/'Config/DefaultEngine.ini').open('a',encoding='utf-8') as f:f.write('\n[/Script/PythonScriptPlugin.PythonScriptPluginSettings]\nbRemoteExecution=False\n[DevOptions.Shaders]\nNumUnusedShaderCompilingThreads='+str(max(1,(os.cpu_count() or 4)-2))+'\nNumUnusedShaderCompilingThreadsDuringGame='+str(max(1,(os.cpu_count() or 4)-2))+'\nShaderCompilerCoreCountThreshold=9999\nWorkerProcessPriority=-1\n')
    project=read(HOST/'HostProject.uproject')
    for plugin in project['Plugins']:
        if plugin['Name'] in ('PythonScriptPlugin','EditorScriptingUtilities'):plugin['Enabled']=True
    write(HOST/'HostProject.uproject',project)
    private=HOST/SOURCE/'WayfarerRuntime/Private'
    for p in HERE.glob('WayfarerWorld276AuditCommandlet.*'):
        shutil.copyfile(p,private/p.name);os.utime(private/p.name,None)
    # Existing audit-only source may depend on the extra editor modules.
    cs=private.parent/'WayfarerRuntime.Build.cs';t=cs.read_text('utf-8-sig');oldline='if (Target.bBuildEditor) PrivateDependencyModuleNames.Add("UnrealEd");';assert t.count(oldline)==1
    cs.write_text(t.replace(oldline,'if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[]{"UnrealEd","AssetTools","TargetPlatform"});'),'utf-8')
    base='/Game/World261/R9aa674b2/Textures/'
    plan=dict(task='MAIN276',textures={k:base+'T_W01_'+v for k,v in {'Agri':'agri_world_albedo','Moon':'mining_moon_albedo','Giant':'warm_giant_albedo','Clouds':'agri_world_clouds','Night':'agri_world_night'}.items()})
    write(HOST/'SourceData/world276-plan.json',plan);write(e/'plan.json',plan)
    shutil.copy2(HERE/'native.py',HOST/'SourceData/world276-native.py');shutil.copy2(HERE/'Reference.hlsl',HOST/'SourceData/Reference276.hlsl')
    write(HOST/'world276-marker.json',dict(task='MAIN276',evidence=str(e)))
    write(e/'source.json',{p.relative_to(HOST/SOURCE).as_posix():sha(p) for p in (HOST/SOURCE).rglob('*') if p.is_file()})
    status=dict(task='MAIN276',host=str(HOST),evidence=str(e),state='prepared',passed=False,pid=None,gpuVerified=False,installed=False,personalSaveAccessed=False)
    def record():write(e/'status.json',status);write(OUT/'run.json',status)
    env=os.environ.copy();env.update(WAYFARER_WORLD276_FIXED='MAIN276',WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
    for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
    def run(args,name,timeout=900):
        with (e/(name+'.log')).open('wb') as log:
            p=subprocess.Popen(args,cwd=HOST,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            status.update(pid=p.pid,state=name);record();print(name,p.pid,str(e),flush=True);start=time.monotonic();samples=0
            try:
                while p.poll() is None:
                    assert time.monotonic()-start<timeout,'Fixed audit timeout'
                    assert G.normal_token(G.W.HANDLE(int(p._handle))) and G.windows(p.pid)==0
                    ep=G.endpoints(p.pid)
                    if ep:write(e/(name+'-endpoints.json'),ep)
                    assert not ep,'Unexpected endpoint'
                    G.require_no_authorization(G.processes(),e/'authorization.json',p.pid)
                    samples+=1;time.sleep(.5)
            except BaseException:p.kill();p.wait();raise
        write(e/(name+'-safety.json'),dict(normalToken=True,windows=0,endpoints=0,samples=samples,exitCode=p.returncode))
        status.update(pid=None);record();assert p.returncode==0,(name,p.returncode)
    common=['-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
    ue=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(HOST/'HostProject.uproject')]
    try:
        run([str(ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(HOST/'HostProject.uproject'),'-Plugin='+str(HOST/'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin'),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8','-log='+str(e/'ubt.log')],'build',1800)
        for phase in (('reload',) if reuse else ('create','reload')):
            env['WAYFARER_WORLD276_RELOAD']='1' if phase=='reload' else '0'
            run(ue+['-run=pythonscript','-script='+str(HOST/'SourceData/world276-native.py')]+common,phase)
            result=HOST/('world276-'+phase+'.json');shutil.copy2(result,e/result.name);assert read(result)['passed'],read(result)
        run(ue+['-run=WayfarerWorld276Audit']+common,'integration')
        result=HOST/'Automation/Evidence/world276-native.json';shutil.copy2(result,e/result.name);assert read(result)['passed'] and read(result)['format']==1,'Runtime regression failed'
        inputs=HOST/'Automation/Evidence/world276-projection-inputs.json';shutil.copy2(inputs,e/inputs.name)
        run([sys.executable,'-X','utf8',str(HERE/'projection_check.py'),str(e/inputs.name),str(e/'projection-check.json')],'projection')
        run(ue+['-run=Cook','-TargetPlatform=Windows','-CookDir='+str(HOST/'Content/World276'),'-NoZenStore','-unversioned','-nop4']+common,'cook')
        log=(e/'cook.log').read_text('utf-8',errors='replace')
        errors=[x for x in log.splitlines() if 'Error:' in x or 'Failed to compile Material' in x]
        assert not errors,errors[-10:]
        cooked=list((HOST/'Saved/Cooked/Windows').rglob('M_WorldReference.uasset'));assert len(cooked)==1
        write(e/'assets.json',{p.relative_to(HOST).as_posix():sha(p) for p in (HOST/'Content/World276').rglob('*.uasset')})
        status.update(state='completed',passed=True,cookedMaterialSha256=sha(cooked[0]))
    except BaseException as ex:status.update(state='failed',error=str(ex));raise
    finally:
        status.update(pid=None,productionUnchanged=B.snapshot()==before,packageUnchanged=all(sha(pkg/p)==h for p,h in package_before.items()));record()
    print(json.dumps({k:status[k] for k in ('passed','evidence','productionUnchanged','packageUnchanged')},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
