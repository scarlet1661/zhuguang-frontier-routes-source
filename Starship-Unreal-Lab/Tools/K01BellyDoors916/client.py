"""Install two replacement leaves over the MAIN915 isolated client."""
from pathlib import Path
import os
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFootShip899.stage import client, art, game, setup

OUT=art.EVIDENCE/HERE.name
BASE=art.EVIDENCE/'K01ForeGear915'
MODEL=HERE/'model'

def stage():
    old=game.read(BASE/'result.json')
    mount=Path(game.read(BASE/'selected-assets.json')['directory'])/'mounted'
    assert game.digest(mount/'files.json')==old['bundleSha256']
    with art.background_scope(OUT,task='Import and reopen the two flush-skin foregear doors'):
        client.stage_rows(game.read(MODEL/'manifest.json')['parts'],MODEL,OUT,mount,'z'*83+'K01BellyDoors916_82_P')

def film(height=720, *, output=OUT, model=MODEL, baseline=BASE, observer=BASE):
    os.environ.update(WF_GEAR907_PASS='motion',WF_GEAR907_FRONT='1',WF_GEAR907_BAY='0')
    before=Path(game.read(baseline/'result.json')['directory'])
    prior=game.read(before/'captures.json')
    rows=game.read(model/'manifest.json')['parts']
    mount=Path(game.read(output/'selected-assets.json')['directory'])/'mounted'
    folder=output/'shipping'/mount.parent.name/str(height)
    build=game.read(observer/'observer/build.json')
    binary=observer/'observer'/build['binary']
    assert game.digest(binary)==build['sha256']==prior['clientSha256']
    files=[s['file'] for s in prior['samples']]
    def verify(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        for shot,reference in zip(metrics['samples'],prior['samples'],strict=True):
            expected_shot=dict(reference,vpWidth=height*16//9,vpHeight=height)
            assert {k:v for k,v in shot.items() if k!='meshParts'}=={k:v for k,v in expected_shot.items() if k!='meshParts'}
            assert shot['meshParts'].keys()==reference['meshParts'].keys()
            for name,original in reference['meshParts'].items():
                expected=dict(original)
                key='SM_K01_Box_'+name.removeprefix('BayGear')
                if key in rows:
                    row=rows[key]
                    expected['triangles']=row['triangles']
                    expected['materials']={k:v+'.'+v.rsplit('/',1)[1] for k,v in row['slotAssets'].items()}
                assert shot['meshParts'][name]==expected,(shot['file'],name)
    syms=Path(game.read(baseline/'playable.json')['executable']).with_suffix('.pdb')
    with art.background_scope(output,task='Photograph flush belly doors through the original Shipping motion'):
        if not (folder/'phase-110.json').exists():
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=mount,seed=art.SEED,base_version=821,
                         height=height,fixed_step=True,expected_images=files,distribution_check=verify,shipping_symbols=syms)
        report=game.read(folder/'phase-110.json')
        verify(report['presentationMetrics'])
        assert report['passed'] and report['actualPackagedClient'] and not any(report[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
        assert game.read(folder/'captures.json')['images']=={f:game.digest(folder/f) for f in files}
        result='result.json' if height==720 else 'result-1080.json'
        game.write(output/result,dict(directory=str(folder),before=str(before),frames=len(files),bundle=mount.parent.name,
                                        bundleSha256=game.digest(mount/'files.json')))

def playable(*, output=OUT, baseline=BASE, prefix='K01-BellyDoors-916-'):
    mount=Path(game.read(output/'selected-assets.json')['directory'])/'mounted'
    shots=game.read(output/'result.json')
    previous=game.read(baseline/'playable.json')
    binary=Path(previous['executable'])
    assert shots['bundleSha256']==game.digest(mount/'files.json')
    assert game.digest(binary)==game.read(Path(shots['directory'])/'captures.json')['clientSha256']
    art.prepare_playable(binary,output=output,build_name=prefix+shots['bundle'],
                         release_manifest=art.NORMAL/'static.json',overlay=mount,shipping_symbols=binary.with_suffix('.pdb'))
    row=game.read(output/'playable.json')
    source=Path(previous['launcher'])
    dest=Path(row['workingDirectory'])/source.name
    if not dest.exists():
        shutil.copy2(source,dest)
    assert game.digest(dest)==previous['launcherSha256']
    game.write(output/'playable.json',dict(row,launcher=str(dest),launcherSha256=previous['launcherSha256'],installedOnDesktop=False))

if __name__=='__main__':
    setup()
    {'stage':stage,'film':film,'hd':lambda:film(1080),'playable':playable}[sys.argv[1]]()
