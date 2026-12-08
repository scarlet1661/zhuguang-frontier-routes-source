"""Overlay the two circular display skins and reuse the 1080p R6 yaw observer."""
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842 import client as art

game=art.game
OUT=art.EVIDENCE/HERE.name
PRIOR=art.EVIDENCE/'K01RoofTurret842R6'


def run(small=False):
    OUT.mkdir(exist_ok=True,parents=True)
    before=Path(game.read(PRIOR/'selected-assets.json')['directory'])
    mount=before/'mounted'
    assert game.digest(mount/'files.json')==game.read(PRIOR/'playable.json')['bundleSha256']
    original=PRIOR/'shipping'/before.name/'yaw-clear/1080'
    shots=game.read(original/'captures.json')
    obs=PRIOR/'observer-yaw-clear'
    binary=obs/game.read(obs/'build.json')['binary']
    assert game.digest(binary)==shots['clientSha256']
    if small:
        dest=Path(game.read(OUT/'selected-assets.json')['directory'])
    else:
        rows=game.read(HERE/'model/manifest.json')['parts']
        assert set(rows)=={'SM_K01Def_base_T2','SM_K01Def_yaw'}
        dest=art.stage_rows(rows,HERE/'model',mount,'zzzzzzzzzzzzzK01RoundPlinth_18_P')
        game.write(OUT/'selected-assets.json',dict(directory=str(dest),previous=str(before),meshes={k:r['sha256'] for k,r in rows.items()}))
    height=720 if small else 1080
    folder=OUT/'shipping'/dest.name/'yaw-clear'/str(height)
    refs=shots['samples'][:1] if small else shots['samples']
    names=[s['file'] for s in refs]
    def verify(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        for old,new in zip(refs,metrics['samples'],strict=True):
            assert all(old[k]==new[k] for k in ('file','camera','rotation','fov','exposure','pitch','yaw'))
            assert new['vpHeight']==height and new['vpWidth']==height*16//9
            keyed={p['asset']:p for p in old['turret']}
            assert len(new['turret'])==len(keyed)==5
            for p in new['turret']:
                ref=keyed[p['asset']]
                assert all(p[k]==ref[k] for k in ('world','rotation','parent','visible'))
    if not (folder/'captures.json').exists():
        os.environ['WF_FAR_CHEEK_SINGLE']='1' if small else '0'
        game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=dest/'mounted',seed=art.SEED,
                     base_version=821,height=height,fixed_step=True,expected_images=names,distribution_check=verify)
    verify(game.read(folder/'phase-110.json')['presentationMetrics'])
    if not small:
        art.playable(dest,output=OUT,prior_case=PRIOR,prefix='K01-RoundPlinth-R7-')
    print(folder,flush=True)


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(OUT,task='round K01 display rims in isolated Shipping yaw review'):
        run(small='--small' in sys.argv)
        if '--both' in sys.argv:
            run(small=True)
