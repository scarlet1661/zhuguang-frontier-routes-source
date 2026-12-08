"""Mount a private cavern into an isolated copy of the released client and fly the original route."""
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
host = lab/'Automation/Work/Release382Assets'
base = lab/'Automation/Evidence/OreBin611/normal'
study = lab/'Automation/Evidence/RockStation613'
out = study/'lighting-study'
out.mkdir(exist_ok=True)
sys.path.insert(0,str(lab/'Tools'))
from Workflow.resource_budget import acceptance_session, reserve
from Workflow.restore_retired_files import program_source
spec = importlib.util.spec_from_file_location('cavern_guard',lab/'Tools/World279/native.py')
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)
engine = guard.base.ENGINE/'Binaries/Win64'
project = str(host/'HostProject.uproject')
relative = Path('World428/Cavern613/SM_Cavern613Study')
exe = Path('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')

def read(path):
    return json.loads(path.read_bytes())

def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def run_tool(args,cwd,name,folder,env=None):
    guard.guard.require_no_authorization(guard.guard.processes(),folder/'authorization.json',0)
    code = guard.hidden(args,cwd,env or dict(os.environ),name,folder)
    if code:
        raise RuntimeError(f'{name} exit {code}, see {folder}/{name}.log')

def asset():
    guard.idle(host)
    args=[str(engine/'UnrealEditor-Cmd.exe'),project,'-run=pythonscript',
          '-script='+str(Path(__file__).with_name('cavern_asset.py')),*guard.FLAGS]
    with reserve('texture',timeout=60):
        run_tool(args,host,'create',out,dict(os.environ,WF_CAVERN613_LAB=str(lab),WAYFARER_COMMANDLET='1'))
    assert (out/'asset.json').is_file()

def bundle(study_out=out, mesh_path=relative, cook_root='Cavern613Cook', *, assembly=None, extra_assets=(), assets_only=False, environment_layout=None, assembly_mount='World428/Data/assembly.json', container_name='Cavern613_P'):
    if environment_layout is not None and (not assets_only or assembly is not None):
        raise ValueError('Use the environment layout only with a private mesh bundle')
    guard.idle(host)
    asset_info=read(study_out/'asset.json')
    if assembly is None and not assets_only:
        assert asset_info['meshInput']==digest(study/'north-query-study-cm.json')
    bundle=study_out/'bundle'
    bundle.mkdir(exist_ok=True)
    assert not (bundle/'files.json').exists()
    work=lab/'Automation/Work'/cook_root
    cooked=work/'Windows'
    args=[str(engine/'UnrealEditor-Cmd.exe'),project,'-run=Cook','-TargetPlatform=Windows',
          '-Map='+'+'.join([asset_info['asset'],*extra_assets]),'-OutputDir='+str(work/'[Platform]'),'-NoZenStore','-unversioned','-nop4',*guard.FLAGS]
    if asset_info.get('cookSinglePackageNoRefs'):
        args.append('-CookSinglePackageNoRefs')
    if not (bundle/'cook-safety.json').exists() or read(bundle/'cook-safety.json')['exitCode']:
        with reserve('cook'):
            run_tool(args,host,'cook',bundle,dict(os.environ,WAYFARER_COMMANDLET='1'))
    content=cooked/'HostProject/Content'
    assets=[mesh_path,*map(Path,asset_info.get('privateDependencies',[])),*(Path(p[6:]) for p in extra_assets)]
    files=[]
    for rel in assets:
        parts=sorted((content/rel.parent).glob(rel.name+'.*'))
        assert {p.suffix for p in parts} >= {'.uasset','.uexp'},parts
        files.extend(parts)
    if assembly is None and not assets_only:
        original=read(base/'packaged-world/review.json')['actual']
        assert digest(Path(original['path']))==original['sha256']
        table=read(Path(original['path']))
        rows={row['id']:row for row in table['pieces']}
        rock=rows['belt_mine/foundation574/rock00']
        rock.update(asset=asset_info['asset'],xAxisUe=[0,-1,0],yAxisUe=[1,0,0])
        points=read(study/'north-query-study-cm.json')['replacement']['vertices']
        rock['boundsUeCm']=[[fn(a[i] for a in points) for i in range(3)] for fn in (min,max)]
        old=rows['belt_mine/007']
        depth=[0,0,-6000]
        old['boundsUeCm']=[[depth[i]+.001*(x-old['locationUeCm'][i]) for i,x in enumerate(end)] for end in old['boundsUeCm']]
        old.update(locationUeCm=depth,scale=.001)
    else:
        table=assembly
    table_file=bundle/'assembly.json'
    if not assets_only:
        write(table_file,table)
    def mapping(src,mount):return f'"{src}" "../../../{mount}"'
    io=bundle/'io.txt'
    pak=bundle/'pak.txt'
    io.write_text('\n'.join(mapping(p,'HostProject/Content/'+p.relative_to(content).as_posix()) for p in files)+'\n','utf8')
    entries=[mapping(p,'WayfarerCandidate/Content/'+p.relative_to(content).as_posix()) for p in files]
    if not assets_only:
        entries.append(mapping(table_file,'WayfarerCandidate/Content/'+assembly_mount))
    if environment_layout is not None:
        entries.append(mapping(environment_layout,'WayfarerCandidate/Content/World428/Data/environment571.json'))
    pak.write_text('\n'.join(entries)+'\n','utf8')
    name=container_name
    commands=bundle/'commands.txt'
    commands.write_text(f'-Output="{bundle/(name+".utoc")}" -ContainerName={name} -ResponseFile="{io}"\n','utf8')
    tool=str(engine/'UnrealPak.exe')
    meta=cooked/'HostProject/Metadata'
    opts=['-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0']
    with reserve('cook'):
        run_tool([tool,project,'-CreateGlobalContainer='+str(bundle/'global.utoc'),'-CookedDirectory='+str(cooked),
                  '-Commands='+str(commands),'-ScriptObjects='+str(meta/'scriptobjects.bin'),
                  '-PackageStoreManifest='+str(meta/'packagestore.manifest'),*opts],host,'iostore',bundle)
        run_tool([tool,str(bundle/(name+'.pak')),'-Create='+str(pak),*opts],host,'pak',bundle)
    write(bundle/'files.json',{p.name:digest(p) for p in [bundle/(name+suffix) for suffix in ('.pak','.utoc','.ucas')]})

