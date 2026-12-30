"""First-haul 5.9 project. Never share an Intermediate, Saved, plugin, or cook with 5.8."""
from pathlib import Path
import contextlib,ctypes,hashlib,json,os,re,shutil,subprocess,sys,time
from isolate import HERE,LAB,OUT,EXE,load,digest,store
from crossing import iteration
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.resource_budget import reserve,acceptance_session

TRACK='5.9'
REL=OUT/'ue59'
TEMP=Path(os.environ['USERPROFILE'])/'AppData/Local/Temp'
HOST=TEMP/'ZGFirstHaul59'
TEMPLATE=TEMP/'WayfarerPackaging/20261031-182805-0c5b8b53'
APP='WayfarerCandidate'
PROJECT=HOST/(APP+'.uproject')
PLUGIN=Path('Plugins/WayfarerRuntime')
BLOCK=LAB/'Automation/stop-shipping-acceptance'
INSTALLS=Path(os.environ.get('PROGRAMDATA','C:/ProgramData'))/'Epic/UnrealEngineLauncher/LauncherInstalled.dat'

def require(ok,what):
    if not ok:raise ValueError(what)

def ordinary():
    require(__debug__ and not ctypes.windll.shell32.IsUserAnAdmin(),'ordinary development account required')
    require(not BLOCK.exists(),'acceptance stopped')
    ctypes.windll.kernel32.SetErrorMode(0x8003)

SOURCE_ROOT=Path.home()/'UE59'
RELEASE='3eff67728f3af055923319b71972e86b39cc77bd'
TAG='5.9.0-release'
def source_id(e):
    # Source builds report CL=0. Never accept 0 as an arbitrary version.
    # Require the exact release commit and its tag, plus clean version inputs.
    home=e.parent
    require(not (e/'Build/InstalledBuild.txt').exists() and (home/'.git').exists(),'unregistered source build')
    def git(*a):
        return subprocess.check_output(['git','--no-optional-locks','-C',str(home),*a],text=True,
                encoding='utf8',stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW,timeout=45).strip()
    require(git('rev-parse','HEAD')==RELEASE==git('rev-list','-n','1',TAG),'source release changed')
    require(not git('diff','--name-only','HEAD','--','Engine/Build/Build.version',
                    'Engine/Source/Runtime/Launch/Resources/Version.h',
                    'Engine/Source/Programs/UnrealBuildTool'),'modified engine identity')
    return dict(tag=TAG,commit=RELEASE)

def configured_root():
    if explicit:=os.environ.get('ZG_UE59_ROOT'):return Path(explicit)
    # The per-user Launcher installs alongside source builds and may have no LauncherInstalled.dat.
    # Still require the build receipt, editor, compiler, packaging and matching CL via engine_link.
    installed=Path.home()/'Epic Games'/'UE_5.9'
    if (installed/'Engine/Build/InstalledBuild.txt').is_file():
        return installed
    if (SOURCE_ROOT/'Engine/Build/Build.version').is_file():return SOURCE_ROOT
    table=load(INSTALLS)['InstallationList']if INSTALLS.is_file()else []
    known=[x for x in table if x.get('AppName')=='UE_5.9' and x.get('AppVersion','').startswith('5.9.')]
    require(len(known)==1,'no 5.9 root, set ZG_UE59_ROOT if separate')
    root=Path(known[0]['InstallLocation'])
    v=load(root/'Engine/Build/Build.version')
    require(str(v['Changelist']) in known[0]['AppVersion'],'inconsistent Epic registration')
    return root

