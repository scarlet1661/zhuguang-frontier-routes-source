from pathlib import Path
import sys,os
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Carrier911 import client as prior
from K01ForeFootShip899.stage import client,art,game,setup
OUT=art.EVIDENCE/HERE.name

def stage():
    base=Path(game.read(prior.OUT/'selected-assets.json')['directory'])/'mounted'
    assert base.parent.name==game.read(prior.OUT/'result.json')['bundle']
    with art.background_scope(OUT,task='Import and reopen the wider upper carrier'):
        client.stage_rows(game.read(HERE/'model/manifest.json')['parts'],HERE/'model',OUT,base,'z'*81+'K01Carrier912_80_P')

def film():
    os.environ.update(WF_GEAR907_PASS='motion',WF_GEAR907_FRONT='1',WF_GEAR907_BAY='0')
    before=Path(game.read(prior.OUT/'result.json')['directory'])
    old=game.read(before/'phase-110.json')['presentationMetrics']['samples']
    rows=game.read(HERE/'model/manifest.json')['parts']
    faces={name.replace('SM_K01_Box_', 'BayGear'):row['triangles'] for name,row in rows.items()}
    def verify(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        for a,b in zip(m['samples'],old,strict=True):
            for k in ('file','camera','rotation','fov','exposure','landing','lightCd','frontCd','bayCd','frontPos','bayPos','vpWidth','vpHeight'):
                assert a[k]==b[k],(k,a['file'])
            assert a['meshParts'].keys()==b['meshParts'].keys()
            for k,v in a['meshParts'].items():
                base=b['meshParts'][k]
                if k in faces:
                    assert v['triangles']==faces[k]
                    assert {**v,'triangles':base['triangles']}==base
                else:assert v==base,(k,a['file'])
    mount=Path(game.read(OUT/'selected-assets.json')['directory'])/'mounted'
    report=game.read(prior.prior.prior.OUT/'observer/build.json');binary=prior.prior.prior.OUT/'observer'/report['binary']
    assert game.digest(binary)==report['sha256']
    syms=Path(game.read(prior.prior.prior.prev.BASE/'playable.json')['executable']).with_suffix('.pdb')
    folder=OUT/'shipping'/mount.parent.name/'720';files=[s['file'] for s in old]
    with art.background_scope(OUT,task='Capture both upper carrier cheeks through the full gear cycle'):
        if not (folder/'phase-110.json').exists():
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=mount,seed=art.SEED,base_version=821,
                         height=720,fixed_step=True,expected_images=files,distribution_check=verify,shipping_symbols=syms)
        phase=game.read(folder/'phase-110.json');verify(phase['presentationMetrics'])
        assert phase['passed'] and phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
        assert set(files)=={p.name for p in folder.glob('*.png')}
        game.write(OUT/'result.json',dict(directory=str(folder),before=str(before),frames=len(files),bundle=mount.parent.name))

if __name__=='__main__':
    setup()
    {'stage':stage,'film':film}[sys.argv[1]]()