@acceptance_session()
def capture(observer, *, binary=None, folder=None, bundle_dir=None,height=720,seed=None,base_version=611,base_content_only=False,view_distance_scale=None, fixed_step=False, expected_rock_triangles=None, expected_images=None, distribution_check=None, shipping_symbols=None):
    sources={611:base,615:lab/'Automation/Evidence/Cavern615/normal',618:lab/'Automation/Evidence/ServiceLOD618/normal',
             619:lab/'Automation/Evidence/Gantry618/normal',624:lab/'Automation/Evidence/Mouth624/normal',
             661:lab/'Automation/Evidence/StarMap661/normal',665:lab/'Automation/Evidence/Foreground665/normal',
             668:lab/'Automation/Evidence/Beacon666/normal',695:lab/'Automation/Evidence/Spot695/normal',
             698:lab/'Automation/Evidence/Access698/normal',701:lab/'Automation/Evidence/YardBoom701/normal-r2',
             711:lab/'Automation/Evidence/Berth711/normal',712:lab/'Automation/Evidence/BenchLight712/normal',
             713:lab/'Automation/Evidence/Notch713/normal',714:lab/'Automation/Evidence/Cluster714/normal',
             715:lab/'Automation/Evidence/BinFold715/normal',716:lab/'Automation/Evidence/Counter716/normal',
             717:lab/'Automation/Evidence/DoorFrame717r1/normal',718:lab/'Automation/Evidence/Mechanisms718/normal-r1',
             720:lab/'Automation/Evidence/DeskHint720/normal',721:lab/'Automation/Evidence/CoolingService721/normal',
             722:lab/'Automation/Evidence/RobotDispatch722/normal',
             723:lab/'Automation/Evidence/RobotDispatch723/normal-r1',724:lab/'Automation/Evidence/MotherRock724/normal',
             725:lab/'Automation/Evidence/Distribution725/normal-r1',726:lab/'Automation/Evidence/CabinetType726/normal',
             727:lab/'Automation/Evidence/Circuit16/normal',
             729:lab/'Automation/Evidence/RobotDispatch729/normal',730:lab/'Automation/Evidence/K01Frames730/normal',
             731:lab/'Automation/Evidence/ServiceHeader731/normal',737:lab/'Automation/Evidence/PumpCore737/normal',
             738:lab/'Automation/Evidence/PumpCore738r3/normal',739:lab/'Automation/Evidence/PumpStation739/normal',
             740:lab/'Automation/Evidence/IndustrialSample740/normal',
             741:lab/'Automation/Evidence/PumpShoulder741/normal',742:lab/'Automation/Evidence/PumpFlanges742/normal',
             744:lab/'Automation/Evidence/LockerDrawer744/normal',
             745:lab/'Automation/Evidence/LockerWorktop745/normal',
             746:lab/'Automation/Evidence/LockerDisplay746/normal',
             754:lab/'Automation/Evidence/RobotDispatch754/normal',
             755:lab/'Automation/Evidence/BunkCurtain755/normal',
             782:lab/'Automation/Evidence/K01Bunk782/normal',786:lab/'Automation/Evidence/K01Bedding786/normal',
             808:lab/'Automation/Evidence/K01Berth808/normal',809:lab/'Automation/Evidence/K01Galley809/normal',
             820:lab/'Automation/Evidence/K01GalleyDining820/normal',821:lab/'Automation/Evidence/VesselSwitch821/normal'}
    release=read(sources[base_version]/'static.json')
    assert release['passed'] and release['version']==base_version and not release['testOnly']
    arrival=observer=='RockC579'
    frame='near-exterior-after.png' if arrival else 'berth-wide-after.png'
    if folder is None:
        folder=out/'720'/('approach' if arrival else 'berth')
    folder.mkdir(exist_ok=True,parents=True)
    assert not (folder/'client-safety.json').exists()
    builds=lab/'Builds'
    with tempfile.TemporaryDirectory(dir=builds,prefix='Cavern613-test-') as td:
        clone=Path(td).resolve()
        assert clone.parent==builds and not clone.is_symlink()
        for name,wanted in release['hashes'].items():
            rel=Path(name)
            assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','playerdata','userdata'} & {p.lower() for p in rel.parts}
            if len(rel.parts)==1:continue
            src=Path(release['root'])/rel
            if shipping_symbols is not None and rel == exe.with_suffix('.pdb'):
                src=Path(shipping_symbols)
            assert digest(src)==wanted,name
            target=clone/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            if rel==exe and binary is not None:
                shutil.copy2(binary,target)
            else:
                os.link(src,target)
        paks=clone/'WayfarerCandidate/Content/Paks'
        bundle=bundle_dir or out/'bundle'
        assert not (base_content_only and bundle_dir is not None)
        additions={} if base_content_only else read(bundle/'files.json')
        for name,wanted in additions.items():
            source=program_source(bundle,bundle/name,wanted)
            assert digest(source)==wanted and not (paks/name).exists()
            shutil.copy2(source,paks/name)
        key=uuid.uuid4().hex
        fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+key)
        userdir=fixture/'UserData'
        config=userdir/'Saved/Config/Windows'
        config.mkdir(parents=True)
        settings='[SystemSettings]\nt.MaxFPS=30\n'
        if view_distance_scale is not None:
            settings+=f'r.ViewDistanceScale={float(view_distance_scale)}\n'
        (config/'Engine.ini').write_bytes(settings.encode('ascii'))
        if observer=='LockerDisplay746Restore':
            assert seed and seed.name=='campaign-unreal.json'
            shutil.copy2(seed,fixture/seed.name)
            assert digest(seed)==digest(fixture/seed.name)
            write(folder/'resume-input.json',dict(source=str(seed),sha256=digest(fixture/seed.name)))
        else:
            shutil.copy2(seed or lab/'Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json',fixture/'crew-seed.json')
        assert height in (720,1080)
        phase={'RobotDuty':81,'RobotDispatch722':104,'Hall501':126,'CargoBuckle':110,'Cabinet725':110,'Distribution725':110,'Doorways730':110,'PumpCore737':110,'PumpCore737Restore':110,'LockerDrawer744':110,'LockerDisplay746':110,'LockerDisplay746Restore':110}.get(observer,108)
        if observer=='BunkDoors782':
            phase=110
        if observer=='K01CoreDeparture982':
            assert seed and binary and bundle_dir and distribution_check
            phase=110
        args=[str(clone/exe),'-WayfarerPackageAudit','-WayfarerAuditId='+key,f'-WayfarerAuditPhase={phase}','-Wayfarer'+observer,
              '-UserDir='+str(userdir),'-RenderOffScreen','-windowed','-ForceRes',f'-ResX={height*16//9}',f'-ResY={height}',
              '-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver']
        if observer in ('Beacon666','YardBoom701','RockRelease724'):
            args.append('-WayfarerCavern615')
        if observer in ('LockerDrawer744','LockerDisplay746'):
            args.append('-WayfarerPumpCore737')
        elif observer=='LockerDisplay746Restore':
            args.append('-WayfarerPumpCore737Restore')
        station_review = (observer=='PumpCore737' and base_version>=739
                          and ((base_content_only and binary is None) or expected_images==['pump-ready.png','pump-withdraw.png']))
        if station_review:
            args.append('-WayfarerPumpStation739')
        if observer=='Hall501':
            args.append('-WayfarerDisplay494')
            if base_version==740:
                args.append('-WayfarerSampleRack740')
        if observer in ('Doorways730','K01CoreDeparture982'):
            assert binary is not None and bundle_dir is not None
            args.append('-WayfarerDistribution725')
        if observer=='CoolingService':
            args.append('-WayfarerDetail510')
        if fixed_step:
            args.extend(('-UseFixedTimeStep','-FPS=60'))
        if expected_rock_triangles is not None:
            args.append(f'-WayfarerRockTriangles={int(expected_rock_triangles)}')
        if observer=='BeaconMotion':
            args.extend(('-WayfarerCavern615','-WayfarerBeacon666'))
        if observer in ('QuantumOnly542','Route551'):
            args.append('-WayfarerRoute527')
        if base_version>=695 and observer=='Canopy657':
            args.append('-WayfarerServiceLamp692')
        try:
            run_tool(args,clone,'client',folder)
        finally:
            for p in fixture.iterdir():
                if p.is_file() and p.suffix in ('.png','.json'):shutil.copy2(p,folder/p.name)
            for p in (userdir/'Saved/Logs').glob('*.log'):shutil.copy2(p,folder/p.name)
            for crash in (userdir/'Saved/Crashes').glob('*/CrashContext.runtime-xml'):
                import xml.etree.ElementTree as ET
                fields=ET.parse(crash).find('RuntimeProperties')
                if fields is not None:
                    write(folder/'client-crash.json',{key:fields.findtext(key) for key in ('ErrorMessage','PCallStack')})
    d=read(folder/f'phase-{phase}.json')
    m=d['presentationMetrics']
    assert d['passed'] and m['passed']
    assert not any(d[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    if observer=='C00Manual713':
        assert base_version in (713,714) and m['normalEntry'] and all(r['passed'] for r in m['cases'])
        if binary is None:
            assert base_content_only and m['test']==('cluster-manual-713' if base_version==714 else 'C00-manual-713')
        else:
            assert not base_content_only and bundle_dir is not None and m['test']=='cluster-manual-713'
        return
    if observer=='Console603' and m.get('test')=='C00-private-manual':
        assert m['normalEntry'] and {r['case'] for r in m['cases']}=={'throughSky','leftWall','rightWall','backWall'} and all(r['passed'] for r in m['cases'])
        return
    if observer=='RobotDuty':
        assert all(c['passed'] for c in m['checks'])
        assert m['travelCm']>1000 and min(m[k] for k in ('movingFrames','foldedFrames','frozenFrames'))>0
        return
    assert m['normalEntry']
    if observer=='BunkDoors782':
        assert m['normalSessionUnchanged'] and m['bothDoorsReturned']
        assert [s['file'] for s in m['samples']]==['closed.png','right-open.png','aisle.png']
    elif observer=='LockerDisplay746Restore':
        assert m['currentState']['spare'] and m['currentState']['economy']['pump_issued'] and not m['samples']
    elif observer in ('LockerDrawer744','LockerDisplay746'):
        assert [s['file'] for s in m['samples']]==['locker-closed.png','locker-open-stock.png','locker-open-issued.png']
        assert m['samples'][1]['rackVisible'] and not m['samples'][2]['rackVisible']
    elif observer in ('PumpCore737','PumpCore737Restore'):
        expected=['reopened.png'] if observer.endswith('Restore') else ['rack-stock.png','locker-terminal.png','rack-issued.png','pump-ready.png','pump-withdraw.png','pump-insert.png','pump-locked.png']
        if station_review:
            expected=['pump-ready.png','pump-withdraw.png']
        assert [s['file'] for s in m['samples']]==expected
    elif observer=='Doorways730':
        assert m['normalSessionUnchanged'] and m['fixedFrames730']
        assert [s['file'] for s in m['samples']]==['cargo.png','cockpit.png','boarding.png']
    elif observer=='K01CoreDeparture982':
        assert m['actualThrust'] and not m['finalState']['flight']['dock']
        assert [s['file'] for s in m['samples']]==expected_images
        distribution_check(m)
    elif observer=='Distribution725':
        assert m['normalSessionUnchanged']
        if distribution_check is None:
            assert m['defaultCabinet']
        else:
            distribution_check(m)
        assert [s['file'] for s in m['samples']]==(expected_images if expected_images is not None else ['aisle.png','service.png'])
    elif observer=='Cabinet725':
        assert m['normalSessionUnchanged'] and [s['file'] for s in m['samples']]==['aisle-stock.png','aisle-new.png','service-stock.png','service-new.png']
    elif observer=='CargoBuckle':
        assert m['normalSessionUnchanged'] and m['transferChecked']
        assert [s['file'] for s in m['samples']]==['aisle-stock.png','aisle-sample.png','close-stock.png','close-sample.png']
    elif observer=='CoolingService':
        assert m['installedAssets'] and m['meshesRestored'] and m['cabinetBindings']['mesh']
        assert [s['file'] for s in m['samples']]==['aisle.png','service.png']
    elif observer=='Hall501':
        assert m['fixedObservers'] and m['noTransactions']
        views=('entry','counter') if base_version==740 else ('entry','counter','berth')
        assert [s['file'] for s in m['samples']]==['industrial-hall-'+s+'.png' for s in views]
        if base_version==740:
            assert m['counterQuote']['ok'] and m['counterQuote']['total']>0
    elif observer=='Console603' and m.get('test')=='K01-caster-pair':
        assert m['restored'] and [r['file'] for r in m['samples']]==['left-current.png','left-casters-off.png']
    elif observer=='YardBoom701':
        assert m['reason']=='yard threshold pair' and [s['file'] for s in m['samples']]==['mouth.png','mouth-stock.png']
    elif observer=='Canopy657':
        assert m['otherPortAndTransitClear'] and [s['file'] for s in m['samples']]==['haven-glass.png']
    elif observer=='QuantumOnly542':
        assert m['arrived'] and m['naturalTime']
        assert [s['file'] for s in m['samples']]==['quantum-cockpit.png','quantum-exterior.png']
        assert all(s['phase']=='cruise' and s['fx']['fxVisible']>0 for s in m['samples'])
    else:
        assert m['arrived']
    ordinary=base_content_only and binary is None and view_distance_scale is None
    images=[s for s in m['samples'] if s['file']==frame or binary is not None or observer in ('Beacon666','Hall501','Cavern615','Distribution725') or ordinary or station_review]
    write(folder/'captures.json',dict(testOnly=not ordinary,installed=False,
          clientSha256=digest(binary) if binary is not None else release['hashes'][exe.as_posix()],
          images={s['file']:digest(folder/s['file']) for s in images},samples=images))

def voyage():
    if not (out/'bundle/files.json').exists():
        bundle()
    for name,mode in (('approach','RockC579'),('berth','OreBin611')):
        if not (out/'720'/name/'captures.json').exists():
            capture(mode)

if __name__=='__main__':
    original=guard.guard.processes
    def processes():
        if (lab/'Automation/stop-shipping-acceptance').exists():raise RuntimeError('Acceptance stopped by user')
        return original()
    guard.guard.processes=processes
    {'asset':asset,'bundle':bundle,'voyage':voyage,'approach':lambda:capture('RockC579'),'berth':lambda:capture('OreBin611')}[sys.argv[1]]()