def components(folder):
    e=Path(folder).resolve()
    if e.name!='Engine':e=e/'Engine'
    v=load(e/'Build/Build.version')
    require((v.get('MajorVersion'),v.get('MinorVersion'))==(5,9),'UE 5.9 required, refusing older engine: '+str(e))
    require(v.get('PatchVersion',-1)>=0 and 'preview'not in v.get('BranchName','').lower(),'release build required')
    spec=dict(root=str(e),version=v)
    if v.get('Changelist',-1)==0 and v.get('PatchVersion')==0:
        spec['source']=source_id(e)
    else:require(v.get('Changelist',0)>0,'unsupported source version')
    binaries=e/'Binaries'
    files={'editor':binaries/'Win64/UnrealEditor-Cmd.exe','pak':binaries/'Win64/UnrealPak.exe',
           'worker':binaries/'Win64/ShaderCompileWorker.exe','target':binaries/'Win64/UnrealEditor.target',
           'ubt':binaries/'DotNET/UnrealBuildTool/UnrealBuildTool.dll',
           'uat':binaries/'DotNET/AutomationTool/AutomationTool.dll'}
    rc=load(files['ubt'].with_suffix('.runtimeconfig.json'))['runtimeOptions']
    runtime=rc.get('framework',rc.get('frameworks',[{}])[0]).get('version',rc['tfm'].removeprefix('net'))
    family='.'.join(runtime.split('.')[:2])
    dots=[f for f in (binaries/'ThirdParty/DotNet').glob('*/win-x64/dotnet.exe') if f.parents[1].name.split('.')[:2]==family.split('.')]
    require(len(dots)==1,('Engine .NET host',family,len(dots)))
    files['dotnet']=dots[0]
    pending=[k for k,f in files.items()if not f.is_file() or not f.stat().st_size]
    return files,spec,pending

def engine_link(folder):
    files,spec,pending=components(folder)
    require(not pending,('engine incomplete',pending))
    rc=load(files['target'])
    require(rc['Platform']=='Win64' and rc['Configuration']=='Development','editor mismatch')
    for key in ['MajorVersion','MinorVersion','PatchVersion','Changelist']:
        require(rc['Version'][key]==spec['version'][key],'wrong editor receipt: '+key)
    spec['tools']={k:digest(f)for k,f in files.items()}
    return files,spec

def discover():
    return engine_link(configured_root())

def bootstrap_uat():
    """Build the official source packaging driver once after the support build."""
    private()
    tools,spec,pending=components(configured_root())
    if not pending:return discover()
    require(pending==['uat'] and 'source' in spec,('wait for editor and support tools',pending))
    source=Path(spec['root'])/'Source'
    project=source/'Programs/AutomationTool/AutomationTool/AutomationTool.csproj'
    args=[project,'-c','Development','-p','AutomationToolProjectOnly=true','-v','minimal']
    with reserve('build',timeout=600):
        compile=run('compile-uat',[tools['dotnet'],'build',*args],cwd=source)
        publish=run('publish-uat',[tools['dotnet'],'publish',*args,'--output',tools['uat'].parent,'--no-build'],cwd=source)
    files,receipt=discover()
    store(REL/'automation-tool.json',dict(engine=receipt,build=compile,publish=publish))
    return files,receipt

def private():
    ordinary()
    require(HOST.name=='ZGFirstHaul59' and HOST.resolve()==HOST and HOST.parent.resolve()==TEMP,'unexpected work root')
    stamp=HOST/'.firsthaul59'
    if not HOST.exists():
        HOST.mkdir()
        stamp.write_text(str(LAB),'utf8')
    require(stamp.is_file() and stamp.read_text('utf8')==str(LAB),'foreign UE work root')
    REL.mkdir(exist_ok=True,parents=True)
    require(REL.resolve()==REL,'unexpected evidence root')
    require(shutil.disk_usage(HOST).free>24*2**30,'insufficient temporary disk budget')

def put(file,data):
    require(file.is_relative_to(HOST) and file==file.resolve(),str(file))
    file.parent.mkdir(parents=True,exist_ok=True)
    if isinstance(data,str):data=data.encode('utf8')
    if file.exists():
        require(file.stat().st_nlink==1,'shared input: '+str(file))
        if file.stat().st_size==len(data) and file.read_bytes()==data:return
    tmp=file.with_suffix(file.suffix+'.staging59')
    with tmp.open('xb')as t:t.write(data)
    os.replace(tmp,file)

