"""Native reimport and matched ordinary Shipping views for the isolated bedside sample."""
from contextlib import ExitStack
from pathlib import Path
import os
import shutil
import sys
from wall_fabric import LAB,OUT,FOLDER,MAT,TEX
sys.path.insert(0,str(LAB/'Tools/Exterior748'))
from prepare import game,observe_stop_request,reserve
import prepare as exterior
from beacon_distance671 import build

EV=LAB/'Automation/Evidence'
BASE=EV/'K01Bunk782/normal'
SEED=EV/'Circuit16/normal/shipping/720/crew-seed.json'
OWNER='WayfarerRuntime/Private/WayfarerAssets382Audit.inl'
NAMES=['aisle.png','backrest-near.png']

def editor(phase):
    attempt=1
    while (OUT/f'wall-{phase}-{attempt}.log').exists():attempt+=1
    args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
          '-script='+str(Path(__file__).with_name('wall_fabric.py')),*game.guard.FLAGS]
    env=dict(os.environ,WF_DECK_LAB=str(LAB),WF_DECK_PHASE=phase,WF_VISUAL_STUDY_DIR=str(OUT),
             WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
    with reserve('texture'):
        game.run_tool(args,game.host,f'wall-{phase}-{attempt}',OUT,env)
    assert (OUT/f'native-{phase}.json').is_file() and (OUT/f'cotton-{phase}.json').is_file()

def stage():
    exterior.OUT=OUT
    game.guard.idle(game.host)
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/'authorization.json',0)
    geometry=game.read(OUT/'geometry.json')
    assert game.digest(OUT/'K01-Bedside-Continuous-B.blend')==geometry['blendSha256']
    meshes={k:r['asset'] for k,r in geometry['assets'].items()}
    mats={s:'/Game/Wayfarer/Materials/Instances/MI_'+s for r in geometry['assets'].values() for s in r['slots']}
    old=exterior.dependencies(meshes|mats)
    new=[FOLDER+'/'+n for n in (MAT,TEX+'BC',TEX+'N')]
    paths=list(meshes.values())+new
    inputs={p.relative_to(OUT).as_posix():game.digest(p) for f in ('fbx','textures') for p in (OUT/f).glob('*') if p.is_file()}
    assert len(inputs)==6
    if (OUT/'bundle/files.json').exists():
        assert inputs==game.read(OUT/'imported-inputs.json')
        return
    with ExitStack() as stack:
        stack.enter_context(exterior.stage(old))
        for path in new:
            rel=exterior.relative(path)
            target=game.host/rel
            assert target.resolve().is_relative_to((game.host/'Content').resolve()) and not (LAB/rel).exists() and not target.exists()
            target.parent.mkdir(parents=True,exist_ok=True);stack.callback(target.unlink,missing_ok=True)
        if not (OUT/'native-ready.json').exists():
            editor('import');editor('reopen')
            a=game.read(OUT/'native-import.json')
            assert a==game.read(OUT/'native-reopen.json')
            assert game.read(OUT/'cotton-import.json')==game.read(OUT/'cotton-reopen.json')
            for k,v in geometry['assets'].items():
                assert sum(a[k]['lods'][0]['counts'])==v['triangles'] and a[k]['lods'][0]['uv']==2
                assert a[k]['collision']==game.read(OUT/'native-stock.json')[k]['collision']
            assert a['part_00153']['materials'][0][1]==FOLDER+'/'+MAT
            ready={}
            for p in paths:
                rel=exterior.relative(p);dst=OUT/'native'/rel;dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(game.host/rel,dst);ready[rel.as_posix()]=game.digest(dst)
            game.write(OUT/'native-ready.json',ready);game.write(OUT/'imported-inputs.json',inputs)
        else:
            assert inputs==game.read(OUT/'imported-inputs.json')
            for n,h in game.read(OUT/'native-ready.json').items():
                assert game.digest(OUT/'native'/n)==h
                shutil.copy2(OUT/'native'/n,game.host/n)
        game.write(OUT/'asset.json',dict(asset=paths[0],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(paths[0][6:]),'K01BedsideWall783Cook',assets_only=True,extra_assets=paths[1:],
                    container_name='zzzzzzzzzzzzzzzzzzzzzK01WallB_783_P')

def observer():
    src=LAB/'Plugins/WayfarerRuntime/Source'
    released=game.read(BASE/'static.json')['sourceHashes']
    pins={n:LAB/p for n,p in game.read(BASE/'acceptance-plan.json')['options']['baseline_sources'].items()}
    assert all(game.digest(pins.get(n,src/n))==h for n,h in released.items())
    target=OUT/'observer-source'/Path(OWNER).name
    target.parent.mkdir(exist_ok=True,parents=True)
    code=(src/OWNER).read_text(encoding='utf8');anchor='#include "WayfarerBunk782Audit.inl"'
    assert code.count(anchor)==1
    block=Path(__file__).with_name('wall_camera.inl').read_text(encoding='utf8')
    target.write_bytes(code.replace(anchor,block+'\n'+anchor).encode('utf8'))
    pins[OWNER]=target
    dest=OUT/'observer'
    if not (dest/'build.json').is_file():
        game.guard.idle(game.host)
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/'camera-authorization.json',0)
        with reserve('build'):
            build(dest,760,isolated_sources=pins)
    receipt=game.read(dest/'build.json')
    assert receipt['hostRestored'] and receipt['sourceHashes']==dict(released,**{OWNER:game.digest(target)})
    return dest/receipt['binary']

def photos(height):
    binary=observer()
    geo=game.read(OUT/'geometry.json')['assets']
    native=game.read(OUT/'native-stock.json')
    for version in ('before','after'):
        modified=version=='after'
        folder=OUT/'shipping'/version/str(height)
        expected={k:v['triangles'] for k,v in geo.items()} if modified else {k:sum(v['lods'][0]['counts']) for k,v in native.items()}
        def check(metrics):
            assert metrics['normalEntry'] and metrics['normalSessionUnchanged'] and metrics['wallComparison']
            for row in metrics['samples']:
                assert row['partTriangles']==expected,(version,row,expected)
                assert row['fabric']==(MAT if modified else 'MI_mat_0017'),(version,row['fabric'])
        if not (folder/'captures.json').exists():
            game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/'camera-authorization.json',0)
            game.capture('Distribution725',binary=binary,folder=folder,height=height,seed=SEED,base_version=782,
                  bundle_dir=OUT/'bundle' if modified else None,base_content_only=not modified,fixed_step=True,
                  expected_images=NAMES,distribution_check=check)
        record=game.read(folder/'captures.json')
        check(game.read(folder/'phase-110.json')['presentationMetrics'])
        assert record['testOnly'] and record['clientSha256']==game.digest(binary)
        assert all(game.digest(folder/n)==h for n,h in record['images'].items())
    before,after=[game.read(OUT/'shipping'/v/str(height)/'captures.json') for v in ('before','after')]
    for a,b in zip(before['samples'],after['samples'],strict=True):
        assert [a[x] for x in ('file','cameraLocal','targetLocal','fov')]==[b[x] for x in ('file','cameraLocal','targetLocal','fov')]
        assert before['images'][a['file']]!=after['images'][b['file']]
    print('Wall Shipping comparison',height,after['images'],flush=True)

if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='stage':stage()
    elif sys.argv[1]=='observer':print(observer())
    else:photos(int(sys.argv[1]))
