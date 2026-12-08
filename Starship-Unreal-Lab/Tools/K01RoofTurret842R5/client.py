"""Install only the external arm artwork on top of the R4 isolated mount."""
from pathlib import Path
import os
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842 import client

PRIOR = client.EVIDENCE/'K01RoofTurret842R4'
OUT = client.EVIDENCE/HERE.name

def run():
    base = Path(client.game.read(PRIOR/'selected-assets.json')['directory'])
    original = PRIOR/'shipping'/base.name/'1080'
    mounted = base/'mounted'
    assert client.game.digest(mounted/'files.json')==client.game.read(original/'inputs.json')['mountedSHA256']
    rows = client.game.read(HERE/'model/manifest.json')['parts']
    assert set(rows)=={'SM_K01Def_arm'}
    dest = client.stage_rows(rows,HERE/'model',mounted,'zzzzzzzzzzzK01ArmFinish_16_P')
    client.game.write(OUT/'selected-assets.json',dict(directory=str(dest),previous=str(base),
                      meshes={k:v['sha256'] for k,v in rows.items()}))
    print(client.capture(dest,output=OUT,reference=original),flush=True)
    client.playable(dest,output=OUT,prior_case=PRIOR,prefix='K01-ArmFinish-R5-')

if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    client.use_host_shell()
    with client.background_scope(OUT,task='isolated K01 arm finish'):
        run()