# Gameplay section fingerprint of the verified WayfarerCandidate-Windows.pak
# Config/DefaultGame.ini f7e47dd0daada26b4f78fe1830cfe2da3a15e5b6ae06d746af8f86cf1328aad6.
# Only read the five project-owned sections. Never copy an old engine ini.
GAME_SETTINGS='8e54ca0990d6a9267892971cece9c9fa0ae1f615ab84f134d1706a9bd917fc5f'
def game_sections(text):
    current=''
    part={}
    for ln in text.splitlines():
        l=ln.strip()
        if not l or l.startswith((';','#')):continue
        if l.startswith('['):current=l.strip('[]')
        elif '='in l and current.startswith('Wayfarer'):
            field,value=l.split('=',1)
            require(field not in part.setdefault(current,{}),field)
            part[current][field]=value
    return part

def check_settings(text):
    values=game_sections(text)
    actual=hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()
    require(actual==GAME_SETTINGS,'gameplay config changed, compare against the verified pack')
    return actual

def merge_settings(text):
    # The build scaffold has flight switches no longer declared at the project
    # root. The root has the newer station, UI and route prerequisites.
    before=game_sections(text)
    current=game_sections((LAB/'Config/DefaultGame.ini').read_text('utf-8-sig'))
    for name,entries in current.items():
        old=before.get(name,{})
        require(all(old.get(k,v)==v for k,v in entries.items()),'gameplay config conflict in '+name)
        missing=[k+'='+v for k,v in entries.items() if k not in old]
        if missing:text+='\n['+name+']\n'+'\n'.join(missing)+'\n'
    check_settings(text)
    return text

def staged():
    src=HOST/PLUGIN/'Source'
    return {p.relative_to(src).as_posix():digest(p)for p in src.rglob('*')if p.is_file()}

def prepare(version,twin):
    from assemble import assemble
    require(re.fullmatch(r'crossing[0-9]{3,4}',version)and iteration(version)>=170,'new candidates only')
    private()
    selected,info=assemble(version,twin,True,selection_only=True)
    project=load(TEMPLATE/PROJECT.name)
    project['EngineAssociation']=TRACK
    from native_sill import plugin as frame_plugin
    editor_only=frame_plugin(project)
    for editor_plugin in ('PythonScriptPlugin','EditorScriptingUtilities'):
        entry,=[p for p in project['Plugins'] if p['Name']==editor_plugin]
        entry.update(Enabled=True,TargetAllowList=['Editor'])
    put(PROJECT,json.dumps(project,ensure_ascii=False,indent=2)+'\n')
    plugin=PLUGIN/'WayfarerRuntime.uplugin'
    desc=load(TEMPLATE/plugin)
    require(desc['Modules']==load(LAB/plugin)['Modules'],'plugin module changed')
    desc['Plugins']=[{'Name':'ProceduralMeshComponent','Enabled':True}]
    put(HOST/plugin,json.dumps(desc,indent=2)+'\n')
    for f in (TEMPLATE/'Intermediate/Source').glob('*.cs'):
        put(HOST/f.relative_to(TEMPLATE),f.read_bytes())
    ini=TEMPLATE/'Config/DefaultEngine.ini'
    require(digest(ini)==load(OUT.parent/'TitleDeparture1002/ordinary/build/renderer-config.json')['hostBeforeSHA'],'renderer drift')
    graphics=re.sub(r'(?mi)^SecurityToken=.*$','',ini.read_text('utf-8-sig'))
    graphics+='\n[/Script/Engine.RendererSettings]\nr.Velocity.TemporalResponsiveness.Supported=1\n'
    put(HOST/'Config/DefaultEngine.ini',graphics)
    settings=(TEMPLATE/'Config/DefaultGame.ini').read_text('utf-8-sig')
    if iteration(version)>=172:settings=merge_settings(settings)
    from heritage59 import mounted
    # Dynamic asset loads in the game don't create hard references for the cooker.
    settings+='\n[/Script/UnrealEd.ProjectPackagingSettings]\n'
    for folder in sorted({k.split('/')[0]for k in mounted()}):
        require(re.fullmatch(r'[a-zA-Z_0-9]+',folder),folder)
        line=f'+DirectoriesToAlwaysCook=(Path="/Game/{folder}")'
        if line not in settings.splitlines():settings+=line+'\n'
    for folder in ('Vessels/C03','World428/Data','Industrial495/Data','Station434/Data','Slate/Wayfarer298'):
        line=f'+DirectoriesToAlwaysStageAsUFS=(Path="{folder}")'
        if line not in settings.splitlines():settings+=line+'\n'
    put(HOST/'Config/DefaultGame.ini',settings)
    src=HOST/PLUGIN/'Source'
    for k,path in selected.items():put(src/k,path.read_bytes())
    actual=staged()
    require(actual==info['inputs']and len(actual)==488,'unexpected staged production files')
    info['template']={p.relative_to(HOST).as_posix():digest(p) for p in (PROJECT,HOST/plugin,HOST/'Config/DefaultGame.ini',HOST/'Config/DefaultEngine.ini',*sorted((HOST/'Intermediate/Source').glob('*.cs')))}
    info['template'].update(editor_only)
    info['targetEngine']=TRACK
    label=version+('-fixture' if twin else '-play')
    store(REL/(label+'-source.json'),info)
    # Compare exactly what subsequent processes will read (e.g. ZONES is
    # a Python tuple, represented as an array in the on-disk contract).
    persisted=load(REL/(label+'-source.json'))
    require(persisted==json.loads(json.dumps(info,allow_nan=False)),'selection readback changed')
    return OUT/label,persisted

