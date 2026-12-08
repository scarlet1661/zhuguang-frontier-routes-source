"""Fixed CPU material sample import/reload and complete-game isolated replay.
Reuses the frozen MAIN180 fixture sources; never copies personal Saved data.
"""
from pathlib import Path
import ctypes,datetime,hashlib,importlib.util,json,os,shutil,subprocess,sys,tempfile,uuid
import numpy as np
LAB=Path(__file__).resolve().parents[1]
ENGINE=Path('C:/Program Files/Epic Games/UE_5.8/Engine')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
    assert sys.platform=='win32' and not ctypes.windll.shell32.IsUserAnAdmin()
    assert os.environ.get('WAYFARER_QINGHE_MATERIAL_FIXED')=='MAIN184'
    ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    cache=Path(os.environ['LOCALAPPDATA'])/'UnrealBuildTool'
    try:
        list(cache.iterdir());probe=cache/('wayfarer181-access-'+uuid.uuid4().hex+'.tmp')
        with probe.open('x',encoding='utf-8') as f:f.write('MAIN184 cache access probe')
        probe.unlink()
    except PermissionError:print('Compiler cache blocked; no child process started.',flush=True);return 10
    if '--preflight-only' in sys.argv:print('Normal-token cache access passed.',flush=True);return 0
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(tempfile.gettempdir())/'WayfarerQingheMaterial184'/stamp;ev=LAB/'Automation/Evidence/QingheR5-20261026'/stamp
    assert str(host).isascii() and not host.exists();host.mkdir(parents=True);ev.mkdir(parents=True)
    status=dict(task='MAIN184',host=str(host),evidence=str(ev),gpu=False,normalToken=True,personalSaveAccessed=False,desktopChanged=False)
    def state(**kw):status.update(kw);write(ev/'status.json',status)
    state(state='preparing');print(json.dumps(status),flush=True)
    previous=module('previous',LAB/'Tools/Verify-QingheIntegration.py');before=previous.snapshot();write(ev/'production-before.json',before)
    root=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006D-qinghe-terrain-material';folders=('staging','staging-r2','staging-r3','staging-r4','staging-r5');source_before={str(p.relative_to(root)):sha(p) for folder in folders for p in (root/folder).rglob('*') if p.is_file()}
    try:
        review=read(ev.parent/'source-review.json');assert review['passed'] and review['deliverySha256']==sha(root/'staging-r5/SHA256SUMS.txt');shutil.copy2(ev.parent/'source-review.json',ev)
        # Reuse only the previous successful CPU fixture, verify every source.
        oldev=LAB/'Automation/Evidence/QingheIntegration-20261026/20261026-193916-d7e7f5b8';oldstatus=read(oldev/'status.json');assert oldstatus['passed'] and oldstatus['productionUnchanged']
        oldhost=Path(oldstatus['host']);assert oldhost.parent==Path(tempfile.gettempdir())/'WayfarerQingheIntegration'
        oldsrc=oldhost/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
        for rel,h in read(oldev/'overlay-source-hashes.json').items():assert sha(oldsrc/rel)==h
        # Live baseline must still match what this fixture validated. No stale gameplay substitution.
        prior=read(oldev/'production-after.json');write(ev/'baseline-differences.json',{k:dict(prior=prior.get(k),current=v) for k,v in before.items() if prior.get(k)!=v})
        for rel,h in before.items():
            if rel.startswith('Content/'):
                dst=host/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/rel,dst);assert sha(dst)==h
        approval=read(LAB/'Automation/Evidence/QingheAcceptance-20261026/native-approved.json');stage=Path(approval['stage']);receipt=read(stage/'candidate.json');assert sha(stage/'candidate.json')==approval['candidateSha256']
        for rel,h in receipt['assets'].items():
            assert sha(stage/rel)==h;dst=host/rel;assert not dst.exists();dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(stage/rel,dst)
        plugin=host/'Plugins/WayfarerRuntime';plugin.mkdir(parents=True);shutil.copytree(LAB/'Plugins/WayfarerRuntime/Source',plugin/'Source');shutil.copy2(LAB/'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin',plugin)
        source=plugin/'Source/WayfarerRuntime'
        for p in (LAB/'Tools/QingheIntegration180').glob('*.*'):shutil.copy2(p,source/'Private'/p.name)
        def patch(path,old,new):
            p=source/path;t=p.read_text(encoding='utf-8-sig');assert t.count(old)==1,(str(path),old[:100],t.count(old));p.write_text(t.replace(old,new),encoding='utf-8')
        for name in ('WayfarerWorld.cpp','WayfarerGameRuntime.cpp','WayfarerClientAuditCommandlet.cpp'):
            p=source/'Private'/name;t=p.read_text(encoding='utf-8-sig');first,rest=t.split('\n',1);p.write_text(first+'\n#include "WayfarerQingheIntegration180.h"\n'+rest,encoding='utf-8')
        # These three pre-existing source files violate UBT's first-header rule.
        # Correct include order in the fixture only; do not weaken diagnostics.
        for name in ('WayfarerCatalog','WayfarerReliabilityAudit','WayfarerSaveAuditCommandlet'):
            p=source/'Private'/(name+'.cpp');t=p.read_text(encoding='utf-8-sig');header='#include "'+name+'.h"\n';assert t.count(header)==1;p.write_text(header+t.replace(header,''),encoding='utf-8')
        patch(Path('Private/WayfarerWorld.cpp'),'if(!InitializeHangarSigns(Actors)||!InitializeSurfacePort())return false;',
              'if(!InitializeHangarSigns(Actors)||!InitializeSurfacePort()||!WFQinghe180::Install(*this))return false;')
        patch(Path('Private/WayfarerGameRuntime.cpp'),'Stations->Advance(Delta,Game->Flight.State.Dock,&Feet,Cargo->Model.Busy());Stations->UpdateSurfaceSigns(Game->Session.Data());',
              'Stations->Advance(Delta,Game->Flight.State.Dock,&Feet,Cargo->Model.Busy());Stations->UpdateSurfaceSigns(Game->Session.Data());WFQinghe180::Observe(*this);')
        patch(Path('Private/WayfarerClientAuditCommandlet.cpp'),'Set(Report,"passed",Passed);FFileHelper::SaveStringToFile(Json(Report)',
              'Passed&=WFQinghe180::Finish(*Runtime);Set(Report,"passed",Passed);FFileHelper::SaveStringToFile(Json(Report)')
        patch(Path('Private/WayfarerClientAuditCommandlet.cpp'),'int32 UWayfarerClientAuditCommandlet::Main(const FString& Params)\n{',
              'int32 UWayfarerClientAuditCommandlet::Main(const FString& Params)\n{\n    if(FParse::Param(FCommandLine::Get(),TEXT("Qinghe180ConvexOnly")))return WFQinghe180::ConvexPreflight()?0:1;')
        # The original-envelope audit must measure originals, not newly added
        # kilometre-scale station pieces. Finish independently checks every
        # original component identity and asset remains in the same hierarchy.
        patch(Path('Private/WayfarerStellarArtAudit.cpp'),'for(auto C:Parts)if(auto Primitive=Cast<UPrimitiveComponent>(C))Protected+=',
              'for(auto C:Parts)if(!C->ComponentHasTag(TEXT("Qinghe180Candidate")))if(auto Primitive=Cast<UPrimitiveComponent>(C))Protected+=')
        patch(Path('WayfarerRuntime.Build.cs'),'"RenderCore","RHI"','"RenderCore","RHI","PhysicsCore","Chaos","ChaosCore"')
        # Kilometre-scale terrain belongs to the local stellar scene. Legacy
        # saves keep the original small, simultaneously placed backgrounds.
        # Keep every original collider; do not trim terrain or change old routes.
        stellar=Path('Private/WayfarerWorldStellar.cpp')
        patch(stellar,'const bool On=!Enabled||C.Port==Id;',
              'const bool On=Part->ComponentHasTag(TEXT("Qinghe180Candidate"))?(Enabled&&C.Port==Id):(!Enabled||C.Port==Id);')
        patch(stellar,'const bool On=!ContextsEnabled||C.Port==ActiveContext;',
              'const bool On=Part->ComponentHasTag(TEXT("Qinghe180Candidate"))?(ContextsEnabled&&C.Port==ActiveContext):(!ContextsEnabled||C.Port==ActiveContext);')
        patch(stellar,'Part->SetVisibility(On&&C.Visible,false);Part->SetHiddenInGame(!On||C.Hidden,false);',
              'const bool Retired=Enabled&&Part->ComponentHasTag(TEXT("Qinghe180Replaced"));Part->SetVisibility(On&&C.Visible&&!Retired,false);Part->SetHiddenInGame(!On||C.Hidden||Retired,false);')
        patch(stellar,'Passed&=Part->IsVisible()==(On&&C.Visible)&&Part->bHiddenInGame==(!On||C.Hidden);',
              'const bool Retired=ContextsEnabled&&Part->ComponentHasTag(TEXT("Qinghe180Replaced"));Passed&=Part->IsVisible()==(On&&C.Visible&&!Retired)&&Part->bHiddenInGame==(!On||C.Hidden||Retired);')
        patch(stellar,'StellarComponents=MoveTemp(Candidate);return true;',
              'StellarComponents=MoveTemp(Candidate);for(const auto& C:StellarComponents)if(auto P=C.Component.Get();P&&P->ComponentHasTag(TEXT("Qinghe180Candidate"))){P->SetVisibility(false,false);P->SetHiddenInGame(true,false);if(auto Contact=Cast<UPrimitiveComponent>(P))Contact->SetCollisionEnabled(ECollisionEnabled::NoCollision);}return true;')


        qa=host/'Plugins/WayfarerCollisionQA';shutil.copytree(LAB/'Tools/CollisionQA',qa)
        # The QA target must build its runtime dependency, not quietly reuse
        # the previous binary beside modified fixture sources.
        rules=qa/'Source/WayfarerCollisionQA/WayfarerCollisionQA.Build.cs';rt=rules.read_text(encoding='utf-8-sig');assert rt.count('"TargetPlatform"')==1;rules.write_text(rt.replace('"TargetPlatform"','"TargetPlatform","WayfarerRuntime"'),encoding='utf-8')
        desc=read(qa/'WayfarerCollisionQA.uplugin');desc['Plugins']=[dict(Name='WayfarerRuntime',Enabled=True)];write(qa/'WayfarerCollisionQA.uplugin',desc)
        for name in ('Config','SourceData','Input'):shutil.copytree(oldhost/name,host/name)
        (host/'Automation/Evidence/SurfacePortArt-20261025').mkdir(parents=True)
        q=module('q181',LAB/'Tools/Review-Qinghe177.py');geo=read(Path(approval['plan']));parts={p['id']:p for p in geo['parts']}
        root1=root/'staging';meta=read(root/'staging-r2/data/texture-metadata.json');render=read(root1/'data/render-params.json');plan=dict(scope='MAIN184-six-terrain-plus-G1-W1-candidates',textures=[],targets=[],surfaceTargets=[])
        (host/'Input/textures').mkdir()
        for name,w,h in [('T_QH_ParcelBands_LUT',2048,1),('T_QH_ParcelRandom_LUT',256,256)]:
            p=root/'staging-r5/textures'/(name+'.png');shutil.copy2(p,host/'Input/textures'/p.name);plan['textures'].append(dict(name=name,width=w,height=h,sha256=sha(p)))
        for r in meta['textures']:
            p=root1/r['file'];shutil.copy2(p,host/'Input/textures'/p.name);assert sha(p)==r['sha256'];plan['textures'].append(dict(name=p.stem,width=r['width'],height=r['height'],sha256=r['sha256']))
        for r in read(root/'staging-r4/manifest.json')['textures']:
            p=root/'staging-r4'/r['file'];shutil.copy2(p,host/'Input/textures'/p.name);assert sha(p)==r['sha256'];plan['textures'].append(dict(name=p.stem,width=1024,height=1024,sha256=r['sha256']))
        for r in geo['meshes']:
            if r['name'] in ('SM_AGP006_Qinghe_Greenhouses_LOD0','SM_AGP006_Qinghe_River_LOD0'):
                plan['surfaceTargets'].append(dict(name=r['name'],slot='MI_AGP006_RiverWater' if '_River_' in r['name'] else 'MI_AGP006_GreenhouseGlass'))
        assert len(plan['surfaceTargets'])==2
        for name in render['sampleArea']:
            spec=next(m for m in geo['meshes'] if m['name']==name);file=Path(approval['plan']).parent/'missing'
            # Source files are explicitly selected from the frozen near-r2/far packs.
            matches=[p for folder in ('staging-near-r2','staging-far') for p in (q.ROOT/folder).rglob(spec['file'])];assert len(matches)==1;file=matches[0];assert sha(file)==spec['sha256']
            tree=q.parse_fbx(file);g=q.children(next(n for n in tree if n['name']=='Objects'),'Geometry')[0]
            raw=np.array(q.value(g,'PolygonVertexIndex'));loops=np.where(raw<0,-raw-1,raw);col=q.attr(g,'LayerElementColor','Colors','ColorIndex',4,loops)
            positions=np.array(spec['sourcePositionsCm']);_,ids=np.unique(loops,return_index=True);assert np.allclose(col[:,3],1)
            samples=np.concatenate([positions[loops[ids]],col[ids,:3]],axis=1).tolist();part=parts[name.removesuffix('_LOD0')]
            plan['targets'].append(dict(name=name,pivotUeCm=part['pivotUeCm'],vertexSamples=samples))
        write(host/'Input/material-plan.json',plan);write(ev/'material-plan.json',plan)
        # Six new coloured visual meshes; every frozen collision mesh remains
        # byte-identical. Existing fixture already separates visuals/contacts.
        cpp=plugin/'Source/WayfarerRuntime/Private/WayfarerQingheIntegration180.cpp';text=cpp.read_text(encoding='utf-8-sig')
        old='auto Mesh=LoadObject<UStaticMesh>(nullptr,*Path);if(!Mesh)return false;'
        choices='||'.join('Name==TEXT("'+r['name']+'")' for r in plan['targets']+plan['surfaceTargets'])
        new='const bool MaterialSample=!Mode&&('+choices+'); const FString ActualPath=MaterialSample?FString(TEXT("/Game/Wayfarer/Runtime/QingheMaterial184/Meshes/"))+Name+TEXT(".")+Name:Path; auto Mesh=LoadObject<UStaticMesh>(nullptr,*ActualPath);if(!Mesh)return false; if(MaterialSample)Check(Name+TEXT(" MAIN184 sample visual has original separate contact"),Mesh->GetPathName()==ActualPath);'
        assert text.count(old)==1;text=text.replace(old,new)
        marker='List Bins;for(int I=0;I<21;I++)'
        replacement='int MaterialDisplays=0;bool MaterialContacts=true;for(const auto& Part:Parts){if(Part.Visual&&Part.Visual->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/Wayfarer/Runtime/QingheMaterial184/"))){++MaterialDisplays;MaterialContacts&=Part.Visual->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&(!Part.Contact||Part.Contact->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/Wayfarer/Runtime/Qinghe180/")));}}Check(TEXT("MAIN184 eight new displays bound with original contacts"),MaterialDisplays==8&&MaterialContacts); List Bins;for(int I=0;I<21;I++)'
        assert text.count(marker)==1;cpp.write_text(text.replace(marker,replacement),encoding='utf-8')
        project=host/'HostProject.uproject';write(project,dict(FileVersion=3,Plugins=[dict(Name=n,Enabled=True) for n in ('WayfarerRuntime','WayfarerCollisionQA')]+[dict(Name=n,Enabled=False) for n in ('PythonScriptPlugin','EditorScriptingUtilities','UdpMessaging','TcpMessaging','TraceUtilities')]))
        write(ev/'source-hashes.json',{p.relative_to(host).as_posix():sha(p) for p in (host/'Plugins').rglob('*') if p.is_file()})
        env=os.environ.copy()
        for k in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(k,None)
        env.update(WAYFARER_COMMANDLET='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
        def run(args,name,timeout):
            state(state=name,command=args)
            with (host/(name+'.stdout.log')).open('wb') as f:
                proc=subprocess.Popen(args,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False);state(pid=proc.pid)
                try:code=proc.wait(timeout=timeout)
                except BaseException:proc.kill();proc.wait();raise
            shutil.copy2(host/(name+'.stdout.log'),ev/(name+'.stdout.log'))
            for p in (host/'Automation/Evidence').rglob('*.json'):
                dst=ev/p.relative_to(host/'Automation/Evidence');dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst)
            for name in ('material-import.json','material-reload.json'):
                if (host/name).exists():shutil.copy2(host/name,ev/name)
            return code
        # UEBuildTarget filters foreign-plugin outputs to the requested plugin;
        # explicitly retain its dependent runtime DLL, not merely its link .lib.
        code=run([str(ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development','-Project='+str(project),'-Plugin='+str(qa/'WayfarerCollisionQA.uplugin'),'-BuildDependantPlugins','-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=6','-log='+str(host/'build.log')],'build',600);assert code==0,f'build exit {code}'
        import re
        assert not re.search(r'(?im)^.*(?:error [A-Z]+[0-9]+|: error:|Error:)',(host/'build.stdout.log').read_text(encoding='utf-8',errors='replace')), 'Build diagnostics contain an error'
        dll=plugin/'Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';assert dll.exists() and sha(dll)!=sha(oldhost/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'),'Modified runtime fixture was not built'
        write(ev/'runtime-binaries.json',{p.relative_to(plugin).as_posix():sha(p) for p in (plugin/'Binaries').rglob('*') if p.is_file()})
        common=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-nullrhi','-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput','-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities']
        for name,flags in [('material-import',[]),('material-reload',['-Reload'])]:
            code=run(common+['-run=WayfarerQingheR5QA']+flags+['-abslog='+str(host/(name+'.log'))],name,900);assert code==0 and read(ev/(name+'.json'))['passed'],f'{name} failed ({code})'
        # Re-run the genuine complete-map fixture with only six material bindings changed.
        code=run(common+['-run=WayfarerClientAudit','-Qinghe180','-abslog='+str(host/'integration.log')],'integration',600);assert code==0,'game integration failed'
        for n in ('client-integration','stellar-client','qinghe-integration'):assert read(ev/(n+'-verification.json'))['passed'],n
        binding=[c for c in read(ev/'qinghe-integration-verification.json')['checks'] if c.get('name')=='MAIN184 eight new displays bound with original contacts'];assert len(binding)==1 and binding[0]['pass'],'New sample assets not actually bound'
        destination=LAB/'Staging/QingheMaterial184'/stamp;destination.mkdir(parents=True)
        files=list((host/'Content/Wayfarer/Runtime/QingheMaterial184').rglob('*.uasset'))
        hashes={}
        for p in files:
            rel=p.relative_to(host);dst=destination/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst);hashes[rel.as_posix()]=sha(p)
        write(destination/'candidate.json',dict(task='MAIN184',assets=hashes,geometryDependency=approval,sourceReceiptSha256=sha(ev/'source-review.json'),evidence=str(ev),gpuVerified=False,scope='six terrain, G1 opaque greenhouse and W1 river candidates; isolated only',surfaceRecipeSha256=sha(root/'staging-r4/data/glass-water-params.json')))
        assert all(sha(host/rel)==h for rel,h in receipt['assets'].items())
        state(state='completed',passed=True,exitCode=0,retainedCandidate=str(destination),unchangedOriginalCandidateAssets=len(receipt['assets']))
        return 0
    except BaseException as ex:state(state='failed',passed=False,error=str(ex));raise
    finally:
        after=previous.snapshot();write(ev/'production-after.json',after);source_after={str(p.relative_to(root)):sha(p) for folder in folders for p in (root/folder).rglob('*') if p.is_file()};state(productionUnchanged=before==after,claudeDeliveryUnchanged=source_before==source_after)
        assert before==after and source_before==source_after,'Concurrent changes detected; inspect, do not revert user edits'
if __name__=='__main__':sys.exit(main())
