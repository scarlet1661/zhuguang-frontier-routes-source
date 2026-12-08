"""Import and cook the two display meshes in the existing isolated art host."""
import importlib.util
import os
from pathlib import Path
import shutil
import sys

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/PumpCore738r3'
RETAINED=OUT.parent/'PumpCore738r2'
PREVIOUS=OUT.parent/'PumpCore737'
HOST=LAB/'Automation/Work/Release382Assets'
CONTENT=Path('Content/Wayfarer/PumpCore737')
NAMES=('SM_K01_C02_Cartridge','SM_K01_C02_Saddle')
PREFIX='zzPumpCore738_25_P'

def editor(phase):
    spec=importlib.util.spec_from_file_location('pump737_asset_import',LAB/'Tools/PumpCore737/assets.py')
    original=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    original.OUT=OUT
    original.editor(phase,retained=(NAMES[1],))

def prepare():
    sys.path[:0]=[str(LAB/'Tools/RockStation613'),str(LAB/'Tools')]
    from candidate_review import game,observe_stop_request
    from Workflow.resource_budget import reserve
    observe_stop_request()
    inputs={k:game.digest(OUT/(k+'.fbx')) for k in NAMES}
    if (OUT/'inputs.json').exists():
        assert inputs==game.read(OUT/'inputs.json')
    else:
        assert not (OUT/'import.json').exists()
        for k in NAMES:
            src=HOST/CONTENT/(k+'.uasset')
            old=LAB/CONTENT/src.name
            assert not src.samefile(old) and game.digest(src)==game.digest(old)
            dest=OUT/'rollback-editor'/CONTENT/src.name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(old,dest)
        game.write(OUT/'inputs.json',inputs)
    if not (OUT/'import.json').exists():
        # The accepted shelf is byte-identical to the preceding material trial.
        # Load that native mesh in the isolated host and only import the cartridge.
        shelf=CONTENT/(NAMES[1]+'.uasset')
        known=RETAINED/'native'/shelf
        assert game.digest(known)=='c708ce1d9d00ceacf1c5d33820b1019705bb828942b79adbe672733bac4b1dcb'
        assert game.read(OUT/'geometry.json')[NAMES[1]]==game.read(RETAINED/'geometry.json')[NAMES[1]]
        target=HOST/shelf
        assert not target.samefile(LAB/shelf)
        assert game.digest(target) in (game.digest(known),game.digest(OUT/'rollback-editor'/shelf))
        shutil.copy2(known,target)
    for phase in ('import','reopen'):
        if not (OUT/(phase+'.json')).exists():
            with reserve('texture'):
                game.guard.idle(HOST)
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                    '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],HOST,phase,OUT,
                    dict(os.environ,WF_738_ASSET_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1'))
        assert (OUT/(phase+'.json')).exists()
    rows=game.read(OUT/'reopen.json')
    assert rows==game.read(OUT/'import.json') and set(rows)==set(NAMES)
    if not (OUT/'bundle/files.json').exists():
        game.write(OUT/'asset.json',dict(asset=rows[NAMES[0]]['path'],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(rows[NAMES[0]]['path'][6:]),OUT.name+'Cook',assets_only=True,
                    extra_assets=[rows[NAMES[1]]['path']],container_name=PREFIX)

if os.environ.get('WF_738_ASSET_PHASE'):
    editor(os.environ['WF_738_ASSET_PHASE'])
elif __name__=='__main__':
    prepare()
