"""Build one private shelf and photograph the same locker transaction in MAIN742."""
import json
import os
from pathlib import Path
import shutil
import sys

LAB = Path(__file__).resolve().parents[2]
TOOLS = LAB / 'Tools'
sys.path[:0] = [str(TOOLS/'RockStation613'), str(TOOLS/'UI298'), str(TOOLS)]
from PumpFlanges742.review import dependencies
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

ROOT = LAB/'Automation/Evidence/LockerShelf743'
OUT = ROOT/'r1'
BASE = ROOT.parent/'PumpFlanges742/normal'
HOST = LAB/'Automation/Work/LockerShelf743r1Host'
ASSET = '/Game/Wayfarer/Meshes/batch_014_part_02652'
REL = Path('Content')/(ASSET[6:]+'.uasset')
GRAPHITE = '/Game/Wayfarer/LockerShelf743/Materials/MI_K01_LockerShelf_Graphite'


def capture(variant, height):
    folder = (ROOT if variant=='before' else OUT)/'shipping'/variant/str(height)
    if (folder/'captures.json').is_file():
        return
    seed = BASE/'shipping'/str(height)/'crew-seed.json'
    binary = Path(game.read(BASE/'static.json')['exe'])
    game.capture('PumpCore737', binary=binary, folder=folder, seed=seed, height=height,
                 base_version=742, fixed_step=True, base_content_only=variant=='before',
                 bundle_dir=OUT/'bundle' if variant=='after' else None)


def commandlet(phase):
    attempt=1
    label=phase
    while (OUT/(label+'.log')).exists():
        attempt+=1
        label=f'{phase}-r{attempt}'
    args = [str(game.engine/'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
            '-script='+str(Path(__file__).with_name('native.py')), *game.guard.FLAGS]
    env = dict(os.environ, WF_SHELF_PHASE=phase, WF_SHELF_LAB=str(LAB), WAYFARER_COMMANDLET='1')
    with reserve('texture'):
        game.run_tool(args, HOST, label, OUT, env)
    if not (OUT/(phase+'.json')).exists():
        raise RuntimeError('Missing native receipt in '+phase)


def prepare():
    if (OUT/'bundle/files.json').is_file():
        return
    geometry = game.read(OUT/'geometry.json')
    template = game.host
    HOST.mkdir(parents=True, exist_ok=True)
    files = [Path('HostProject.uproject'), Path('Config/DefaultEngine.ini'), Path('Config/DefaultGame.ini')]
    for rel in files:
        target = HOST/rel
        target.parent.mkdir(exist_ok=True, parents=True)
        if not target.exists():
            shutil.copy2(template/rel, target)
        assert game.digest(target)==game.digest(template/rel)
    game.host, game.project = HOST, str((HOST/'HostProject.uproject').resolve())
    for rel, expected in dependencies(geometry['slots']).items():
        target = HOST/rel
        target.parent.mkdir(exist_ok=True, parents=True)
        if not target.exists():
            shutil.copy2(LAB/rel,target)
        assert game.digest(target)==expected
    target = HOST/REL
    target.parent.mkdir(exist_ok=True, parents=True)
    stock_hash = game.digest(LAB/REL)
    if not (OUT/'stock.json').exists():
        assert stock_hash==game.read(ROOT/'isolation.json')['canonicalSha256']
        assert game.read(ROOT/'stock.json')['collision']['simple']==0
        shutil.copy2(ROOT/'stock.json',OUT/'stock.json')
    if not (OUT/'import.json').exists():
        if target.exists():
            if game.digest(target)!=stock_hash:
                raise RuntimeError('Isolated package differs from baseline before import')
            assert target.resolve().is_relative_to((HOST/'Content/Wayfarer/Meshes').resolve())
            target.unlink()
        commandlet('import')
    if not (OUT/'reopen.json').exists():
        commandlet('reopen')
    imported=game.read(OUT/'import.json')
    reopened=game.read(OUT/'reopen.json')
    stock=game.read(OUT/'stock.json')
    # The editor initializes automatic screen size when loading the serialized mesh.
    # A one-LOD shelf has no transition. Its persisted setting must still match stock.
    assert reopened['screenSizes']==stock['screenSizes']
    if len(stock['lods'])==1:
        imported.pop('screenSizes')
        reopened.pop('screenSizes')
    assert imported==reopened
    native = OUT/'native'/REL
    native.parent.mkdir(exist_ok=True, parents=True)
    shutil.copy2(target, native)
    matrel=Path('Content')/(GRAPHITE[6:]+'.uasset')
    (OUT/'native'/matrel).parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(HOST/matrel,OUT/'native'/matrel)
    game.write(OUT/'asset.json',dict(asset=ASSET,cookSinglePackageNoRefs=True))
    game.bundle(OUT, Path(ASSET[6:]), 'LockerShelf743r1Cook', assets_only=True,
                extra_assets=[GRAPHITE],container_name='zzzzLockerShelf743_45_P')
    assert game.digest(LAB/REL)==stock_hash
    game.write(OUT/'isolation.json',dict(canonicalAsset=str(LAB/REL),canonicalSha256=stock_hash,
               isolatedAsset=str(native),candidateSha256=game.digest(native),clientBase=742,
               privateMaterial=GRAPHITE,materialSha256=game.digest(OUT/'native'/matrel)))


if __name__=='__main__':
    observe_stop_request()
    OUT.mkdir(parents=True, exist_ok=True)
    for arg in sys.argv[1:]:
        if arg=='prepare':
            prepare()
        else:
            variant,h=arg.split('-')
            assert variant in ('before','after') and int(h) in (720,1080)
            capture(variant,int(h))
