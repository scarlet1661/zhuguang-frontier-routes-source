"""Fixed MAIN175: additive native import/reload in a fresh ASCII CPU host only."""
from pathlib import Path
import ctypes, datetime, hashlib, json, os, shutil, subprocess, sys, tempfile, uuid
import importlib.util
LAB=Path(__file__).resolve().parents[1]
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
CLOSE=ART/'ART-GP-006-main173-closeout/staging'
OUT=LAB/'Automation/Evidence/HavenCandidate-20261026'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def snapshot():
    paths=[p for p in (LAB/'Content').rglob('*') if p.suffix in ('.uasset','.umap')]
    paths += [p for p in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*') if p.is_file()]
    paths += list((LAB/'Plugins/WayfarerRuntime/Binaries/Win64').glob('*.dll'))
    return {p.relative_to(LAB).as_posix():sha(p) for p in paths}
def main():
    assert sys.platform=='win32' and not ctypes.windll.shell32.IsUserAnAdmin()
    assert os.environ.get('WAYFARER_HAVEN_FIXED')=='MAIN175'
    spec=importlib.util.spec_from_file_location('previous_fixed_fixture',LAB/'Tools/Verify-StellarCollision.py')
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(tempfile.gettempdir())/'WayfarerHavenQA'/stamp
    assert str(host).isascii() and not host.exists()
    evidence=OUT/stamp;evidence.mkdir(parents=True);host.mkdir(parents=True);(host/'Input').mkdir()
    status=dict(task='MAIN175',host=str(host),evidence=str(evidence),state='preparing',gpu=False,normalToken=True,personalSaveAccessed=False,desktopChanged=False)
    def state(**kw):status.update(kw);write(evidence/'status.json',status)
    state();print(json.dumps(status),flush=True)
    before=snapshot();write(evidence/'production-before.json',before)
    try:
        inventory=[old.verify_package(CLOSE)];install=read(CLOSE/'install-set.json')
        plan=dict(scope='MAIN175-formal-haven-isolated',meshes=[],parts=[],materials={},sockets={})
        for member in install['members']:
            root=CLOSE/member['path'];inventory.append(old.verify_package(root));assert sha(root/'manifest.json')==member['manifestSha256']
            m=read(root/'manifest.json');proxies=read(root/'data/collision_proposals.json');byid={x['id']:x for x in proxies}
            for name,recipe in m['materials'].items():
                normalized={k:recipe[k] for k in ('baseColorLinear','roughness','metallic')}
                # Imported as a conservative steady-light candidate. Blender preview
                # strength is not a physically calibrated UE intensity contract.
                normalized['engineEmissionLinear']=recipe.get('emissiveColorLinear',[0,0,0])
                if name in plan['materials']:assert plan['materials'][name]==normalized
                plan['materials'][name]=normalized
            for p in m['parts']:
                plan['parts'].append(dict(id=p['id'],pivotUeCm=p['pivotUeCm'],collisions=[byid[x] for x in p['collisionIds']]))
                for lod in p['lods']:
                    source=root/lod['fbxFile'];assert sha(source)==lod['fbxSha256'];name=source.stem;shutil.copy2(source,host/'Input'/source.name)
                    plan['meshes'].append(dict(name=name,file=source.name,sha256=sha(source),triangles=lod['triangleCount'],slots=lod['materialSlots'],min=lod['boundsLocalUeCm'][0],max=lod['boundsLocalUeCm'][1]))
                if 'sockets' in p and p['sockets']:
                    assert p['id']=='SM_AGP006_Haven_Berth07Marker' and p['pivotUeCm']==[0,0,0]
                    plan['sockets']={k.removeprefix('SOCKET_'):v for k,v in p['sockets'].items()}
        assert len(plan['meshes'])==35 and len(plan['parts'])==21 and len(plan['materials'])==11 and len(plan['sockets'])==2
        assert sum(len(x['collisions']) for x in plan['parts'])==537
        contract=read(LAB/'SourceData/StellarEnvironment168/contract.json');site=next(x for x in contract['places'] if x['id']=='haven')
        plan.update(hull=site['hullBlenderM'],route=site['automaticDeparturePolylineBlenderM'])
        write(host/'Input/haven-plan.json',plan);write(evidence/'plan.json',plan);write(evidence/'package-integrity.json',inventory)
        parent=LAB/'Content/Wayfarer/Materials/M_PBR.uasset';dest=host/parent.relative_to(LAB);dest.parent.mkdir(parents=True);shutil.copy2(parent,dest)
        plugin=host/'Plugins/WayfarerCollisionQA';shutil.copytree(LAB/'Tools/CollisionQA',plugin)
        project=host/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name='WayfarerCollisionQA',Enabled=True)]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
        env=os.environ.copy()
        for key in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(key,None)
        env.update(WAYFARER_COMMANDLET='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
        def run(args,name,timeout):
            state(state=name,command=args)
            with (host/(name+'.stdout.log')).open('wb') as f:
                proc=subprocess.Popen(args,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False);state(pid=proc.pid)
                try:code=proc.wait(timeout=timeout)
                except BaseException:proc.kill();proc.wait();raise
            shutil.copy2(host/(name+'.stdout.log'),evidence/(name+'.stdout.log'))
            return code
        build=[str(ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(project),'-Plugin='+str(plugin/'WayfarerCollisionQA.uplugin'),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8','-log='+str(host/'build.log')]
        code=run(build,'build',600);assert code==0,f'build exit {code}'
        command=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-run=WayfarerHavenQA','-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
        for name,extra in [('import',[]),('reload',['-Reload'])]:
            code=run(command+extra+['-abslog='+str(host/(name+'.log'))],name,360)
            report=host/('haven-'+name+'.json')
            if report.exists():shutil.copy2(report,evidence/report.name)
            assert code==0,f'{name} exit {code}'
            assert read(report)['passed']
        # All candidate artifacts are confined to the newly created host.
        assets={p.relative_to(host).as_posix():sha(p) for p in (host/'Content').rglob('*.uasset')}
        write(evidence/'candidate-assets.json',assets);assert len(assets)==68,len(assets)
        stage=LAB/'Staging/Haven175'/stamp
        assert not stage.exists()
        stage.mkdir(parents=True)
        # Retain only new candidate assets, never overwrite the copied baseline parent.
        shutil.copytree(host/'Content/Wayfarer/Runtime/Haven175',stage/'Content/Wayfarer/Runtime/Haven175')
        staged={p.relative_to(stage).as_posix():sha(p) for p in stage.rglob('*.uasset')}
        assert len(staged)==67
        write(stage/'candidate.json',dict(task='MAIN175',sourceEvidence=str(evidence),assets=staged,
              planSha256=sha(evidence/'plan.json'),state='CPU-candidate-only-not-installed',parentSha256=sha(parent),
              requiredNext=['current-game-world and mechanisms integration','GPU text seams and LOD acceptance']))
        state(state='completed',passed=True,exitCode=0,assetCount=len(assets),retainedCandidate=str(stage))
        return 0
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:
        after=snapshot();write(evidence/'production-after.json',after);unchanged=before==after
        state(productionUnchanged=unchanged)
        assert unchanged,'Production changed during isolated QA; inspect concurrent edits without reverting them'
if __name__=='__main__':sys.exit(main())
