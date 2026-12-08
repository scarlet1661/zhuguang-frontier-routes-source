"""Record one full two-axis cycle with the mounted R7 artwork and a locked camera."""
import math
import os
from pathlib import Path
import re
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842 import client as art
from K01RoofTurret842R6 import client as camera

OUT=art.EVIDENCE/HERE.name
game=art.game
STEPS=96
EYE=(-405,-775,748)
AIM=(-256,-2,457)
FOV=40


def compose(code):
    begin=code.index('        const bool Single =')
    end=code.index('        Pilot.Camera->bUsePawnControlRotation',begin)
    shot=f'''        const int SampleCount = {STEPS+1};
        const double PhaseAngle = 2.0 * PI * Step / {STEPS}.0;
        const double Yaw = -52.0 * FMath::Sin(PhaseAngle);
        const double Pitch = 21.0 + 27.0 * FMath::Sin(PhaseAngle - PI / 6.0);
        WFFreightPursuit::FState Display{{}};
        Display.Run.Gun.Yaw = Yaw;
        Display.Run.Gun.Pitch = Pitch;
        R.PresentFreightGun405(Display);
        const FVector Eye{EYE};
        const FVector Aim{AIM};
        const FRotator Angle = (Aim-Eye).Rotation();
        const float HFov = {FOV}.f;
'''
    return (code[:begin]+shot+code[end:]).replace('yaw-%02d.png','combined-%03d.png')


def verify(metrics):
    assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
    samples=metrics['samples']
    assert len(samples)==STEPS+1
    names=['SM_K01Def_'+s for s in ('base_T2','yaw','arm','carrier','barrels')]
    for i,row in enumerate(samples):
        assert row['file']==f'combined-{i:03d}.png'
        assert row['dockedAt']=='haven' and row['vpWidth']==1920 and row['vpHeight']==1080
        assert all(row[k]==samples[0][k] for k in ('camera','rotation','fov','exposure'))
        phase=2*math.pi*i/STEPS
        yaw=-52*math.sin(phase)
        pitch=21+27*math.sin(phase-math.pi/6)
        nodes={m['asset'].split('.')[-1]:m for m in row['turret']}
        assert set(nodes)==set(names)
        for j,name in enumerate(names):
            node=nodes[name]
            assert node['visible'] and node['projected']
            if j:
                assert node['parent']==nodes[names[j-1]]['asset']
            angles=[float(v) for v in re.findall(r'=([-\d.]+)',node['rotation'])]
            target=(pitch if j>=3 else 0,yaw if j>=1 else 0,0)
            assert max(abs(a-b) for a,b in zip(angles,target,strict=True))<.002


def run():
    mount=Path(game.read(OUT/'selected-assets.json')['directory'])/'mounted'
    assert game.digest(mount/'files.json')==game.read(OUT/'playable.json')['bundleSha256']
    folder=OUT/'shipping'/mount.parent.name/'combined/1080'
    binary=camera.observer(yaw=True,folder=OUT/'observer-combined',compose=compose)
    if not (folder/'captures.json').exists():
        game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=mount,seed=art.SEED,
                     base_version=821,height=1080,fixed_step=True,
                     expected_images=[f'combined-{i:03d}.png' for i in range(STEPS+1)],distribution_check=verify)
    phase=game.read(folder/'phase-110.json')
    verify(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    assert game.read(folder/'captures.json')['clientSha256']==game.digest(binary)
    print(folder,flush=True)


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(OUT,task='R7 two-axis animation on an isolated review save'):
        run()
