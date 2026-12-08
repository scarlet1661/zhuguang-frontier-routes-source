"""Mount the two filter-A packages only in the isolated MAIN738 B-wheel client."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = LAB/'Automation/Evidence/PumpFilter739r1'
PREVIOUS = OUT.parent/'PumpHandwheel739'
RELATIVE = Path('Content/Wayfarer/Meshes')
FOLDER = '/Game/Wayfarer/Meshes'
NAMES = ('batch_008_part_01570','batch_008_part_01571')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')


def editor(phase):
    import unreal as u
    # Same importer and material lookup as the already verified handwheel.
    spec=importlib.util.spec_from_file_location('pump_asset_import',LAB/'Tools/PumpCore737/assets.py')
    core=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(core)
    core.OUT,core.FOLDER=OUT,FOLDER
    assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    core.editor(phase)
    geometry=read(OUT/'geometry.json')
    snapshot=read(OUT/(phase+'.json'))
    sub=u.get_default_object(u.StaticMeshEditorSubsystem)
    for name in NAMES:
        row=snapshot[name]
        mesh=u.load_asset(row['path'])
        if phase=='import':
            assert sub.import_lod(mesh,1,str(OUT/(name+'_LOD1.fbx')))==1
            assert sub.set_lod_screen_sizes(mesh,[1.,.045])
            assert u.EditorAssetLibrary.save_loaded_asset(mesh,False)
        assert mesh.get_num_lods()==2
        slots=row['slots']
        assert len(slots)==len(mesh.static_materials) and all(mesh.get_material(i).get_name()=='MI_'+s for i,s in enumerate(slots))
        low_triangles=sum(len(u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,1,i)[1])//3
                          for i in range(mesh.get_num_sections(1)))
        assert low_triangles==geometry[name]['low']['triangles'],(name,low_triangles)
        row.update(lod1Triangles=low_triangles,screenSizes=list(sub.get_lod_screen_sizes(mesh)),
                   materials=[mesh.get_material(i).get_path_name() for i in range(len(slots))],
                   simpleCollision=sub.get_simple_collision_count(mesh))
    write(OUT/(phase+'.json'),snapshot)


def package(game):
    from Workflow.resource_budget import reserve
    geometry=read(OUT/'geometry.json')
    assert set(geometry)==set(NAMES)
    for name,data in geometry.items():
        assert digest(OUT/(name+'.fbx'))==data['sha256']
        assert digest(OUT/(name+'_LOD1.fbx'))==data['low']['sha256']
    native=OUT/'native'
    native.mkdir(exist_ok=True)
    if (OUT/'bundle/files.json').exists():
        assert read(OUT/'reopen.json')==read(OUT/'import.json')
        return
    game.guard.idle(game.host)
    # These two package names exist in the released game. The isolated art host
    # has no copies of either. Retain the generated files after the cook, leaving
    # both project assets and the isolated art host exactly as found.
    hosts=[game.host/RELATIVE/(name+'.uasset') for name in NAMES]
    assert not any(p.exists() for p in hosts)
    original={p.name:digest(LAB/RELATIVE/p.name) for p in hosts}
    ready=OUT/'native-ready.json'
    if ready.is_file():
        assert read(ready)['inputs']=={n:geometry[n]['sha256'] for n in NAMES}
        assert read(ready)['inputsLOD1']=={n:geometry[n]['low']['sha256'] for n in NAMES}
        assert all((native/p.name).is_file() and digest(native/p.name)==read(ready)['assets'][p.name] for p in hosts)
    try:
        if ready.is_file():
            for p in hosts:
                shutil.copy2(native/p.name,p)
        else:
            for phase in ('import','reopen'):
                with reserve('texture'):
                    game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                                   '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],
                                  game.host,phase,OUT,dict(os.environ,WF_FILTER_A_PHASE=phase,
                                  WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1'))
                assert set(read(OUT/(phase+'.json')))==set(NAMES)
            assert read(OUT/'import.json')==read(OUT/'reopen.json')
            write(ready,dict(inputs={n:geometry[n]['sha256'] for n in NAMES},
                             inputsLOD1={n:geometry[n]['low']['sha256'] for n in NAMES},
                             assets={p.name:digest(p) for p in hosts}))
        paths=[FOLDER+'/'+n for n in NAMES]
        write(OUT/'asset.json',dict(asset=paths[0],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(paths[0][6:]),'PumpFilter739r1Cook',assets_only=True,
                    extra_assets=paths[1:],container_name='zzzFilterA739R1_31_P')
    finally:
        for p in hosts:
            if p.is_file():
                os.replace(p,native/p.name)
        assert original=={p.name:digest(LAB/RELATIVE/p.name) for p in hosts}
        assert not any(p.exists() for p in hosts)
        write(OUT/'host-restored.json',dict(originalProjectAssets=original,isolatedHostAssetsAbsent=True))


def combined():
    folder=OUT/'combined'
    folder.mkdir(exist_ok=True)
    result={}
    for source in (PREVIOUS/'combined',OUT/'bundle'):
        for name,sha in read(source/'files.json').items():
            assert Path(name).name==name and name not in result and digest(source/name)==sha
            target=folder/name
            if not target.exists():
                os.link(source/name,target)
            assert digest(target)==sha
            result[name]=sha
    write(folder/'files.json',result)
    return folder


def main():
    sys.path[:0]=[str(LAB/'Tools/UI298'),str(LAB/'Tools/RockStation613'),str(LAB/'Tools')]
    import release  # Select the Shipping module before loading the commandlet guard.
    from candidate_review import game,observe_stop_request
    observe_stop_request()
    package(game)
    if sys.argv[1]=='prepare':
        return
    heights=(720,1080) if sys.argv[1]=='both' else (int(sys.argv[1]),)
    assert set(heights)<={720,1080}
    record=read(PREVIOUS/'observer/build.json')
    binary=PREVIOUS/'observer'/record['binary']
    assert record['hostRestored'] and digest(binary)==record['sha256']
    additions=combined()
    for height in heights:
        seed=PREVIOUS/str(height)/'crew-seed.json'
        assert digest(seed)==read(PREVIOUS/'review.json')['runs'][str(height)]['seedSha']
        dest=OUT/str(height)
        if not (dest/'captures.json').exists():
            game.capture('PumpCore737',binary=binary,folder=dest,bundle_dir=additions,height=height,
                         seed=seed,base_version=738,fixed_step=True)


if os.environ.get('WF_FILTER_A_PHASE'):
    editor(os.environ['WF_FILTER_A_PHASE'])
elif __name__=='__main__':
    main()
