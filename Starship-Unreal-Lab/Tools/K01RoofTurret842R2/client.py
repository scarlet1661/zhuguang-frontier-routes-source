"""Import and photograph the revised K-01 support over the actual R1 Shipping stack."""
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01RoofTurret842 import client

PRIOR = client.EVIDENCE / 'K01RoofTurret842R1'
OUT = client.EVIDENCE / 'K01RoofTurret842R2'
ARM = 'SM_K01Def_arm'


def run():
    selected = client.game.read(PRIOR / 'selected-assets.json')
    base = Path(selected['directory'])
    reference = PRIOR / 'shipping' / base.name / '1080'
    old = client.game.read(base / 'recipe.json')['rows'][ARM]
    rows = client.game.read(HERE / 'model/manifest.json')['parts']
    assert set(rows) == {ARM}
    new = rows[ARM]
    assert selected['fbxSHA256'] == old['sha256'] == 'd681e62580382bb809e1849307f7b58eefe8c6b7a950b7a392aa942a28ea4784'
    assert new['sha256'] != old['sha256']
    assert all(new[k] == old[k] for k in ('asset', 'slots', 'slotAssets', 'uvChannels', 'pivot', 'pivotCm', 'sourcePivotCm'))
    mounted = base / 'mounted'
    mounted_sha = client.game.digest(mounted / 'files.json')
    assert mounted_sha == client.game.read(reference / 'inputs.json')['mountedSHA256']
    assert mounted_sha == client.game.read(PRIOR / 'playable.json')['bundleSha256']
    # The existing importer owns a single content-addressed native asset store.
    # R2 selections, pictures and the launchable client use separate directories.
    dest = client.stage_rows(rows, HERE / 'model', mounted, 'zzzzzzzK01Turret842Support_12_P')
    client.game.write(OUT / 'selected-assets.json', dict(
        directory=str(dest), asset=new['asset'], fbxSHA256=new['sha256'], previousFbxSHA256=old['sha256'],
        baselineCaptureDirectory=str(reference), baselineMountedSHA256=mounted_sha))
    print(dest, flush=True)
    print(client.capture(dest, output=OUT, reference=reference), flush=True)
    client.playable(dest, output=OUT, prior_case=PRIOR, prefix='K01-Turret-C-842R2-')


if __name__ == '__main__':
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL', shell)
    client.use_host_shell()
    with client.background_scope(OUT, task='isolated K01 support visual proportion'):
        run()
