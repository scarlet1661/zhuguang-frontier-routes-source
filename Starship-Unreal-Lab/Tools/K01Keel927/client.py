"""Use the accepted four-foot camera rig on both the baseline and candidate asset stacks."""
import os,sys,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Transom920 import client as transom
from K01Attitude926 import client as attitude
gear,wide,game,art=transom.gear,transom.wide,transom.game,transom.art
OUT=art.EVIDENCE/HERE.name
BASE=art.EVIDENCE/'K01AftPorts924'
OLD=game.read(attitude.OUT/'playable.json')
MODEL=OUT/'model'
def baseline():
    path=gear.mount(BASE)
    assert game.digest(path/'files.json')==OLD['bundleSha256']
    return path
def stage():
    rows=game.read(MODEL/'manifest.json')['parts']
    assert set(rows)=={'batch_013_part_02483'}
    with art.background_scope(OUT,task='Native import, reopen and cook the isolated ventral keel'):
        gear.base.client.stage_rows(rows,MODEL,OUT,baseline(),'z'*90+'K01Keel927_89_P',canopy=True)
def capture(height,after,output=OUT,before=None):
    bundle=gear.mount(output) if after else baseline()
    clip=wide.OUT/'shipping/wide02'/('film' if height==1080 else 'scout')
    settings=game.read(clip/'settings.json')
    binary=wide.OUT/'observer'/game.read(wide.OUT/'observer/build.json')['binary']
    assert game.digest(binary)==settings['captureBinary']
    for name,cam in zip(('FRONT','AFT'),settings['cameras']):
        os.environ['WF_GEAR919_'+name]='X=%f Y=%f Z=%f'%tuple(cam[:3])
        os.environ['WF_GEAR919_'+name+'_AIM']='X=%f Y=%f Z=%f'%tuple(cam[3:6])
        os.environ['WF_GEAR919_'+name+'_FOV']=str(cam[6])
    os.environ['WF_GEAR919_PASS']='scout'
    names=[f'{v}-{n:03}.png' for v in wide.VIEWS for n in wide.SCOUT]
    folder=output/'shipping'/('after-'+bundle.parent.name if after else 'before')/str(height)
    refdir=Path(before) if before else (output/'shipping/before'/str(height) if after else clip)
    reference={s['file']:s for s in game.read(refdir/'phase-110.json')['presentationMetrics']['samples']}
    def verify(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        assert [s['file'] for s in m['samples']]==names
        for s in m['samples']:
            row=reference[s['file']]
            assert all(s[k]==row[k] for k in ('camera','rotation','fov','exposure','landing','inspectionLiftCm','vpHeight','vpWidth'))
            for key,part in s['meshParts'].items():
                if key.startswith('BayGear'):assert part==row['meshParts'][key]
    if not (folder/'captures.json').exists():
        with art.background_scope(output,task='Shoot the entire K01 underside at the two approved fixed views'):
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=bundle,seed=art.SEED,base_version=821,
                height=height,fixed_step=True,expected_images=names,distribution_check=verify,shipping_symbols=Path(OLD['executable']).with_suffix('.pdb'))
    report=game.read(folder/'phase-110.json')
    assert report['actualPackagedClient'] and not report['personalSaveAccessed']
    verify(report['presentationMetrics'])
    if after:game.write(output/f'result-{height}.json',dict(directory=str(folder),before=str(refdir),bundle=bundle.parent.name))
def playable():
    transom.playable(OUT,attitude.OUT,'K01-Keel927')
    assert game.read(OUT/'playable.json')['binarySha256']==OLD['binarySha256']
if __name__=='__main__':
    gear.base.setup()
    for op in sys.argv[1:]:
        if op in ('stage','playable'):globals()[op]()
        else:
            kind,height=op.split('-');assert kind in ('before','after')
            capture(int(height),kind=='after')

