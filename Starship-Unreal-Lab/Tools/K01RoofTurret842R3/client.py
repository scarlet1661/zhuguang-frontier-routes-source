"""Layer the approved-camera art revision on top of the last isolated build."""
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842 import client

OUT=client.EVIDENCE/HERE.name
PRIOR=client.EVIDENCE/'K01RoofTurret842R2'


def run():
    old=client.game.read(PRIOR/'selected-assets.json')
    baseline=Path(old['directory'])
    assert old['fbxSHA256'].startswith('3245d8e7')
    ref=PRIOR/'shipping'/baseline.name/'1080'
    mounted=baseline/'mounted'
    assert client.game.digest(mounted/'files.json')==client.game.read(ref/'inputs.json')['mountedSHA256']
    rows=client.game.read(HERE/'model/manifest.json')['parts']
    assert set(rows)==set(client.NAMES)
    dest=client.stage_rows(rows,HERE/'model',mounted,'zzzzzzzzK01CastBase_13_P')
    client.game.write(OUT/'selected-assets.json',dict(directory=str(dest), previous=str(baseline),
                     meshes={k:v['sha256'] for k,v in rows.items()}))
    print(client.capture(dest,output=OUT,reference=ref),flush=True)
    client.playable(dest,output=OUT,prior_case=PRIOR,prefix='K01-Turret-C-842R3-')


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    client.use_host_shell()
    with client.background_scope(OUT,task='isolated visual arm and plinth'):
        run()
