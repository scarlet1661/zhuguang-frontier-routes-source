"""Reopen one isolated worktop mesh and photograph it with the filter-A Shipping baseline."""
import os
from pathlib import Path
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
OUT = LAB/'Automation/Evidence/PumpTray739'
BEFORE = OUT.parent/'PumpFilter739r1'
OBSERVER = OUT.parent/'PumpHandwheel739/observer'
NAME = 'batch_002_part_00269'
ASSET = '/Game/Wayfarer/Meshes/'+NAME
REL = Path('Content/Wayfarer/Meshes')/(NAME+'.uasset')
sys.path.insert(0,str(LAB/'Tools'))
from PumpFilter739 import review as pump
from PumpFilter739.review import digest, read, write


def editor(phase):
    pump.OUT, pump.NAMES = OUT,(NAME,)
    pump.editor(phase)


def prepare(game):
    from Workflow.resource_budget import reserve
    mesh = read(OUT/'geometry.json')[NAME]
    inputs = {NAME+suffix:digest(OUT/(NAME+suffix)) for suffix in ('.fbx','_LOD1.fbx')}
    assert list(inputs.values())==[mesh['sha256'],mesh['low']['sha256']]
    official = LAB/REL
    stock_hash = digest(official)
    cached = OUT/'native'/REL.name
    mark = OUT/'native-ready.json'
    if mark.exists():
        receipt = read(mark)
        assert receipt['inputs']==inputs and receipt['stockSHA']==stock_hash
        assert digest(cached)==receipt['nativeSHA']
    if (OUT/'bundle/files.json').exists():
        assert mark.is_file() and read(OUT/'import.json')==read(OUT/'reopen.json')
        return
    game.guard.idle(game.host)
    temporary = game.host/REL
    if temporary.exists():
        raise RuntimeError('The isolated host already contains this mesh: '+str(temporary))
    cached.parent.mkdir(exist_ok=True,parents=True)
    try:
        if mark.exists():
            shutil.copy2(cached,temporary)
        else:
            for phase in ('import','reopen'):
                with reserve('texture'):
                    game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                                   '-script='+str(Path(__file__).resolve()),*game.guard.FLAGS],
                                  game.host,phase,OUT,dict(os.environ,WF_TRAY739_PHASE=phase,
                                  WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1'))
                assert set(read(OUT/(phase+'.json')))=={NAME}
            assert read(OUT/'import.json')==read(OUT/'reopen.json')
            write(mark,dict(inputs=inputs,nativeSHA=digest(temporary),stockSHA=stock_hash))
        write(OUT/'asset.json',dict(asset=ASSET,cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(ASSET[6:]),'PumpTray739Cook',assets_only=True,
                    container_name='zzzServiceTray739_32_P')
    finally:
        if temporary.is_file():
            os.replace(temporary,cached)
        assert not temporary.exists() and digest(official)==stock_hash
        write(OUT/'host-restored.json',dict(stock=REL.as_posix(),sha256=stock_hash,isolatedHostAssetAbsent=True))


def main(command):
    sys.path[:0] = [str(LAB/'Tools/UI298'),str(LAB/'Tools/RockStation613')]
    import release  # select the Shipping harness before importing the commandlet guard
    from candidate_review import game,observe_stop_request
    observe_stop_request()
    prepare(game)
    if command=='prepare':
        return
    heights = (720,1080) if command=='both' else (int(command),)
    assert set(heights)<={720,1080}
    pump.OUT, pump.PREVIOUS = OUT,BEFORE
    overlays = pump.combined()
    record = read(OBSERVER/'build.json')
    binary = OBSERVER/record['binary']
    assert record['hostRestored'] and digest(binary)==record['sha256']
    for h in heights:
        baseline = read(BEFORE/'review.json')['resolutions'][str(h)]
        seed = BEFORE/str(h)/'crew-seed.json'
        assert digest(seed)==baseline['seedSHA'] and baseline['clientSHA']==record['sha256']
        folder = OUT/str(h)
        if not (folder/'captures.json').exists():
            game.capture('PumpCore737',binary=binary,folder=folder,bundle_dir=overlays,height=h,
                         seed=seed,base_version=738,fixed_step=True)


if os.environ.get('WF_TRAY739_PHASE'):
    editor(os.environ['WF_TRAY739_PHASE'])
elif __name__=='__main__':
    main(sys.argv[1])
