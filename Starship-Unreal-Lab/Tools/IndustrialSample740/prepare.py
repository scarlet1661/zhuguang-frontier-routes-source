"""Import and cook only the industrial counter sample rack; restore the P0 asset host."""
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path[:0] = [str(LAB/'Tools/UI298'), str(LAB/'Tools/RockStation613'), str(LAB/'Tools')]
import release
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

E = LAB/'Automation/Evidence'
OUT = E/'IndustrialSample740'
NORMAL = OUT/'normal'
P0 = E/'IndustrialSample739'
BASE = E/'PumpStation739/normal'
FAMILY = LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-06-industrial-port-v1'
PACKAGE = FAMILY/'candidate-sample-cassette-p1'
MESH = Path('Content/Industrial495/Props/SM_W06I_SampleCassetteRack.uasset')
TABLE = Path('Content/Industrial495/Data/assembly.json')
PAK = 'zzzIndustrialSample740_31_P'
MANIFEST = 'd3d025c83df4e81daff0a46800d207f21cb27cdbf659c6a6ee6d4cdee8bcc015'
FBX = 'ed66b3eacaf08db76ad724d85ea4798e7fe66bf6a97c6971e2980350ac53f702'
read, write, sha = game.read, game.write, game.digest


def assets():
    observe_stop_request()
    native = OUT/'native'
    native.mkdir(parents=True,exist_ok=True)
    binding = read(PACKAGE/'data/binding.json')
    assert sha(PACKAGE/'SHA256SUMS.txt') == MANIFEST and sha(PACKAGE/binding['fbx']['file']) == FBX
    assert not any(binding['flags'].values())
    mount = binding['mount']
    table = read(LAB/TABLE)
    assert sha(LAB/TABLE) == read(P0/'admission.json')['installedLayoutSHA']
    assert len(table['pieces'])==28 and len(table['contacts'])==36
    table['pieces'].append({k:mount[k] for k in ('id','asset','locationUeCm','xAxisUe','yAxisUe','zAxisUe')})
    assert table == read(P0/'bundle/assembly.json')
    host_mesh = game.host/MESH
    backup = native/'before'/MESH.name
    private = native/MESH.name
    if (OUT/'native-ready.json').exists():
        assert sha(host_mesh)==read(OUT/'native-ready.json')['originalHost']
        return
    game.guard.idle(game.host)
    backup.parent.mkdir(exist_ok=True)
    if backup.exists():
        if not host_mesh.exists() or sha(host_mesh)!=sha(backup):
            raise RuntimeError('Asset host changed since the last import; inspect the preserved P0 and current mesh')
    else:
        shutil.copy2(host_mesh,backup)
    assert sha(host_mesh)==sha(backup)
    reserved = native/'before'/'reserved.uasset'
    assert not reserved.exists()
    os.rename(host_mesh,reserved)
    try:
        for phase in ('create','reopen'):
            with reserve('texture'):
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                    '-script='+str(HERE/'import_rack.py'),*game.guard.FLAGS],game.host,phase,native,
                    dict(os.environ,WF496_PHASE=phase,WF496_OUT=str(native),WF496_LAB=str(LAB),WAYFARER_COMMANDLET='1'))
            assert (native/(phase+'.json')).is_file(),phase
        assert read(native/'create.json')==read(native/'reopen.json')
        shutil.copy2(host_mesh,private)
        write(OUT/'asset.json',dict(asset=mount['asset'],meshInput=FBX,cookSinglePackageNoRefs=True))
        if not (OUT/'bundle/files.json').exists():
            game.bundle(OUT,Path(mount['asset'][6:]),'IndustrialSample740Cook',assembly=table,
                assembly_mount='Industrial495/Data/assembly.json',container_name=PAK)
        assert read(OUT/'bundle/assembly.json')==table and sha(host_mesh)==sha(private)
    finally:
        os.replace(reserved,host_mesh)
        assert sha(host_mesh)==sha(backup)
    write(OUT/'native-ready.json',dict(manifest=MANIFEST,fbx=FBX,originalHost=sha(host_mesh),
        native=sha(private),layout=sha(OUT/'bundle/assembly.json'),bundle=sha(OUT/'bundle/files.json'),
        packaged=read(OUT/'bundle/files.json'),frozenHostRestored=True))


if __name__=='__main__':
    assets()