def finished(log,spent=''):
    """Exit code 0 proves nothing. UBT waits minutes for the engine-wide lock, and when it is
    stopped from outside (WMI Terminate, a closed job) it leaves 0 and a log that just ends."""
    text=log.read_text('ascii',errors='ignore')     # paths come in the console code page
    lines=[l.strip()for l in text.splitlines()if l.strip()]
    require([l for l in lines if l.startswith('Result:')]==['Result: Succeeded'],
            f'compiler did not finish{spent}, last line: {lines[-1]if lines else "none"}')
    return text

def run(step,cmd,cwd=HOST,*,env=None,deadline=3600,logroot=REL):
    ordinary()
    require(re.fullmatch('[a-zA-Z0-9_-]+',step),'bad label')
    logroot.mkdir(exist_ok=True,parents=True)
    out=logroot/(step+'.log')
    start=time.monotonic()
    print(step,flush=True)
    with out.open('w',encoding='utf8')as log:
        p=subprocess.run([str(c)for c in cmd],cwd=cwd,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
              env={**os.environ,'DOTNET_CLI_TELEMETRY_OPTOUT':'1','PYTHONDONTWRITEBYTECODE':'1',**(env or {})},
              timeout=deadline,creationflags=subprocess.CREATE_NO_WINDOW)
    if p.returncode:raise RuntimeError(f'{step} exited {p.returncode}, inspect {out}')
    seconds=round(time.monotonic()-start,2)
    if any(Path(str(c)).name=='UnrealBuildTool.dll'for c in cmd):finished(out,f' (exit 0 after {seconds} s)')
    return dict(exit=p.returncode,seconds=seconds,output=digest(out))

def public_compile():
    # Physical PDB roots are only for the author's debugger. Keep the normal
    # symbols locally and ship source-relative diagnostic file names instead.
    # UBT sees this response flag, so pre-profile objects are never reused.
    root=Path.home().as_posix()+'/'
    require(root==TEMP.parents[2].as_posix()+'/','unrecognised profile')
    data=b'#pragma once\n#ifdef UE_VFS_PATHS\n#undef UE_VFS_PATHS\n#define UE_VFS_PATHS ""\n#endif\n'
    name=hashlib.sha256(data).hexdigest()
    include=HOST/'Intermediate'/('PublicPaths-'+name[:12]+'.h')
    put(include,data)
    def arg(s):return ('"'+s+'"') if ' ' in s else s
    return '-CompilerArguments='+arg('/d1trimfile:'+root)+' '+arg('/FI'+include.as_posix()),name

def check_public_binary(file):
    import mmap
    with file.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
        # Scan for token stems and PEM key endings (also catches RSA and EC private key blocks).
        for marker in {str(Path.home()),Path.home().as_posix(),'Starship-Unreal-Lab','github_pat','PRIVATE KEY-----'}:
            for codec in ('utf8','utf-16le'):
                require(buf.find(marker.encode(codec))<0,'private metadata still present in build')

