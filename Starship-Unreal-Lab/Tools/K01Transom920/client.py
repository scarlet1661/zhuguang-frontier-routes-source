"""Mount the transom over the four-gear client and reuse its two original cameras."""
import json
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01WideGear919 import client as wide
gear,game,art=wide.gear,wide.game,wide.art
OUT=art.EVIDENCE/HERE.name
OLD=gear.OUT

def stage(model=HERE/'model', out=OUT, old=OLD, layer='z'*86+'K01Transom920_85_P'):
    base=gear.mount(old)
    assert game.digest(base/'files.json')==game.read(old/'playable.json')['bundleSha256']
    with art.background_scope(out,task='Import the stern panel over the previous isolated ship'):
        gear.base.client.stage_rows(game.read(model/'manifest.json')['parts'],model,out,base,layer)

def capture(height, out=OUT, old_bundle=OLD, baseline=None):
    assets=gear.mount(out)
    binary_meta=game.read(wide.OUT/'observer/build.json')
    binary=wide.OUT/'observer'/binary_meta['binary']
    before=wide.OUT/'shipping/wide02'/('film' if height==1080 else 'scout')
    settings=game.read(before/'settings.json')
    if baseline is not None:
        before=Path(game.read(baseline/f'result-{height}.json')['directory'])
    assert game.digest(binary)==settings['captureBinary']
    for name,cam in zip(('FRONT','AFT'),settings['cameras']):
        os.environ['WF_GEAR919_'+name]='X=%f Y=%f Z=%f'%tuple(cam[:3])
        os.environ['WF_GEAR919_'+name+'_AIM']='X=%f Y=%f Z=%f'%tuple(cam[3:6])
        os.environ['WF_GEAR919_'+name+'_FOV']=str(cam[6])
    os.environ['WF_GEAR919_PASS']='scout'
    reference=game.read(before/'phase-110.json')['presentationMetrics']['samples']
    ref={r['file']:r for r in reference}
    part='part_02484'
    native=game.read(assets.parent/'reopen.json')[part]
    names=[f'{v}-{i:03}.png' for v in wide.VIEWS for i in wide.SCOUT]
    def verify(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        assert [s['file'] for s in metrics['samples']]==names
        for s in metrics['samples']:
            old=ref[s['file']]
            for k in ('camera','rotation','fov','exposure','landing','inspectionLiftCm','vpHeight','vpWidth'):
                assert s[k]==old[k],(s['file'],k)
            parts=s['meshParts'];assert set(parts)==set(old['meshParts'])
            for key,actual in parts.items():
                if key!=part:
                    if actual['visible'] or old['meshParts'][key]['visible']:
                        assert actual==old['meshParts'][key],(s['file'],key)
                else:
                    assert actual['triangles']==native['triangles']
                    assert {k:v for k,v in actual.items() if k!='triangles'}=={k:v for k,v in old['meshParts'][key].items() if k!='triangles'}
    folder=out/'shipping'/assets.parent.name/str(height)
    sym=Path(game.read(old_bundle/'playable.json')['executable']).with_suffix('.pdb')
    if not (folder/'phase-110.json').exists():
        with art.background_scope(out,task='Photograph the stern panel in the previous low aft Shipping view'):
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=assets,seed=art.SEED,base_version=821,
                height=height,fixed_step=True,expected_images=names,distribution_check=verify,shipping_symbols=sym)
    report=game.read(folder/'phase-110.json')
    assert report['passed'] and report['actualPackagedClient'] and not report['personalSaveAccessed']
    verify(report['presentationMetrics'])
    game.write(out/f'result-{height}.json',dict(before=str(before),directory=str(folder),bundle=assets.parent.name,triangles=native['triangles']))

def playable(output=OUT, previous=OLD, name='K01-Transom-920'):
    out=gear.mount(output)
    for h in (720,1080):assert game.read(output/f'result-{h}.json')['bundle']==out.parent.name
    old=game.read(previous/'playable.json')
    binary=Path(old['executable'])
    art.prepare_playable(binary,output=output,build_name=name+'-'+out.parent.name,release_manifest=art.NORMAL/'static.json',
                         overlay=out,shipping_symbols=binary.with_suffix('.pdb'))
    meta=game.read(output/'playable.json');launcher=Path(meta['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(old['launcher'],launcher)
    assert game.digest(launcher)==old['launcherSha256']
    game.write(output/'playable.json',dict(meta,launcher=str(launcher),launcherSha256=old['launcherSha256'],installedOnDesktop=False))

if __name__=='__main__':
    gear.base.setup()
    for op in sys.argv[1:]:
        if op=='stage':stage()
        elif op=='playable':playable()
        else:capture(int(op))
