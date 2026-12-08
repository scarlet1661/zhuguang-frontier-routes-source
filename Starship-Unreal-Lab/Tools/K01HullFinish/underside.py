"""Inspect the lower panels clear of the floor with the accepted two lift-off cameras."""
from pathlib import Path
import os
from whole import OUT, f
from K01WideGear919 import client as rig
from Workflow.resource_budget import acceptance_session

def run():
    rig.gear.base.setup()
    info=f.game.read(rig.OUT/'observer/build.json')
    gear=f.game.read(rig.gear.OUT/'playable.json')
    old,new=[Path(f.game.read(p/'selected-assets.json')['directory']) for p in (f.OUT,OUT)]
    shots=f.game.read(next((rig.OUT/'shipping').glob('*/film/settings.json')))['cameras']
    for name,c in zip(('FRONT','AFT'),shots):
        os.environ['WF_GEAR919_'+name]='X=%f Y=%f Z=%f'%tuple(c[:3])
        os.environ['WF_GEAR919_'+name+'_AIM']='X=%f Y=%f Z=%f'%tuple(c[3:6])
        os.environ['WF_GEAR919_'+name+'_FOV']=str(c[6])
    os.environ['WF_GEAR919_PASS']='scout'
    def check(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        assert len(m['samples'])==10
        assert all(s['inspectionLiftCm']==1320 and s['vpHeight']==720 for s in m['samples'] if s['file'].endswith('092.png'))
    with f.prior.art.background_scope(OUT,task='Both underside views above the hangar floor'),acceptance_session():
        for mount in (old,new):
            folder=OUT/'shipping'/mount.name/'underflight'
            if not (folder/'phase-110.json').exists():
                f.game.capture('Distribution725',binary=rig.OUT/'observer'/info['binary'],folder=folder,
                    bundle_dir=mount/'mounted',seed=rig.art.SEED,base_version=821,height=720,fixed_step=True,
                    expected_images=[f'{v}-{i:03}.png' for v in rig.VIEWS for i in rig.SCOUT],
                    distribution_check=check,shipping_symbols=Path(gear['executable']).with_suffix('.pdb'))
            phase=f.game.read(folder/'phase-110.json')
            assert phase['actualPackagedClient'] and not phase['personalSaveAccessed']
            check(phase['presentationMetrics'])
if __name__=='__main__':run()

