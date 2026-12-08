from pathlib import Path
import os
import shutil
import subprocess
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShoulderKeeper991 import client as source
camera,game,art=source.camera,source.game,source.art
ev=camera.ev
out=ev/here.name
base=Path(game.read(source.out/'selected-assets.json')['directory'])
metal='/Game/K01Shoulder992/MI_PumpSatin'
finish=dict(parent='/Game/Wayfarer/Materials/M_Industrial',tint=[.459,.437,.387],
            scalars=dict(Roughness=.34,Metallic=.72,Variation=.053,Stain=.003,Broad=.009,Patterned=0.))


def run():
    key=camera.key
    row=game.read(out/'model/manifest.json')['parts'][key]
    stock=game.read(base/'recipe.json')['rows'][key]
    assert (stock['asset'],stock['sha256'])==(row['asset'],row['baseSha256'])
    row['fbx']=str(out/'model'/row['fbx'])
    mount=camera.stage(prior=base,out=out,here=here,layer='z'*165+'ShoulderWrap992_154_P',
        ancestors=camera.mounted_parents(base),packages=[row['asset'],metal],create_packages=[metal],
        dependencies=[finish['parent']],native_script=here/'native.py',
        extra_recipe=dict(rows={key:row},pumpFinish=finish,
                          importerHash=game.digest(ev/'K01Belly968/native_import.py')))
    camera.out,camera.before=out,source.out/'shipping'/base.name
    camera.capture(mount)
    small=out/'shipping'/mount.name/'720'
    if not (small/'capture_summary.json').exists():
        subprocess.run([sys.executable,'-X','utf8',str(ev/'K01LiftDeck960/capture.py'),'capture',
                        '--obs',str(ev/'K01LiftDeck965/observer'),'--mount',str(mount/'mounted'),
                        '--config',str(out/'boarding-camera.json'),'--height','720','--out',str(small)],check=True)
    source.playable(out=out,sel=mount,previous_out=source.out,prefix='K01-ShoulderWrap992-')


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(out,task='E2-A closed shoulder pocket and warm pump cap'):
        run()
