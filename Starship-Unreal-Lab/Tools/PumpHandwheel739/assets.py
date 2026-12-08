"""Import and cook only the two private wheel meshes, never the K-01 source package."""
import importlib.util
import json
import os
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
OUT = LAB/'Automation/Evidence/PumpHandwheel739'
FOLDER = '/Game/Wayfarer/Inspection739/HandwheelB'
HOST = LAB/'Automation/Work/Release382Assets'


def editor(phase):
    source = LAB/'Tools/PumpCore737/assets.py'
    spec = importlib.util.spec_from_file_location('original_pump_import',source)
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    original.OUT, original.FOLDER = OUT, FOLDER
    original.editor(phase)


def prepare():
    sys.path[:0] = [str(LAB/'Tools/RockStation613'),str(LAB/'Tools')]
    from candidate_review import game, observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    meshes = game.read(OUT/'geometry.json')
    for name, row in meshes.items():
        assert game.digest(OUT/(name+'.fbx')) == row['sha256']
    for phase in ('import','reopen'):
        if not (OUT/(phase+'.json')).exists():
            with reserve('texture'):
                game.guard.idle(HOST)
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                               '-script='+str(Path(__file__).resolve()), *game.guard.FLAGS],HOST,phase,OUT,
                    dict(os.environ,WF_WHEEL_B_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1'))
            assert (OUT/(phase+'.json')).is_file()
    rows = game.read(OUT/'reopen.json')
    assert rows == game.read(OUT/'import.json')
    assert all(r['triangles'] == meshes[n]['triangles'] for n,r in rows.items())
    if not (OUT/'bundle/files.json').exists():
        paths = [row['path'] for row in rows.values()]
        game.write(OUT/'asset.json',dict(asset=paths[0],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(paths[0][6:]),'HandwheelBCook739',assets_only=True,extra_assets=paths[1:],
                    container_name='zzzHandwheelB739_29_P')


if os.environ.get('WF_WHEEL_B_PHASE'):
    editor(os.environ['WF_WHEEL_B_PHASE'])
elif __name__=='__main__':
    prepare()
