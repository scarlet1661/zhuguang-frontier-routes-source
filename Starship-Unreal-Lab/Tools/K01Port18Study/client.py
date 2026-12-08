"""Mount the ten-port layout and capture it using the existing packaged observer."""
from pathlib import Path
import json, os, sys, shutil
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Transom920 import client as host
art,game,wide,gear=host.art,host.game,host.wide,host.gear
OUT=art.EVIDENCE/HERE.name
BASE=art.EVIDENCE/'K01TransomLocks921'

def stage():
    old=gear.mount(BASE)
    assert game.digest(old/'files.json')==game.read(BASE/'playable.json')['bundleSha256']
    folder=OUT/'client-model-r1'
    crossings=game.read(folder/'crossings.json')
    assert len(crossings)==10 and not any(crossings.values())
    assert game.read(folder/'camera-rim.json')=={
        'side-port':{'part_02527':80},'side-starboard':{'part_02528':80}}
    with art.background_scope(OUT,task='Import, reopen and cook ten fixed manoeuvring outlets on the isolated hull'):
        gear.base.client.stage_rows(game.read(folder/'manifest.json')['parts'],folder,OUT,old,'z'*88+'K01Port922_87_P',canopy=True)

def capture(mode):
    assets=gear.mount(OUT)
    observer=game.read(wide.OUT/'observer/build.json')
    binary=wide.OUT/'observer'/observer['binary']
    previous=game.read(wide.OUT/'shipping/wide02/film/settings.json')
    assert game.digest(binary)==previous['captureBinary']
    aft=previous['cameras'][1]
    height=720 if mode=='original720' else 1080
    if mode in ('original','original720'):
        poses=previous['cameras']
    elif mode=='layout-r2':
        # Both point at ship centre. The lifted sample gives the underside view safe
        # space above the hangar floor; camera position is fixed in hangar coordinates.
        poses=[[-220,-150,1320,-220,0,130,108],[-230,-120,70,-230,0,0,100]]
    elif mode=='cheek':
        poses=[[1010,-745,85,611,-326,223,36],aft]
    elif mode=='starboard':
        poses=[[1010,745,85,611,326,223,36],aft]
    else:raise ValueError(mode)
    for name,cam in zip(('FRONT','AFT'),poses):
        os.environ['WF_GEAR919_'+name]='X=%f Y=%f Z=%f'%tuple(cam[:3])
        os.environ['WF_GEAR919_'+name+'_AIM']='X=%f Y=%f Z=%f'%tuple(cam[3:6])
        os.environ['WF_GEAR919_'+name+'_FOV']=str(cam[6])
    os.environ['WF_GEAR919_PASS']='scout'
    refdir=Path(game.read(BASE/f'result-{height}.json')['directory'])
    ref=game.read(refdir/'phase-110.json')['presentationMetrics']['samples']
    native=game.read(assets.parent/'reopen.json')
    files=[f'{v}-{i:03}.png' for v in wide.VIEWS for i in wide.SCOUT]
    def check(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        assert [s['file'] for s in metrics['samples']]==files
        for s,b in zip(metrics['samples'],ref):
            for key in ('exposure','landing','inspectionLiftCm','vpWidth','vpHeight'):
                assert s[key]==b[key],(mode,s['file'],key)
            if mode in ('original','original720'):
                assert all(s[k]==b[k] for k in ('rotation','fov','camera'))
            assert s['meshParts']['part_02484']['triangles']==native['part_02484']['triangles']
    folder=OUT/'shipping'/assets.parent.name/mode
    if not (folder/'phase-110.json').exists():
        with art.background_scope(OUT,task='Photograph the shoulder outlet layout in normal Shipping'):
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=assets,seed=art.SEED,base_version=821,
                height=height,fixed_step=True,expected_images=files,distribution_check=check,
                shipping_symbols=Path(game.read(BASE/'playable.json')['executable']).with_suffix('.pdb'))
    report=game.read(folder/'phase-110.json')
    assert report['actualPackagedClient'] and report['passed'] and not report['personalSaveAccessed']
    check(report['presentationMetrics'])
    game.write(folder/'settings.json',dict(cameras=poses,before=str(refdir),bundle=assets.parent.name))

def playable():
    overlay=gear.mount(OUT)
    for mode in ('original','layout-r2','cheek','starboard'):
        assert game.read(OUT/'shipping'/overlay.parent.name/mode/'phase-110.json')['passed']
    old=game.read(BASE/'playable.json')
    binary=Path(old['executable'])
    art.prepare_playable(binary,output=OUT,build_name='K01-ShoulderPorts-922-'+overlay.parent.name,
        release_manifest=art.NORMAL/'static.json',overlay=overlay,shipping_symbols=binary.with_suffix('.pdb'))
    meta=game.read(OUT/'playable.json')
    launcher=Path(meta['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(old['launcher'],launcher)
    assert game.digest(launcher)==old['launcherSha256']
    game.write(OUT/'playable.json',dict(meta,launcher=str(launcher),installedOnDesktop=False))

if __name__=='__main__':
    gear.base.setup()
    for op in sys.argv[1:]:
        if op=='stage':stage()
        elif op=='playable':playable()
        else:capture(op)
