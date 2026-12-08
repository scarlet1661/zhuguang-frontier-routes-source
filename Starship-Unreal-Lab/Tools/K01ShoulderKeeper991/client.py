"""Overlay only the boarding shoulder on MAIN990 and repeat its recorded view."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01LouvreSeat990 import client as camera
from K01Rail970.review import playable

game, art = camera.game, camera.art
previous = camera.out
out = previous.parent / here.name
base = Path(game.read(previous/'selected-assets.json')['directory'])


def run():
    row = game.read(out/'model/manifest.json')['parts'][camera.key]
    stock = game.read(base/'recipe.json')['rows'][camera.key]
    assert (stock['sha256'], stock['asset']) == (row['baseSha256'], row['asset'])
    row['fbx'] = str(out/'model'/row['fbx'])
    mount = camera.stage(prior=base, out=out, here=here, layer='z'*164+'ShoulderKeeper991_153_P',
                         ancestors=camera.mounted_parents(base), packages=[row['asset']],
                         extra_recipe={'rows':{camera.key:row}},
                         native_script=camera.ev/'K01Belly968/native_import.py')
    camera.out, camera.before = out, previous/'shipping'/base.name
    camera.capture(mount)
    small=out/'shipping'/mount.name/'720'
    if not (small/'capture_summary.json').is_file():
        subprocess.run([sys.executable,'-X','utf8',str(camera.ev/'K01LiftDeck960/capture.py'),'capture',
                        '--obs',str(camera.ev/'K01LiftDeck965/observer'),'--mount',str(mount/'mounted'),
                        '--config',str(out/'boarding-camera.json'),'--height','720','--out',str(small)],check=True)
    low=game.read(small/'capture_summary.json')
    full=game.read(small.parent/'capture_summary.json')
    assert low['height']==720 and low['mountFilesSha256']==full['mountFilesSha256']
    assert all(low['samples'][0][k]==full['samples'][0][k] for k in ('camera','rotation','exposure','fov','extension'))
    assert game.read(small/'phase-110.json')['actualPackagedClient']
    playable(out=out,sel=mount,previous_out=previous,prefix='K01-ShoulderKeeper991-')


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(out,task='E2-A sealed shoulder and pump quick keeper'):
        run()
