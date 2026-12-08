from pathlib import Path
import shutil,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01FlushLadder932.stage import out as previous,game,gear,art

out=art.EVIDENCE/here.name
old=game.read(previous/'playable.json')
build=game.read(previous/'observer/build.json')
binary=previous/'observer'/build['binary']
prior_capture=Path(game.read(previous/'result.json')['directory'])
assert game.digest(binary)==old['binarySha256']==build['sha256']

def stage():
    pack=gear.mount(previous)
    assert game.digest(pack/'files.json')==old['bundleSha256']
    with art.background_scope(out,task='Import and cook the single B-rim sliding ladder cover'):
        gear.base.client.stage_rows(game.read(out/'model/manifest.json')['parts'],out/'model',out,pack,'z'*96+'K01LadderRim933_95_P',canopy=True)

def capture():
    pack=gear.mount(out);folder=out/'shipping'/pack.parent.name/'1080'
    baseline=game.read(prior_capture/'phase-110.json')['presentationMetrics']['samples']
    names=[f['file'] for f in baseline]
    def verify(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        for a,b in zip(m['samples'],baseline,strict=True):
            for k in ('file','camera','rotation','fov','exposure','vpWidth','vpHeight','ladder'):
                assert a[k]==b[k],(a['file'],k)
            assert a['meshParts']['Roof931Cover']==b['meshParts']['Roof931Cover']
            assert a['climbed'] and a['descended'] and a['roofSupport']
    if not (folder/'captures.json').is_file():
        with art.background_scope(out,task='Capture one full open-close cycle at the saved port camera'):
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=pack,seed=art.SEED,base_version=821,height=1080,fixed_step=True,expected_images=names,distribution_check=verify,shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
    report=game.read(folder/'phase-110.json')
    verify(report['presentationMetrics'])
    assert report['actualPackagedClient'] and report['passed'] and not any(report[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    game.write(out/'result.json',dict(directory=str(folder),binary=game.digest(binary),bundle=pack.parent.name,frames=len(names)-1))

def playable():
    pack=gear.mount(out)
    assert game.read(out/'result.json')['bundle']==pack.parent.name
    art.prepare_playable(binary,output=out,build_name='K01-LadderRim933-'+pack.parent.name,release_manifest=art.NORMAL/'static.json',overlay=pack,shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
    r=game.read(out/'playable.json')
    launcher=Path(r['workingDirectory'])/'逐光.exe'
    if not launcher.is_file():shutil.copy2(old['launcher'],launcher)
    game.write(out/'playable.json',dict(r,launcher=str(launcher),installedOnDesktop=False))

if __name__=='__main__':
    gear.base.setup()
    for name in sys.argv[1:]:dict(stage=stage,capture=capture,playable=playable)[name]()

