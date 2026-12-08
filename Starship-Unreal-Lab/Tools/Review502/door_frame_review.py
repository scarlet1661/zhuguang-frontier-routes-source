"""Inspect the private industrial-port door frame over the released MAIN716 content."""
import os
import shutil
from pathlib import Path
import sys

from tray_review import family, game, layout, observe_stop_request, reserve

out = game.lab/'Automation/Evidence/DoorFrame717'
package = family/'candidate-berth-door-frame-p0'
asset = '/Game/Industrial495/Interior/SM_W06I_SpineWallsFrame'
stock = '/Game/Station434/Meshes/SM_W05_Spine_Walls'
base = game.lab/'Automation/Evidence/Counter716'


def assembly():
    table = game.read(base/'bundle/assembly.json')
    assert table == game.read(game.lab/layout)
    assert len(table['pieces']) == 28
    row, = [r for r in table['pieces'] if r['id']=='industrial_exchange/interior/004']
    assert row['asset']==stock and row['locationUeCm']==[0.,9450.,-165.]
    return table,row


def native(revision):
    _, row = assembly()
    fbx = package/'fbx/SM_W06I_SpineWallsFrame.fbx'
    expected = ('93e16d678876f5f4dd7e7cf4700367070f152000ac9574b164c7dd2a9b2b3336' if revision=='p0'
                else '56e7a4804840236479cbb34cd73f83eca372128258cb6ed7c7f0187b8c73e55c')
    assert game.digest(fbx)==expected
    if revision=='p1':
        manifest=package/'SHA256SUMS.txt'
        assert game.digest(manifest)=='3ce1821e072d015652bad848a2f0f81d7c5f4fbdd0df802188f19a4a97229598'
        for line in manifest.read_text('utf-8-sig').splitlines():
            sha,name=line.split(maxsplit=1)
            path=(package/name).resolve()
            assert path.is_relative_to(package.resolve()) and game.digest(path)==sha
    destination = out/'native'
    destination.mkdir(parents=True,exist_ok=True)
    game.guard.idle(game.host)
    rel = Path('Content')/(stock[6:]+'.uasset')
    assert game.digest(game.lab/rel) == row['uassetSha256']
    if not (game.host/rel).exists():
        (game.host/rel).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(game.lab/rel,game.host/rel)
    assert game.digest(game.host/rel) == row['uassetSha256']
    for phase in ('create','reopen'):
        if (destination/(phase+'.json')).is_file():
            continue
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                           '-script='+str(Path(__file__).with_name('door_frame_native.py')),*game.guard.FLAGS],
                          game.host,phase,destination,dict(os.environ,WF496_PHASE=phase,WF496_OUT=str(destination),
                           WF496_LAB=str(game.lab),WF_DOOR_FRAME_REV=revision,WAYFARER_COMMANDLET='1'))
    r = game.read(destination/'reopen.json')
    assert r == game.read(destination/'create.json') and r['asset']==asset
    game.write(out/'asset.json',dict(asset=asset,meshInput=game.digest(fbx)))


def cook():
    table, row = assembly()
    row['asset'] = asset
    game.bundle(out, Path(asset[6:]),out.name+'Cook',assembly=table,assembly_mount=layout.relative_to('Content').as_posix())
    # MAIN716 already mounts a numbered override for the assembly. Stage this
    # private bundle at a higher patch priority for the isolated candidate.
    folder=out/'overlay'
    folder.mkdir(exist_ok=True)
    packed={}
    for name,sha in game.read(out/'bundle/files.json').items():
        dest=folder/('IndustrialDoorFrame717_5_P'+Path(name).suffix)
        if not dest.exists():
            os.link(out/'bundle'/name,dest)
        assert game.digest(dest)==sha
        packed[dest.name]=sha
    game.write(folder/'files.json',packed)


if __name__=='__main__':
    observe_stop_request()
    mode = sys.argv[1]
    revision = sys.argv[2] if len(sys.argv)>2 else 'p0'
    assert revision in ('p0','p1')
    if revision=='p1':
        out=out.with_name('DoorFrame717r1')
        package=package.with_name('candidate-berth-door-frame-p1')
        asset+='R1'
    if mode in ('720','1080'):
        game.capture('Hall501',folder=out/'shipping'/mode,bundle_dir=out/'overlay',height=int(mode),
                     base_version=716,seed=game.lab/'Automation/Evidence/Review500/industrial-seed.json')
    else:
        if mode=='import':native(revision)
        elif mode=='cook':cook()
        else:raise ValueError(mode)