def identify(file,version,twin):
    """Ask the program itself. Only observers carry FirstHaulTest, and since 413 each program its own number."""
    import mmap
    with file.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as buf:
        require((buf.find('FirstHaulTest'.encode('utf-16le'))>=0)==twin,'player and observer program mixed up')
        require(iteration(version)<413 or buf.find((version+'\0').encode('utf-16le'))>=0,'program of another version')

def checked_log(log,label,exe):
    rows=[row.strip()for row in finished(log).splitlines()]
    start=[i for i,row in enumerate(rows) if row.startswith('Log file: ')]
    linked=[i for i,row in enumerate(rows)
            if re.fullmatch(r'\[\d+/\d+\] Link \[x64\] '+re.escape(exe)+r'(?:\s+\[.*\])?',row)]
    require(len(start)==len(linked)==1 and rows[start[0]].replace('\\','/').endswith('/'+label+'/ubt.log')
            and start[0]<linked[0]<rows.index('Result: Succeeded'),'incomplete or misplaced link record')

def valid_target(path,spec):
    receipt=load(path)
    require(isinstance(receipt,dict) and receipt.get('Configuration')=='Shipping' and
            receipt.get('Platform')=='Win64' and isinstance(receipt.get('Version'),dict),'wrong native binary')
    for key in ('MajorVersion','MinorVersion','PatchVersion','Changelist'):
        require(receipt['Version'].get(key)==spec['version'][key],'wrong engine binary: '+key)

def checked_inputs(info,made,version,twin):
    require(info.get('version')==version and info.get('observer') is twin and made.get('observer') is twin,
            'wrong version or observer setting')
    sources,player=info.get('inputs'),info.get('playerInputs')
    require(isinstance(sources,dict) and isinstance(player,dict) and len(sources)==488 and
            sources==made.get('inputs') and sources.keys()==player.keys(),'incomplete input manifest')
    require(all(isinstance(h,str) and re.fullmatch('[0-9a-f]{64}',h)
                for group in (sources,player) for h in group.values()),'invalid input digest')
    changed=[Path(k).name for k in player if player[k]!=sources[k]]
    expected=['WayfarerClientHUD.cpp','WayfarerGameRuntime.cpp','WayfarerRuntime.cpp'] if twin else []
    require(sorted(changed)==expected,'unexpected observer changes')
    expected_game=hashlib.sha256(repr(sorted(player.items())).encode()).hexdigest()
    require(info.get('gameSourceHash')==expected_game and info.get('targetEngine')==TRACK and
            info.get('template')==made.get('template') and info.get('engine')==made.get('engine'),
            'program inputs or engine disagree')

def proven(version,twin,certificate=None):
    """Validate the product, both receipts and UBT output even when no new build was requested."""
    require(re.fullmatch(r'crossing[0-9]{3,4}',version) and type(twin)is bool,'unexpected build label')
    label=version+('-fixture' if twin else '-play')
    target=OUT/label
    exe=target/Path(EXE).name
    log=target/'compiler-output.log'
    for p in (target/'build.json',target/'inputs.json',exe,log):
        require(p.resolve()==p and p.is_file(),'missing or redirected build file: '+p.name)
    rec,info=load(target/'build.json'),load(target/'inputs.json')
    require(isinstance(rec,dict) and isinstance(info,dict),'invalid build record')
    made,ubt=rec.get('certificate'),rec.get('ubt')
    require(isinstance(made,dict) and isinstance(ubt,dict) and rec.get('binary')==exe.name and
            rec.get('configuration')=='Shipping' and ubt.get('exit')==0,'not a completed Shipping build')
    require(certificate in (None,made) and rec.get('diffProof')==info.get('diffProof'),'made from other inputs')
    checked_inputs(info,made,version,twin)
    require(digest(log)==ubt.get('output'),'not the log of this receipt')
    checked_log(log,label,exe.name)
    require(exe.stat().st_size>2**24 and digest(exe)==rec.get('sha256')==info.get('exe'),
            'not the program of this receipt')
    identify(exe,version,twin)
    return info

