"""Put the re-proportioned far arm on the accepted 842 C stack, in isolation."""
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01RoofTurret842 import client

OUT = client.EVIDENCE/'K01RoofTurret842R1'
BASE = client.OUT/'assets/285c2fb26dc0'
REFERENCE = client.OUT/'shipping'/BASE.name/'1080'
ARM = 'SM_K01Def_arm'


def run():
    rows = client.game.read(HERE/'model/manifest.json')['parts']
    assert set(rows) == {ARM}
    previous = client.game.read(BASE/'recipe.json')['rows'][ARM]
    row = rows[ARM]
    assert row['sha256'] != previous['sha256'] and previous['sha256'].startswith('7e8c4fee')
    assert all(row[k] == previous[k] for k in
               ('asset','slots','slotAssets','uvChannels','pivot','pivotCm','sourcePivotCm'))
    mounted = BASE/'mounted'
    mounted_sha = client.game.digest(mounted/'files.json')
    assert mounted_sha == client.game.read(REFERENCE/'inputs.json')['mountedSHA256']
    assert mounted_sha == client.game.read(client.OUT/'playable.json')['bundleSha256']
    dest = client.stage_rows(rows, HERE/'model', mounted, 'zzzzzzK01Turret842FarArm_11_P')
    client.game.write(OUT/'selected-assets.json', dict(directory=str(dest), asset=row['asset'],
                      fbxSHA256=row['sha256'], previousFbxSHA256=previous['sha256'],
                      baselineCaptureDirectory=str(REFERENCE), baselineMountedSHA256=mounted_sha))
    print(dest, flush=True)
    print(client.capture(dest, output=OUT, reference=REFERENCE), flush=True)
    client.playable(dest, output=OUT, prior_case=client.OUT, prefix='K01-Turret-C-842R1-')


if __name__ == '__main__':
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL', shell)
    client.use_host_shell()
    with client.background_scope(OUT, task='isolated C far support arm proportions'):
        run()
