"""Cook the normal game once. Retain both established save locations and the previous program."""
import ctypes,importlib.util,os,shutil,sys,tempfile
from contextlib import contextmanager
from pathlib import Path

TOOLS=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(TOOLS/'Flight275'))
import playable
from playable import LAB,E,HOST,SOURCE,read,write,sha
sys.path.insert(0,str(TOOLS))
from Workflow.resource_budget import reserve
from Workflow.incremental_build import OrdinaryCache, restore_input, times

OUT=E/'Workbench300-release-r2/normal'
DEST=LAB/'Builds/Wayfarer-Playable-300-r2'
def paths():return HOST,DEST

@contextmanager
def staged_inputs(version, *, isolated_sources=None):
    """Use the same guarded inputs for ordinary releases and build-only probes."""
    assert playable.guard.normal_token(playable.guard.kernel.GetCurrentProcess())
    assert not DEST.exists()
    base=read(E/'World279-20261101/plan.json')
    assert HOST==Path(base['host']) and playable.candidate.hashes(HOST)==base['hostCode']
    playable.idle()
    source=playable.candidate.hashes(LAB)
    changes={HOST/SOURCE/name:(LAB/SOURCE/name).read_bytes() for name in source}
    for name, candidate in (isolated_sources or {}).items():
        if name not in source:
            # An isolated mesh driver can bring its own local C++ header.
            # Stage it with the same recovery journal as every replaced input.
            rel=Path(name)
            allowed=rel.parent in (Path('WayfarerRuntime/Public'),Path('WayfarerRuntime/Private'))
            if not (allowed and rel.suffix=='.h' and rel.name==candidate.name and
                    candidate.resolve().is_relative_to((E).resolve()) and not (HOST/SOURCE/rel).exists()):
                raise ValueError('Unknown staged source: '+name)
        changes[HOST/SOURCE/name]=candidate.read_bytes()
        source[name]=sha(candidate)
    # The entry module/target rules are fixed host inputs, but also need a fresh
    # timestamp after another tool rebuilt this shared host with different code.
    changes.update({p:p.read_bytes() for p in (HOST/'Source').rglob('*') if p.is_file()})
    # The portable entry (including its inner EXE) uses its established package-local save.
    # Only the installed desktop shortcut opts into its original -UserDir / ProjectSavedDir.
    store=HOST/SOURCE/'WayfarerRuntime/Private/WayfarerSaveStore.cpp'
    target=b'FPaths::ProjectSavedDir()/TEXT("WayfarerRuntime/campaign-unreal.json")'
    raw=(LAB/store.relative_to(HOST)).read_bytes()
    assert raw.count(target)==1
    include=b'#include "WayfarerSaveStore.h"'
    assert raw.count(include)==1
    changes[store]=raw.replace(include,include+b'\n#include "Misc/CommandLine.h"').replace(target,b'(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDesktopProfile"))?'+target+b':FPaths::ProjectDir()/TEXT("PlayerData/campaign-unreal.json"))')
    if version>=555:
        # The ordinary host intentionally retains unrelated historical config.
        # Stage this exact new shader capability as well as the private material.
        key=b'r.Velocity.TemporalResponsiveness.Supported=1'
        source_engine=LAB/'Config/DefaultEngine.ini'
        assert source_engine.read_bytes().count(key)==1
        engine=HOST/'Config/DefaultEngine.ini'
        changes[engine]=engine.read_bytes()+b'\n[/Script/Engine.RendererSettings]\n'+key+b'\n'
        write(OUT/'renderer-config.json',dict(sourceSHA=sha(source_engine),hostBeforeSHA=sha(engine),temporalSupport=1,scope='Only opt-in temporal responsiveness capability added to ordinary host'))
    config=HOST/'Config/DefaultGame.ini' 
    assert sha(config)==base['config']
    changes[config]=config.read_bytes()+b'\n[WayfarerInterface]\nInstrumentFirst=True\nProgressiveTrade=True\nWorkbenches=True\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysStageAsUFS=(Path="Slate/Wayfarer298")\n'
    robot=LAB/'Content/Robot239'
    if robot.is_dir():
        changes[config]+=b'+DirectoriesToAlwaysCook=(Path="/Game/Robot239")\n'
        support=read(E/'RobotShipping245-20261030/cpu-buffers-assets.json')
        moving=(LAB/'Config/RobotMovingSupport.txt').read_text('utf8').splitlines()
        for f in [*robot.rglob('*.uasset'),*(LAB/name for name in (*support,*moving))]:
            changes[HOST/f.relative_to(LAB)]=f.read_bytes()
    contact=LAB/'Content/InterceptorP2'
    if contact.is_dir():
        changes[config]+=b'+DirectoriesToAlwaysCook=(Path="/Game/InterceptorP2")\n'
        for f in contact.rglob('*.uasset'):changes[HOST/f.relative_to(LAB)]=f.read_bytes()
    for name in ('Turret250','Turret251'):
        folder=LAB/'Content'/name/'Meshes'
        if folder.is_dir():
            changes[config]+=f'+DirectoriesToAlwaysCook=(Path="/Game/{name}/Meshes")\n'.encode()
            for f in folder.glob('SM_K01Def_*.uasset'):changes[HOST/f.relative_to(LAB)]=f.read_bytes()
    for f in (LAB/'Content/Slate/Wayfarer298').iterdir():changes[HOST/f.relative_to(LAB)]=f.read_bytes()
    streak=Path('Content/Flight237/Materials/M_FX_Streak.uasset')
    changes[HOST/streak]=(LAB/streak).read_bytes()
    if version>=537:
        quantum=read(E/'Quantum537/native/assets.json')
        assert quantum['passed'] and quantum['importedAndReopened'] and len(quantum['assets'])==6
        if version>=542:
            edge=read(E/'Quantum542/native/assets.json')
            assert edge['passed'] and edge['importedAndReopened'] and set(edge['assets'])=={'Content/Flight237/Materials/M_FX_Sheath.uasset'}
            quantum['assets'].update(edge['assets'])
        for name,digest in quantum['assets'].items():
            rel=Path(name)
            assert rel.parent.as_posix()=='Content/Flight237/Materials' and rel.name.startswith('M_FX_') and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()

    if version>=330:
        changes[config]+=b'+DirectoriesToAlwaysCook=(Path="/Game/Plume330")\n'
        for name in ('SM_GP008_ThrustCone','T_GP008_thrust','M_K01_Exhaust'):
            rel=Path('Content/Plume330')/(name+'.uasset')
            changes[HOST/rel]=(LAB/rel).read_bytes()
    if version>=331:
        changes[config]+=b'+DirectoriesToAlwaysCook=(Path="/Game/Locker331")\n'
        locker=list((LAB/"Content/Locker331").glob("*.uasset"))
        assert len(locker)==9
        for f in locker:changes[HOST/f.relative_to(LAB)]=f.read_bytes()
    if version>=333:
        level=Path('Content/Wayfarer/Maps/WayfarerPlay.umap')
        receipt=read(E/'Inset333/map-install.json')
        assert sha(LAB/level)==receipt['after']
        changes[HOST/level]=(LAB/level).read_bytes()
        for name,digest in receipt['assets'].items():
            f=Path('Content/Inset333')/name
            assert sha(LAB/f)==digest
            changes[HOST/f]=(LAB/f).read_bytes()
    if version>=343:
        from configparser import ConfigParser
        profile=ConfigParser(strict=False,interpolation=None)
        profile.read(LAB/'Config/DefaultGame.ini',encoding='utf-8-sig')
        enabled=profile.getboolean('WayfarerFlightExperience','DriveDamageCandidate')
        changes[config]+=f'\n[WayfarerFlightExperience]\nDriveDamageCandidate={enabled}\n'.encode()
        if version>=403:
            pursuit=profile.getboolean('WayfarerFlightExperience','FreightPursuitCandidate')
            changes[config]+=f'FreightPursuitCandidate={pursuit}\n'.encode()
    if version>=382:
        assets=read(E/'Review382/asset-install.json')
        assert assets['installed']
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Runtime/CargoLabels")\n'
        for name,digest in assets['files'].items():
            assert sha(LAB/name)==digest
            changes[HOST/name]=(LAB/name).read_bytes()
    if version>=402:
        assets=read(E/'Tools402/native-assets.json');assert len(assets)==9
        assert read(E/'Tools402/native/reload.json')['passed'] and read(E/'Tools402/geometry.json')['passed']
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Tools402")\n'
        for name,digest in assets.items():
            original=LAB/'Automation/Work/Tools402Assets'/name
            assert sha(original)==digest
            changes[HOST/name]=original.read_bytes()
    if version>=411:
        exterior=read(E/'Exterior411/asset-install.json')
        assert exterior['installed'] and len(exterior['files'])==7
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Exterior408")\n'
        for name,digest in exterior['files'].items():
            assert name.startswith('Content/Exterior408/') and sha(LAB/name)==digest
            changes[HOST/name]=(LAB/name).read_bytes()
    installed_exterior={}
    if version>=748:
        exterior_native=read(E/'Exterior748/normal/native.json')
        exterior_install=read(E/'Exterior748/normal/installed.json')
        assert exterior_native['passed'] and exterior_install['installed'] and exterior_install['version']==748
        installed_exterior=exterior_native['meshHashes']
        if version>=752:
            nose=read(E/'NoseCowl752/normal/native.json')
            receipt=read(E/'NoseCowl752/normal/installed.json')
            assert nose['passed'] and receipt['installed'] and receipt['version']==752
            assert set(nose['assetHashes'])=={'Content/Wayfarer/Inspection514/Exterior/Meshes/SM_C03_Hull.uasset',
                                              'Content/Wayfarer/NoseCowl752/MI_C03_CowlSatin.uasset'}
            installed_exterior={**installed_exterior,**nose['assetHashes']}
        for name,digest in installed_exterior.items():
            rel=Path(name)
            assert rel.parts[0]=='Content' and '..' not in rel.parts and rel.suffix=='.uasset' and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
    if version>=416:
        exterior=read(E/'Exterior416/asset-install.json')
        assert exterior['installed'] and len(exterior['files'])==5
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Exterior412")\n'
        for name,digest in exterior['files'].items():
            digest=installed_exterior.get(name,digest)
            assert name.startswith('Content/Exterior412/') and sha(LAB/name)==digest
            changes[HOST/name]=(LAB/name).read_bytes()
    if version>=417:
        exterior=read(E/'Exterior417/asset-install.json')
        assert exterior['installed'] and len(exterior['files'])==4
        if version>=550:
            replacement=read(E/'Identity550/native/assets.json')
            assert replacement['passed'] and replacement['importedAndReopened']
            assert set(replacement['assets'])=={'Content/Exterior417/Textures/T_K01StarboardHullFore_BC.uasset'}
            exterior['files'].update(replacement['assets'])
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Exterior417")\n'
        for name,digest in exterior['files'].items():
            assert name.startswith('Content/Exterior417/') and sha(LAB/name)==digest
            changes[HOST/name]=(LAB/name).read_bytes()
    if version>=552:
        pixel=read(E/'Route552/native/assets.json')
        if version>=553:
            response=read(E/'Route553/native/assets.json')
            assert response['passed'] and response['importedAndReopened']
            pixel['assets'].update(response['assets'])
        assert pixel['passed'] and pixel['importedAndReopened']
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Route552")\n'
        for name,digest in pixel['assets'].items():
            assert name.startswith('Content/Wayfarer/Route552/') and sha(LAB/name)==digest
            changes[HOST/name]=(LAB/name).read_bytes()
    if version>=550:
        baseline=read(E/'Identity550/native/baseline-assets.json')
        assert baseline['passed'] and baseline['comparisonOnly']
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Identity550")\n'
        for name,digest in baseline['assets'].items():
            assert name.startswith('Content/Wayfarer/Identity550/') and sha(LAB/name)==digest
            changes[HOST/name]=(LAB/name).read_bytes()
    if version>=429:
        region=read(E/'Outer429/build-inputs.json')
        assert region['passed'] and region['geometryUnchanged']
        for name,digest in region['reusedReview'].items():assert sha(Path(name))==digest
        for name,digest in region['assets'].items():
            rel=Path(name)
            assert rel.parts[:2]==('Content','World428') and '..' not in rel.parts and rel.suffix=='.uasset'
            original=Path(region['assetHost'])/rel;assert sha(original)==digest
            changes[HOST/rel]=original.read_bytes()
        manifest=Path(region['manifest']);assert sha(manifest)==region['manifestSHA256']
        assert not read(manifest)['testOnly'] and read(manifest)['release']=='MAIN429'
        changes[HOST/'Content/World428/Data/assembly.json']=manifest.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World428")\n+DirectoriesToAlwaysStageAsUFS=(Path="World428/Data")\n[WayfarerWorld]\nOuterRegionArt=True\n'
        plugin=Path('Plugins/WayfarerRuntime/WayfarerRuntime.uplugin')
        changes[HOST/plugin]=(LAB/plugin).read_bytes()
    if version>=434:
        station=read(E/'Station434/assets/reload.json')
        assert station['passed'] and station['meshes']==18 and station['contacts']==34
        for name,digest in station['assets'].items():
            rel=Path(name)
            assert rel.parts[:2]==('Content','Station434') and '..' not in rel.parts and rel.suffix=='.uasset'
            original=LAB/'Automation/Work/Exterior427Assets'/rel;assert sha(original)==digest
            changes[HOST/rel]=original.read_bytes()
        changes[HOST/'Content/Station434/Data/assembly.json']=(E/'Station434/assets/assembly.json').read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Station434")\n+DirectoriesToAlwaysStageAsUFS=(Path="Station434/Data")\n[WayfarerWorld]\nStationInterior=True\n'
    if version>=435:
        relay=read(E/'Relay435/assets/reload.json')
        assert relay['passed'] and relay['triangles']==180 and relay['originalBoundsMaxDifferenceCm']==0
        for name,digest in relay['assets'].items():
            rel=Path(name);assert rel.parts[:2]==('Content','Relay435') and rel.suffix=='.uasset' and '..' not in rel.parts
            original=LAB/'Automation/Work/Exterior427Assets'/rel;assert sha(original)==digest
            changes[HOST/rel]=original.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Relay435")\n[WayfarerWorld]\nRelayRestoration=True\n'
    if version>=441:
        changes[config]+=b'\n[WayfarerFlightExperience]\nRapidQuantumRoutes=True\n'
    if version>=492:
        changes[config]+=b'\n[WayfarerFlightExperience]\nInterstellarRoutes=True\n'
    if version>=448:
        rel=Path('Content/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent.uasset')
        accepted=read(E/'Manufacturing446/model-native/asset.json')
        assert accepted['passed'] and sha(LAB/rel)==accepted['sha256']
        changes[HOST/rel]=(LAB/rel).read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Runtime/Manufacturing")\n'
    if version>=464:
        vessel=read(E/('Liner529/ordinary-assets.json' if version>=529 else 'Cabin526/ordinary-assets.json' if version>=526 else 'Joints522/ordinary-assets.json' if version>=522 else 'Closure519/ordinary-assets.json' if version>=519 else 'Cockpit517/ordinary-assets.json' if version>=517 else 'Surface515/ordinary-assets.json' if version>=515 else 'Surface514/ordinary-assets.json' if version>=514 else 'Detail513/ordinary-assets.json' if version>=513 else 'Detail512/ordinary-assets.json' if version>=512 else 'Detail511/ordinary-assets.json' if version>=511 else 'Detail509/ordinary-assets-r1.json' if version>=510 else 'Interstellar494/ordinary-assets.json' if version>=494 else 'Cabin483/ordinary-assets.json' if version>=483 else 'Materials480/ordinary-assets.json' if version>=480 else 'Vessel464/ordinary-assets.json'))
        assert len(vessel['meshes'])==(42 if version>=529 else 40 if version>=519 else 39)
        binding=vessel['bindings']
        if version>=721:
            inputs=read(E/'CoolingService721/normal/acceptance-plan.json')['inputs']
            assert binding['target']=='Content/Vessels/C03/bindings.json'
            binding=dict(binding,sha256=inputs[binding['target']])
            cabinet_root='Content/Wayfarer/CoolingService/R0f1e4d8040069e4f/'
            cabinet={name:digest for name,digest in inputs.items() if name.startswith(cabinet_root)}
            assert len(cabinet)==5
            for name,digest in cabinet.items():
                assert '..' not in Path(name).parts and name.endswith('.uasset') and sha(LAB/name)==digest
                changes[HOST/name]=(LAB/name).read_bytes()
            changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/CoolingService/R0f1e4d8040069e4f")\n'
        for row in [*vessel['meshes'],binding]:
            rel=Path(row['target'])
            expected=installed_exterior.get(row['target'],row['sha256'])
            assert rel.parts[0]=='Content' and '..' not in rel.parts and sha(LAB/rel)==expected
            changes[HOST/rel]=(LAB/rel).read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n'
        for folder in vessel['cookDirectories']:
            assert folder.startswith('/Game/Wayfarer/Inspection') and '..' not in folder
            changes[config]+=f'+DirectoriesToAlwaysCook=(Path="{folder}")\n'.encode()
        changes[config]+=b'+DirectoriesToAlwaysStageAsUFS=(Path="Vessels/C03")\n'
        surface_dependencies=read(E/'Surface514/native-exterior-r1/assets.json')['assets'] if version>=514 else {}
        if version>=515:surface_dependencies.update(read(E/'Surface514/native-deck/assets.json')['assets'])
        if version>=517:
            surface_dependencies.update(read(E/'Cockpit517/native/assets.json')['assets'])
            surface_dependencies.update({r['target']:r['sha256'] for r in read(E/'Surface515/ordinary-assets.json')['meshes'] if r['id']=='SM_C03_Interior'})
        for name,digest in vessel.get('dependencies',{}).items():
            rel=Path(name)
            assert ((version>=514 and (surface_dependencies.get(name)==digest or (rel.as_posix()=='Content/Wayfarer/Inspection512/C03Hull/Meshes/SM_C03_Hull.uasset' and digest=='70511fe7aead40aac4e2013fcba64fec1ad4b2dfbf67e9f34f16c8f84193f842'))) or rel.parts[:4]==('Content','Wayfarer','Inspection471','C03Exterior') or (version>=483 and rel.parts[:3] in (('Content','Wayfarer','Inspection472'),('Content','Wayfarer','Inspection482'),('Content','Wayfarer','Inspection483')) or (version>=494 and rel.parts[:3]==('Content','Wayfarer','Inspection484')) or (version>=512 and rel.as_posix()=='Content/Wayfarer/Inspection482/Wear/Meshes/SM_C03_Hull.uasset' and digest=='89024c4ce6e8c3acc2e27741cb7777004305386c1941a888c04897df1b3974f7') or (version>=511 and rel.as_posix()=='Content/Wayfarer/Inspection509/C03ColdChain/Meshes/SM_C03_Interior.uasset' and digest=='50820ad3b9c0f5bfc2eb64f98989e31e054fa299adf53b52a6961f26f00fc100'))) and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()

    if version>=719:
        for name in ('Content/Wayfarer/Runtime/SurfacePorts162/AGP005/Meshes/SM_AGP005_ServiceDeskShelter.uasset',
                     'SourceData/SurfacePorts162/import-plan.json'):
            changes[HOST/name]=(LAB/name).read_bytes()

    if version>=497:
        industrial=read(E/('Review504/asset-integration.json' if version>=504 else 'Review502/asset-integration.json' if version>=502 else 'Review500/asset-integration.json' if version>=501 else 'Review497/asset-integration.json' if version>=498 else 'Review496/asset-integration.json'))
        industrial_inputs={**industrial['assets'],**industrial['data']}
        if version>=716:
            reviewed=E/('DoorFrame717r1' if version>=717 else 'Counter716')/'normal/acceptance-plan.json'
            layout='Content/Industrial495/Data/assembly.json'
            industrial_inputs[layout]=read(reviewed)['inputs'][layout]
        if version>=740 and (E/'IndustrialSample740/desktop-installation.json').is_file():
            rack=E/'IndustrialSample740'
            installed_rack=read(rack/'native-ready.json')
            assert sha(rack/'bundle/assembly.json')==installed_rack['layout']
            industrial_inputs[layout]=installed_rack['layout']
            industrial_inputs['Content/Industrial495/Props/SM_W06I_SampleCassetteRack.uasset']=installed_rack['native']
        for name,digest in industrial_inputs.items():
            rel=Path(name)
            assert (rel.parts[:2]==('Content','Industrial495') or rel.as_posix()=='Content/Wayfarer/Runtime/Manufacturing/SM_JumpCore.uasset') and '..' not in rel.parts
            assert sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Industrial495")\n+DirectoriesToAlwaysStageAsUFS=(Path="Industrial495/Data")\n'

    if version>=544:
        meadow=read(E/('Meadow545/native/assets.json' if version>=545 else 'Meadow540/native/assets.json'))
        assert meadow['passed'] and meadow['importedAndReopened'] and len(meadow['assets'])==9
        for name,digest in meadow['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','Wayfarer','Meadow540') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Meadow540")\n'

    if version>=546:
        greenhouse=read(E/'Greenhouse546/native/assets.json')
        assert greenhouse['passed'] and greenhouse['importedAndReopened'] and len(greenhouse['assets'])==4
        for name,digest in greenhouse['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','Wayfarer','Greenhouse546') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Greenhouse546")\n'

    if version>=558:
        hangar=read(E/'Hangar556/native-floor/assets.json')
        assert hangar['passed'] and hangar['importedAndReopened'] and len(hangar['assets'])==27
        for name,digest in hangar['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','Wayfarer','Hangar556') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Hangar556")\n'

    if version>=560:
        north=read(E/('Station562/floor-calibration/assets.json' if version>=562 else 'Station559/native-signs/assets.json'))
        assert north['passed'] and north['importedAndReopened'] and len(north['assets'])==27
        for name,digest in north['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','Station434','Finish559') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
        for name in ('assembly.json','assembly-before559.json'):
            changes[HOST/'Content/Station434/Data'/name]=(LAB/'Content/Station434/Data'/name).read_bytes()

    if version>=564:
        outer=read(E/'Outer561/native-precision/assets.json')
        assert outer['passed'] and outer['importedAndReopened'] and len(outer['assets'])==16
        for name,digest in outer['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Finish561') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()

    if version>=566:
        mine=read(E/'Mine563/native-cutface/assets.json')
        assert mine['passed'] and mine['importedAndReopened'] and len(mine['assets'])==15
        for name,digest in mine['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Finish563') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()

    if version>=567:
        mine=read(E/'Relay565/native-combined-r1/assets.json')
        assert mine['passed'] and mine['importedAndReopened'] and len(mine['assets'])==12
        for name,digest in mine['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Finish565') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()

    if version>=570:
        rocks=read(E/'Rock568/native-main/assets.json')
        assert rocks['passed'] and rocks['importedAndReopened'] and len(rocks['assets'])==12
        for name,digest in rocks['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Finish568') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()

    if version>=571:
        environment=LAB/'Content/World428/Data/environment571.json'
        assert read(environment)['release']=='MAIN571'
        changes[HOST/'Content/World428/Data/environment571.json']=environment.read_bytes()

    if version>=576:
        foundation=read(E/'Foundation574/native-shadow/assets.json')
        assert foundation['passed'] and len(foundation['assets'])==1
        for name,digest in foundation['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Foundation574') and '..' not in rel.parts
            src=LAB/'Automation/Work/Release382Assets'/rel
            assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        if version==576:
            assembly=E/'Foundation574/assembly-candidate.json'
            assert read(assembly)['instances']==106
            changes[HOST/'Content/World428/Data/assembly.json']=assembly.read_bytes()

    if version>=577:
        for folder,namespace,count in (('connections','Connections577',2),):
            native=read(E/f'Surface577/{folder}/native-r1/assets.json')
            assert native['passed'] and native['importedAndReopened'] and len(native['assets'])==count
            for name,digest in native['assets'].items():
                rel=Path(name);assert rel.parts[:3]==('Content','World428',namespace) and '..' not in rel.parts
                src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
                changes[HOST/rel]=src.read_bytes()

    if version>=577:
        native=read(E/'Surface577/pad-material/native-r7/assets.json')
        assert native['passed'] and native['persistedGraphVerified'] and len(native['assets'])==2
        for name,digest in native['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','PadSurface577') and '..' not in rel.parts
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()

    if version>=577:
        native=read(E/'Surface577/supports/native-r2/assets.json')
        assert native['passed'] and native['importedAndReopened'] and len(native['assets'])==2
        for name,digest in native['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Pad577') and '..' not in rel.parts
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        # Published support rows belong to the canonical assembly, not an
        # evidence-directory revision name or an older 106-piece snapshot.
        table=LAB/'Content/World428/Data/assembly.json'
        changes[HOST/'Content/World428/Data/assembly.json']=table.read_bytes()

    if version>=577:
        native=read(E/'Surface577/large-panels/native-r2/assets.json')
        assert native['passed'] and native['importedAndReopened'] and len(native['assets'])==1
        for name,digest in native['assets'].items():
            rel=Path(name);assert rel.as_posix()=='Content/Wayfarer/Inspection577/K01LargePanels/Meshes/part_02484.uasset'
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection577/K01LargePanels")\n'
    if version>=577:
        native=read(E/'Surface577/stern-surface/native/assets.json')
        assert native['passed'] and native['importedAndReopened'] and len(native['assets'])==4
        for name,digest in native['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection577/K01Stern/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection577/K01Stern")\n'
    if version>=578:
        rock=read(E/'RockMaterial578/native-r3/assets.json')
        assert rock['passed'] and len(rock['assets'])==7
        for name,digest in rock['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','RockMaterial578')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        if version==578:
            changes[HOST/'Content/World428/Data/assembly.json']=(E/'RockMaterial578/assembly-candidate.json').read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World428/RockMaterial578")\n'
    if version>=582:
        rock=read(E/'RockC579/native-r2/assets.json')
        assert rock['passed'] and rock['importedAndReopened'] and len(rock['assets'])==3
        for name,digest in rock['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','RockC579')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World428/RockC579")\n'
    if version>=584:
        rock=read(E/'RockMain583/native-r1/assets.json')
        assert rock['passed'] and rock['importedAndReopened'] and len(rock['assets'])==3
        for name,digest in rock['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','RockMain583')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World428/RockMain583")\n'
    if version>=588:
        hood=read(E/'Hood588/native/assets.json')
        assert hood['passed'] and hood['importedAndReopened'] and len(hood['assets'])==4
        for name,digest in hood['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection588/K01Hood/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection588/K01Hood")\n'
    if version>=589:
        workbay=read(E/'Workbay589/native/assets.json')
        assert workbay['passed'] and workbay['importedAndReopened'] and len(workbay['assets'])==25
        for name,digest in workbay['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection589/Workbay/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection589/Workbay")\n'
    if version>=591:
        workbay=read(E/'Workbay591/native/assets.json')
        assert workbay['passed'] and workbay['importedAndReopened'] and len(workbay['assets'])==23
        for name,digest in workbay['assets'].items():
            if Path(name).stem in ('part_00240','part_00241','part_00243'): continue  # MAIN333 installed pocket and cassette stay intact.
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection591/Workbay/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection591/Workbay")\n'
    if version>=592:
        workbay=read(E/'Pump592/selected-assets.json')
        assert workbay['passed'] and workbay['importedAndReopened'] and len(workbay['assets'])==11
        for name,digest in workbay['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection592/Pump/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection592/Pump")\n'
    if version>=741:
        from Workflow.plan import PUMP_741
        for name,expected in PUMP_741.items():
            src=LAB/name
            assert sha(src)==expected
            changes[HOST/name]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection741/Pump")\n'
    if version>=594:
        workbay=read(E/'Workbay594/native/assets.json')
        assert workbay['passed'] and workbay['importedAndReopened'] and len(workbay['assets'])==19
        for name,digest in workbay['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection594/Workbay/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection594/Workbay")\n'
    if version>=598:
        workbay=read(E/'ServiceTools598/native/assets.json')
        assert workbay['passed'] and workbay['importedAndReopened'] and len(workbay['assets'])==15
        for name,digest in workbay['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection598/ServiceTools/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection598/ServiceTools")\n'
    if version>=600:
        workbay=read(E/'Cockpit600/native/assets.json')
        assert workbay['passed'] and workbay['importedAndReopened'] and len(workbay['assets'])==22
        for name,digest in workbay['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection600/Cockpit/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection600/Cockpit")\n'
    if version>=602:
        workbay=read(E/'Controls602/native/assets.json')
        assert workbay['passed'] and workbay['importedAndReopened'] and len(workbay['assets'])==20
        for name,digest in workbay['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection602/Controls/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection602/Controls")\n'
    if version>=603:
        workbay=read(E/'Console603/native-r2/assets.json')
        assert workbay['passed'] and workbay['importedAndReopened'] and len(workbay['assets'])==5
        for name,digest in workbay['assets'].items():
            rel=Path(name);assert rel.as_posix().startswith('Content/Wayfarer/Inspection603/Console/')
            src=LAB/'Automation/Work/Release382Assets'/rel;assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection603/Console")\n'
    if version >= 608:
        liner = read(E/'Cabin608/native/assets.json')
        assert liner['reopened'] and len(liner['assets']) == 4
        for name, digest in liner['assets'].items():
            rel = Path(name)
            assert rel.parent.as_posix() == 'Content/Wayfarer/Inspection608/Liner'
            asset = LAB/'Automation/Work/Release382Assets'/rel
            assert sha(asset) == digest
            changes[HOST/rel] = asset.read_bytes()
        changes[config] += b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Inspection608/Liner")\n'
    if version >= 611:
        roof = read(E/'OreBin611/native/verified.json')
        rel = Path('Content/World428/OreBin611/Meshes/SM_W04_Mine_OreBin.uasset')
        asset = LAB/'Automation/Work/Release382Assets'/rel
        assert roof['passed'] and roof['reopened'] and roof['asset']==rel.as_posix() and sha(asset)==roof['sha256']
        changes[HOST/rel] = asset.read_bytes()
        changes[config] += b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World428/OreBin611/Meshes")\n'
        if version == 611:
            changes[HOST/'Content/World428/Data/assembly.json'] = (E/'OreBin611/assembly-candidate.json').read_bytes()
    if version >= 615:
        cavern=E/'Cavern615'; accepted=read(cavern/'assets/verified.json')
        assert accepted['passed'] and accepted['hostRestored']
        for name,digest in accepted['assets'].items():
            rel=Path(name);src=cavern/'assets'/rel
            assert rel.parts[:2]==('Content','World428') and rel.parts[2] in ('RockStation613','RockStation614') and '..' not in rel.parts
            assert rel.suffix=='.uasset' and sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        if version==615:
            table=cavern/'assembly-candidate.json'
            assert sha(table)==accepted['assemblySHA']
            changes[HOST/'Content/World428/Data/assembly.json']=table.read_bytes()
        if version==618:
            table=E/'CutFace616/service-lod/bundle/assembly.json'
            assert sha(table)=='b996b21c372ee2ad52506aff9da0a880cea67686acce034c48d01fbb11ba4724'
            changes[HOST/'Content/World428/Data/assembly.json']=table.read_bytes()
    if version >= 619:
        proof=E/'Gantry618/review'
        mesh=Path('Content/World428/Gantry619/Meshes/SM_W04_Mine_LoaderGantry.uasset')
        source_mesh=LAB/'Automation/Work/Release382Assets'/mesh
        assert read(proof/'import.json')==read(proof/'reopen.json')
        assert sha(source_mesh)==read(proof/'import-asset.json')['sha256']
        changes[HOST/mesh]=source_mesh.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World428/Gantry619/Meshes")\n'
        if version==619:
            table=proof/'assembly-candidate.json'
            assert sha(table)=='f75d23f45f0ba2a4f5a5912eb57718d7eed2f2c89ad4fe71bda755678698a69a'
            changes[HOST/'Content/World428/Data/assembly.json']=table.read_bytes()
    if version>=624:
        for proof,asset in [('Rim621','World428/Rim619/SM_W14_MotherRock_Rim619'),
                            ('Mouth624','World428/NorthWall624/SM_NorthMouthGallery')]:
            folder=E/proof
            assert read(folder/'reopen.json')==read(folder/'import.json')
            assert read(folder/'reopen.json')['asset']=='/Game/'+asset
            rel=Path('Content')/(asset+'.uasset')
            mesh=LAB/'Automation/Work/Release382Assets'/rel
            assert sha(mesh)==read(folder/'import-asset.json')['sha256']
            changes[HOST/rel]=mesh.read_bytes()
            directory=asset.rsplit('/',1)[0]
            changes[config]+=f'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/{directory}")\n'.encode()
        if version==624:
            changes[HOST/'Content/World428/Data/assembly.json']=(E/'Mouth624/assembly-candidate.json').read_bytes()
    if version>=637:
        bridge=E/'BinBridge637/ends'
        record=read(bridge/'reopen.json')
        assert record==read(bridge/'create.json') and record['counts']==[60,312,48]
        rel=Path('Content')/(record['asset'][6:]+'.uasset')
        mesh=LAB/'Automation/Work/Release382Assets'/rel
        assert sha(mesh)==read(bridge/'release-input.json')['meshSHA']
        changes[HOST/rel]=mesh.read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World428/BinBridge637")\n'
        if version==637:
            changes[HOST/'Content/World428/Data/assembly.json']=(bridge/'bundle/assembly.json').read_bytes()
    if version>=649:
        relative=Path('Content/World428/Tanks647/SM_HubTankSupports.uasset')
        changes[HOST/relative]=(LAB/relative).read_bytes()
        changes[HOST/'Content/World428/Data/assembly.json']=(LAB/'Content/World428/Data/assembly.json').read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World428/Tanks647")\n'
    if version>=657:
        folder=Path('Content/Wayfarer/Canopy657')
        for name in ('M_HavenDockGlass.uasset','T_HavenDockEnvironment.uasset'):
            changes[HOST/folder/name]=(LAB/folder/name).read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Canopy657")\n'
    if version>=665:
        relative=Path('Content/Inspection660/SM_MineRock_Foreground.uasset')
        changes[HOST/relative]=(LAB/relative).read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Inspection660")\n'
    if version>=692:
        relative=Path('Content/Wayfarer/Hangar690/Meshes/SM_W08_GearServiceLamp.uasset')
        changes[HOST/relative]=(LAB/relative).read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Hangar690/Meshes")\n'
    if version>=698:
        for name in ('SM_HavenSignGallery','SM_Bin011Access'):
            relative=Path('Content/Inspection698')/(name+'.uasset')
            changes[HOST/relative]=(LAB/relative).read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Inspection698")\n'
    if version>=701:
        relative=Path('Content/World428/Reuse701/SM_W11_BeltYard_StorageYard_Truss701.uasset')
        changes[HOST/relative]=(LAB/relative).read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/World428/Reuse701")\n'
    if version>=711:
        berth=read(E/'Berth711/textures/project-assets.json')['assets']
        for name in ('MI_W14_Berth','M_W14_BerthLayout','T_W14_BerthLayout_BC','T_W14_BerthLayout_ORM'):
            rel=Path('Content/World428/PadSurface577')/(name+'.uasset')
            assert sha(LAB/rel)==berth[rel.as_posix()]
            changes[HOST/rel]=(LAB/rel).read_bytes()
    if version==669:
        folder=E/'Environment669'
        info=read(folder/'reopen.json')
        relative=Path('Content')/(info['asset'][6:]+'.uasset')
        mesh=LAB/'Automation/Work/Release382Assets'/relative
        assert sha(mesh)==read(folder/'import-asset.json')['sha256']
        changes[HOST/relative]=mesh.read_bytes()
        changes[HOST/'Content/World428/Data/environment571.json']=(folder/'environment-candidate.json').read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Inspection669")\n'
    if version==668:
        relative=Path('Content/Inspection666/SM_W11_GantryBeaconNear_C0.uasset')
        changes[HOST/relative]=(LAB/'Automation/Work/Release382Assets'/relative).read_bytes()
        changes[HOST/'Content/World428/Data/assembly.json']=(E/'Beacon666/assembly-candidate.json').read_bytes()
        changes[config]+=b'\n[/Script/UnrealEd.ProjectPackagingSettings]\n+DirectoriesToAlwaysCook=(Path="/Game/Inspection666")\n'
    originals={f:f.read_bytes() if f.exists() else None for f in changes}
    original_times={f:times(f) if f.exists() else None for f in changes}
    files=list((HOST/'Binaries/Win64').glob('WayfarerCandidate-Win64-Shipping.*'))
    assert files and shutil.disk_usage(HOST).free>16*1024**3
    OUT.mkdir(parents=True,exist_ok=True)
    if version>=448:
        # Persistent recovery precedes all shared-host changes, including tooling interruption.
        journal=[]
        for f,old in originals.items():
            backup=OUT/'host-before'/f.relative_to(HOST)
            if old is not None:backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(old)
            journal.append(dict(path=str(f),backup=str(backup) if old is not None else None,sha256=sha(backup) if old is not None else None,timesNs=original_times[f]))
        for f in files:
            backup=OUT/'host-before'/f.relative_to(HOST);backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,backup)
            journal.append(dict(path=str(f),backup=str(backup),sha256=sha(backup)))
        write(OUT/'host-restore-journal.json',dict(host=str(HOST),files=journal))
    with reserve('cook',timeout=600),tempfile.TemporaryDirectory(prefix='wf298-host-') as temp:
        for f in files:shutil.copy2(f,Path(temp)/f.name)
        cache=OrdinaryCache(HOST,LAB/'Automation/Work/OrdinaryBuildCache',files)
        try:
            cache.apply(changes)
            assert all(sha(HOST/SOURCE/n)==h for n,h in source.items() if HOST/SOURCE/n!=store)
            yield source
            write(OUT/'incremental-build.json',cache.commit())
        finally:
            for f,old in originals.items():
                restore_input(f,old,original_times[f])
            for f in files:shutil.copy2(Path(temp)/f.name,f)
            assert playable.candidate.hashes(HOST)==base['hostCode'] and all(f.read_bytes()==old if old is not None else not f.exists() for f,old in originals.items())


def play_guide(version):
    controls = '↑↓ 选货，Enter 报价／确认，Esc 返回。C 启航或交给导航，X 制动。'
    if version > 603:
        controls = (
            '交易页用 ↑↓ 选货，Enter 报价或确认，Esc 返回。\n\n'
            '停靠后，在 F1 打开「航线与船务」。点港名预览，点「设为目的地」，等「启航 · C」亮起再按 C。'
            '已经选好的目的地可以直接启航。X 制动。\n'
            '找委托时，点星图右侧的委托名。本港委托打开详情，异地委托显示接单港，已装货的委托定位交付港。'
        )
    from Workflow import public_release
    title=f'逐光 · MAIN{version}'
    if version>=public_release.FIRST_NUMBERED_BUILD:
        record=public_release.identity(LAB)
        title=public_release.heading(record)+'\n'+record['updateName']
    return (title+'\n\n解压整个 Windows 文件夹，双击「逐光.exe」。'
            '进入游戏后在驾驶座或整船视角使用 F1 航行、F2 靠港、F3 作业。'
            + controls + '\n便携存档沿用 WayfarerCandidate/PlayerData。请使用菜单「保存并退出」。\n')


def build(version=300, *, desktop_candidate=True):
    acceptance_lock=None
    if version>=394:
        from Workflow.acceptance import freeze
        acceptance_lock=freeze(OUT,version)
    with staged_inputs(version) as source:
        playable.preview.OUT,playable.preview.DEST,playable.preview.paths=OUT,DEST,paths
        playable.preview.build()
    root=DEST/'Windows';static=read(OUT/'static.json')
    if version>=577:
        from Surface577.check_packaged_assembly import inspect
        assembly = LAB/'Content/World428/Data/assembly.json'
        if version == 578: assembly = E/'RockMaterial578/assembly-candidate.json'
        if version == 611: assembly = E/'OreBin611/assembly-candidate.json'
        if version == 615: assembly = E/'Cavern615/assembly-candidate.json'
        if version == 618: assembly = E/'CutFace616/service-lod/bundle/assembly.json'
        if version == 619: assembly = E/'Gantry618/review/assembly-candidate.json'
        if version == 624: assembly = E/'Mouth624/assembly-candidate.json'
        if version == 637: assembly = E/'BinBridge637/ends/bundle/assembly.json'
        if version == 668: assembly = E/'Beacon666/assembly-candidate.json'
        packaged=inspect(root,OUT/'packaged-world',assembly)
        assert packaged['passed'],'Cooked world assembly differs from the current production assembly; retain failure evidence.'
    note=root/'开始游玩.txt'
    note.write_text(play_guide(version),'utf-8-sig')
    static['hashes'][note.name]=sha(note)
    notices=root/'NOTICES.txt'
    with notices.open('ab') as out:
        out.write(b'\r\nBarlow Semi Condensed\r\n'+(LAB/'Content/Slate/Wayfarer298/Barlow-OFL.txt').read_bytes())
    static['hashes'][notices.name]=sha(notices)
    assert set(static['hashes'])==set(read(E/'Dock288-20261101/normal/installed.json')['hashes'])
    static.update(version=version,desktopAfterAcceptance=desktop_candidate,desktopArgs='-WayfarerDesktopProfile with unchanged -UserDir',sourceHashes=source)
    write(OUT/'static.json',static)
    write(OUT/'plan.json',dict(task=f'MAIN{version}',testOnly=False,hostRestored=True,version=version,normalExecutableSHA=sha(Path(static['exe'])),personalSaveAccessed=False,
        **({'acceptancePlanSHA256':acceptance_lock['planSHA256']} if acceptance_lock else {})))

def load_runner(name,path):
    spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def smoke(mode):
    assert read(OUT/'plan.json')['hostRestored']
    sys.path.insert(0,str(TOOLS/'Playable273'))
    if mode in ('720','1080'):
        mod=load_runner('normal298flight',TOOLS/'Mining274/flight.py')
        mod.PREVIEW=mod.OUT=OUT;mod.DEST=DEST;mod.paths=paths;sys.argv=[__file__,mode];mod.main()
    else:
        mod=load_runner('normal298flow',TOOLS/'Playable273/verify.py')
        mod.OUT=OUT;mod.DEST=DEST;mod.paths=paths;mod.run(mode)

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    if sys.argv[1:] == ['build']:build()
    elif len(sys.argv)==2 and sys.argv[1] in ('flow','1080','720','workbench720','workbench1080','unload720','unload1080'):smoke(sys.argv[1])
    else:raise SystemExit('build | flow | 1080 | 720 | workbench1080 | workbench720 | unload720 | unload1080')
