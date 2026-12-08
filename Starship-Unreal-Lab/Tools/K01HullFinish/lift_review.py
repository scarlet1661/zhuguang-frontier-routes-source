"""Use the flight-relative lift and work lights of the accepted K-01 gear test."""
import os
from pathlib import Path
from raking import OUT,BASE,w,game
from K01WideGear919 import client as rig
from Workflow.resource_budget import acceptance_session

def run():
    rig.gear.base.setup()
    binary=rig.OUT/'observer'/game.read(rig.OUT/'observer/build.json')['binary']
    symbols=Path(game.read(rig.gear.OUT/'playable.json')['executable']).with_suffix('.pdb')
    mount=Path(game.read(OUT/'selected-assets.json')['directory'])
    full=[1821,-1639,-152,-15,0,72,56]
    eye,aim,fov,_=game.read(OUT/'details.json')['fore-belly']
    near=[eye[0],eye[1],eye[2]+1320,*aim,fov]
    for name,c in zip(('FRONT','AFT'),(full,near)):
        os.environ['WF_GEAR919_'+name]='X=%f Y=%f Z=%f'%tuple(c[:3])
        os.environ['WF_GEAR919_'+name+'_AIM']='X=%f Y=%f Z=%f'%tuple(c[3:6])
        os.environ['WF_GEAR919_'+name+'_FOV']=str(c[6])
    os.environ['WF_GEAR919_PASS']='scout'
    files=[f'{v}-{i:03}.png' for v in rig.VIEWS for i in rig.SCOUT]
    def check(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        assert [s['file'] for s in m['samples']]==files
        assert all(s['inspectionLiftCm']==1320 for s in m['samples'] if s['file'].endswith('092.png'))
    with rig.art.background_scope(OUT,task='View K01 clear of floor and ceiling'),acceptance_session():
        for layer in [BASE,mount]:
            folder=OUT/'underflight'/layer.name
            if not (folder/'phase-110.json').is_file():
                game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=layer/'mounted',seed=rig.art.SEED,base_version=821,
                    height=720,fixed_step=True,expected_images=files,distribution_check=check,shipping_symbols=symbols)
            report=game.read(folder/'phase-110.json')
            assert report['actualPackagedClient'] and report['passed'] and not report['personalSaveAccessed']
            check(report['presentationMetrics'])
if __name__=='__main__':run()