def put_aside(target,why):
    """Clear the place of a build and keep what lay there. Repeating the same command is all a retry takes."""
    left=[n for n in ('build.json','inputs.json','compiler-output.log','ubt.log','ubt.json')if (target/n).is_file()]
    if not left:return
    # Not mkdtemp: its folders are closed to other accounts, and the failure is there to be read.
    spot=target/f'aside-{time.strftime("%Y%m%d-%H%M%S")}-{time.time_ns()%10**9:09d}'
    spot.mkdir()
    for name in left:os.replace(target/name,spot/name)
    store(spot/'why.json',dict(reason=f'{type(why).__name__}: {why}'))
    print(target.name,'not usable:',why,'| kept in',spot.name,flush=True)

def build(version,twin=False,check=False):
    with reserve('build',timeout=600):
        target,info=prepare(version,twin)
        print('selected',len(info['inputs']),'game',info['gameSourceHash'],'UE',TRACK,flush=True)
        if check:return
        files,spec=discover()
        certificate={'engine':spec,'template':info['template'],'inputs':info['inputs'],'observer':twin}
        public=iteration(version)>=300
        if public:
            option,fingerprint=public_compile()
            certificate['relativeDebugPaths']=fingerprint
        dst=target/Path(EXE).name
        actual=HOST/'Binaries/Win64'/dst.name
        rec=target/'build.json'
        label=version+('-fixture' if twin else '-play')
        try:
            sha=proven(version,twin,certificate)['exe']
            valid_target(actual.with_suffix('.target'),spec)
        except (OSError,KeyError,ValueError)as why:put_aside(target,why)
        else:
            # Both twins share this work root. Leave the program there that was asked for.
            put(actual,dst.read_bytes())
            require(digest(actual)==sha,'restored program changed')
            print(label,'verified cached',sha);return
        # UBT has to link again. Whatever an unfinished run leaves behind, it is not the last program.
        require(actual.resolve()==actual and not actual.is_symlink(),'unexpected native output')
        actual.unlink(missing_ok=True)
        args=[files['dotnet'],files['ubt'],APP,'Win64','Shipping',f'-Project={PROJECT}','-WaitMutex',
              '-NoHotReload','-NoUBA','-NoXGE','-NoUBTMakefiles','-MaxParallelActions=10',f'-log={target/"ubt.log"}']
        if public:args.append(option)
        try:
            log=run('compiler-output',args,logroot=target,deadline=4*3600)
            require(actual.is_file() and actual.stat().st_size>2**24,'no shipping binary')
            identify(actual,version,twin)
            if public:check_public_binary(actual)
            valid_target(actual.with_suffix('.target'),spec)
            checked_log(target/'compiler-output.log',label,dst.name)
            require(digest(target/'compiler-output.log')==log['output'],'compiler log changed')
            require(staged()==info['inputs'],'sources changed during the compile')
            require(not dst.is_symlink()and (not dst.exists()or dst.stat().st_nlink==1),'shared binary')
            shutil.copyfile(actual,dst)
            sha=digest(dst)
            require(digest(actual)==sha and sha!=load(OUT/'H86-private.json')['hashes'][EXE],'failed native copy')
            info.update(engine=spec,exe=sha)
            checked_inputs(info,certificate,version,twin)
            store(target/'inputs.json',info)
            # Commit marker last. Missing build.json always means incomplete.
            store(rec,dict(binary=dst.name,sha256=sha,certificate=certificate,ubt=log,configuration='Shipping',diffProof=info['diffProof']))
            proven(version,twin,certificate)
        except BaseException as why:
            put_aside(target,why)
            raise
        print('built',label,sha,flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['--tools']:print(bootstrap_uat()[1]['version'])
    elif not sys.argv[1:]:
        files,spec,pending=components(configured_root())
        print(spec['root'],spec.get('source',spec['version']),files['dotnet'],pending)
    else:build(sys.argv[1],'--observer'in sys.argv,'--check'in sys.argv)
