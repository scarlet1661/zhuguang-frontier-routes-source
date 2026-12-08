"""Reduce the rolled-in shading of the K-01 painted flats on the released mount."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01PlainOuterFrame998 import client as prior
from K01HullSkin942.paint import HATCH, ease, field
from Workflow.exterior1000 import BUNDLE
from Workflow.resource_budget import acceptance_session

game, camera = prior.game, prior.camera
OUT = camera.ev / HERE.name
BASE = Path(game.read(prior.out / 'selected-assets.json')['directory'])
ROOT = '/Game/K01HullSkin941/'
MASK = 'T_K01_ShoulderSkin_Masks'
SLOPE = 'T_K01_PressedSkin_Slope'
LID = [(-397,36),(-390,32),(-285,32),(-278,39),(-278,158),(-286,167),(-390,167),(-397,159)]


def make_maps():
    # Two handed shoulders share ship-rest coordinates. Fade out before the
    # physical hem, keeper, rolled metal, and the narrow stamped detail.
    x = -1260 + (np.arange(2048, dtype='f') + .5)*1130/2048
    gates = []
    for top in (False, True):
        v = (220 if top else -60) + (np.arange(1024, dtype='f')+.5)*(525 if top else 440)/1024
        xx, vv = np.meshgrid(x, v)
        inner = field(xx, vv, HATCH if top else LID)
        latch = np.hypot((xx+565)/22, (vv-449)/13) if top else np.hypot((xx+385)/9, (vv-98)/24)
        gates.append(ease((inner-3)/10)*ease((latch-1)/.6))
    gate = np.concatenate(gates)
    selected = lambda tag: Path(game.read(camera.ev/tag/'selected-assets.json')['directory'])
    normal = selected('K01HullSkin943')
    shade = selected('K01HullSkin946')
    baseline = game.read(BASE/'recipe.json')
    inputs = [(ROOT+SLOPE, normal/(SLOPE+'.png'), game.read(normal/'recipe.json')[SLOPE]),
              (ROOT+MASK, shade/(MASK+'.png'), game.read(shade/'recipe.json')['png']),
              (prior.mask, prior.out/(MASK+'.png'), baseline['pngSha'])]
    result = {}
    for asset, source, expected in inputs:
        assert game.digest(source)==expected
        old = np.array(Image.open(source).convert('RGB'))
        image = old.copy()
        if asset.endswith(SLOPE):
            image[:,:,:2] = np.rint(128+(old[:,:,:2].astype('f')-128)*(1-.80*gate[:,:,None])).astype('uint8')
        else:
            # Remove the broad painted shadow of the old draw. Its fine grain,
            # worn metal and contact polish remain on their own channels.
            low = np.asarray(Image.fromarray(old[:,:,0]).filter(ImageFilter.GaussianBlur(7))).astype('f')
            image[:,:,0] = np.rint(np.clip(old[:,:,0]-.78*gate*(low-128),0,255)).astype('uint8')
            assert np.array_equal(old[:,:,1:],image[:,:,1:])
        changed = np.any(old!=image,axis=2)
        assert changed.any() and not changed[gate==0].any()
        dest = OUT/'maps'/(asset.split('/')[-1]+'.png')
        dest.parent.mkdir(exist_ok=True,parents=True)
        Image.fromarray(image).save(dest)
        result[asset] = dict(source=expected,file=str(dest),sha256=game.digest(dest),
                             changedTexels=int(changed.sum()))
    return result


def capture(mount, name, eye, aim, fov):
    folder=OUT/'shipping'/mount.name/name
    if not (folder/'capture_summary.json').is_file():
        subprocess.run([sys.executable,'-X','utf8',str(camera.ev/'K01LiftDeck960/capture.py'),'capture',
                        '--obs',str(camera.ev/'K01LiftDeck965/observer'),'--mount',str(mount/'mounted'),
                        '--eye',*map(str,eye),'--aim',*map(str,aim),'--fov',str(fov),'--height','720',
                        '--poses','1:ground.png','--out',str(folder)],check=True)
    return folder


def run():
    assert game.digest(BASE/'mounted/files.json')==BUNDLE
    maps=make_maps()
    mount=camera.stage(prior=BASE,out=OUT,here=HERE,layer='z'*173+'HullFinish_162_P',
                       ancestors=camera.mounted_parents(BASE),packages=list(maps),extra_recipe={'maps':maps})
    cases = {}
    for name, eye, aim, fov in [('shoulder',[-365,1450,365],[-575,610,150],63),
                                ('stern',[-3000,2100,1000],[-87.6,42.0142,123.3931],64),
                                ('boarding',[1266.192681,2310.751,515.187958],[-87.6,42.0142,123.3931],76)]:
        before=prior.out/'shipping'/BASE.name/'720' if name=='shoulder' else capture(BASE,name,eye,aim,fov)
        after=capture(mount,name,eye,aim,fov)
        reports=[game.read(p/'capture_summary.json') for p in (before,after)]
        assert [r['mountFilesSha256'] for r in reports]==[BUNDLE,game.digest(mount/'mounted/files.json')]
        for key in ('localEye','localAim','fov','height','seedSha256','binarySha256'):
            assert reports[0][key]==reports[1][key],key
        assert reports[0]['samples']==reports[1]['samples']
        for p in before,after:
            audit=game.read(p/'phase-110.json')
            assert audit['passed'] and audit['actualPackagedClient'] and not audit['personalSaveAccessed']
        cases[name]=[str(p/'ground.png') for p in (before,after)]
    game.write(OUT/'views.json',cases)


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    prior.art.use_host_shell()
    with prior.art.background_scope(OUT,task='Isolated K-01 hull finish'), acceptance_session():
        run()
