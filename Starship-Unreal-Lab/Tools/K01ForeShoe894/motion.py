"""Capture the mounted fore shoe with the production landing mechanism in Shipping."""
import os
import re
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01RoofTurret842 import client as art
from K01RoofTurret842R6.client import observer

CASE = art.EVIDENCE / HERE.name
OUT = CASE / 'motion'
STEPS = 30


def compose(code):
    start = code.index('        const bool Single =')
    end = code.index('        Pilot.Camera->bUsePawn', start)
    code = code[:start] + f'''
        const int Steps = {STEPS};
        const int SampleCount = 2 * Steps + 1;
        const bool Retracting = Step <= Steps;
        const int Progress = Retracting ? Step : Step - Steps;
        const double LandingSample = Retracting ? 1.-double(Progress)/Steps : double(Progress)/Steps;
        if (Warm == 0) {{
            if (!Need(R.Ship && R.Ship->IsReady(), TEXT("production landing mechanism ready"))) return Result(false);
            R.Ship->SetActorTickEnabled(false);
            R.Ship->SetLanding(Retracting, true);
            R.Ship->SetLanding(!Retracting);
            R.Ship->Advance(float(Progress)/(Steps*.7f));
        }}
        const FVector Eye(730,655,-118);
        const FVector Aim(482,202,-83);
        const FRotator Angle = (Aim - Eye).Rotation();
        const float HFov = 38.f;
''' + code[end:]
    code = code.replace('TEXT("part_02475"),TEXT("part_02476")',
                        'TEXT("part_02205"),TEXT("part_02206"),TEXT("part_02212"),TEXT("part_02218"),TEXT("part_02219")')
    start = code.index('            List Turret;')
    end = code.index('            ShotPath=Directory/Name;', start)
    code = code[:start] + '''
            Name=FString::Printf(TEXT("gear-%03d.png"),Step);
            Images.Add(V(Make({{"file",Name},{"camera",ActualEye.ToString()},{"rotation",ActualAngle.ToString()},
                {"fov",Pilot.Camera->FieldOfView},{"exposure",Exposure},{"landing",LandingSample},{"meshParts",Meshes},
                {"dockedAt",G.Session.Dock()},{"vpHeight",ViewHeight},{"vpWidth",ViewWidth}})).Data);
''' + code[end:]
    return code


def loc(node):
    return np.array([float(v) for v in re.findall(r'=([-\d.]+)', node['location'])])


def verify(metrics):
    assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
    rows = metrics['samples']
    assert len(rows) == 2*STEPS+1
    base = rows[0]['meshParts']
    assert base['forward']['triangles'] == 80817 and base['part_02218']['triangles'] == 184
    assert base['part_02218']['mesh'].startswith('/Game/K01ShellMatch830/Meshes/part_02218.')
    hinge = np.array([500.,150.,-55.])
    for i, row in enumerate(rows):
        assert row['file'] == f'gear-{i:03}.png'
        assert all(row[k] == rows[0][k] for k in ['camera','rotation','exposure','fov'])
        assert row['dockedAt']=='haven' and (row['vpWidth'], row['vpHeight'])==(1280,720)
        gear = row['meshParts']
        assert gear['forward'] == base['forward']
        t = abs(i-STEPS)/STEPS
        assert abs(row['landing'] - t)<1e-6
        u = np.clip((t-.15)/.8, 0., 1.)
        fold = 1-u*u*(3.-2.*u)
        a = -fold*np.pi*.46
        c,s = np.cos(a),np.sin(a)
        rot = np.array([[c,0,s],[0,1,0],[-s,0,c]])
        for key in ['part_02218','part_02219']:
            expected = hinge+rot@(loc(base[key])-hinge)+[0,0,28*fold]
            assert np.linalg.norm(expected-loc(gear[key]))<.05,(i,key,expected,loc(gear[key]))
            assert gear[key]['visible'] == (t>.15)
        v = np.clip(t/.18,0.,1.)
        remaining = 1-v*v*(3.-2.*v)
        for key, travel in [('part_02205',[0,54,0]), ('part_02206',[0,106,-3]), ('part_02212',[0,106,-3])]:
            assert np.linalg.norm(loc(gear[key])-loc(base[key])-np.array(travel)*remaining)<.05,(i,key)


def capture():
    asset = Path(art.game.read(CASE/'selected-assets.json')['directory'])
    playable = art.game.read(CASE/'playable.json')
    assert art.game.digest(asset/'mounted/files.json') == playable['bundleSha256']
    binary = observer(yaw=True, folder=OUT/'observer', compose=compose)
    folder = OUT / 'shipping' / asset.name / '720'
    files = [f'gear-{s:03}.png' for s in range(2*STEPS+1)]
    if not (folder/'captures.json').exists():
        art.game.capture('Distribution725', binary=binary, folder=folder, bundle_dir=asset/'mounted',
            seed=art.SEED, base_version=821, height=720, fixed_step=True, expected_images=files,
            distribution_check=verify, shipping_symbols=Path(playable['executable']).with_suffix('.pdb'))
    phase = art.game.read(folder/'phase-110.json')
    verify(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    receipt = art.game.read(folder/'captures.json')
    assert receipt['clientSha256'] == art.game.digest(binary)
    assert all(art.game.digest(folder/name)==receipt['images'][name] for name in files)
    print(folder, flush=True)


if __name__=='__main__':
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(CASE,task='MAIN894 landing mechanism close-up'):
        capture()
