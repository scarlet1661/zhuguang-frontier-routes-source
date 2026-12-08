"""Mount the two cosmetic base meshes on the photographed R3 revision."""
from pathlib import Path
import os
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01RoofTurret842 import client

OUT = client.EVIDENCE/HERE.name
PRIOR = client.EVIDENCE/'K01RoofTurret842R3'


def run():
    baseline = Path(client.game.read(PRIOR/'selected-assets.json')['directory'])
    reference = PRIOR/'shipping'/baseline.name/'1080'
    mounted = baseline/'mounted'
    assert client.game.digest(mounted/'files.json') == client.game.read(reference/'inputs.json')['mountedSHA256']
    rows = client.game.read(HERE/'model/manifest.json')['parts']
    assert set(rows) == {'SM_K01Def_yaw', 'SM_K01Def_base_T2'}
    if '--skirt-finish' in sys.argv:
        # The deck is identical to the first R4 capture and is already cooked.
        first = client.EVIDENCE/'K01RoofTurret842/assets/0f972e2c6014'
        original = client.game.read(first/'recipe.json')
        assert original['rows']['SM_K01Def_yaw']['sha256'] == rows['SM_K01Def_yaw']['sha256']
        assert original['baseMounted'] == client.game.digest(mounted/'files.json')
        dest = client.stage_rows({'SM_K01Def_base_T2':rows['SM_K01Def_base_T2']}, HERE/'model',
                                 first/'mounted', 'zzzzzzzzzzK01BaseSkirt_15_P')
    else:
        dest = client.stage_rows(rows, HERE/'model', mounted, 'zzzzzzzzzK01BaseFinish_14_P')
    client.game.write(OUT/'selected-assets.json', dict(directory=str(dest), previous=str(baseline),
                       meshes={k:r['sha256'] for k,r in rows.items()}))
    print(client.capture(dest, output=OUT, reference=reference), flush=True)
    client.playable(dest, output=OUT, prior_case=PRIOR, prefix='K01-BaseFinish-R4-')


if __name__ == '__main__':
    shell = shutil.which('pwsh.exe')
    if shell:
        os.environ.setdefault('WF_AUDIT_POWERSHELL', shell)
    client.use_host_shell()
    with client.background_scope(OUT, task='K01 base surface detail in isolated client'):
        run()
