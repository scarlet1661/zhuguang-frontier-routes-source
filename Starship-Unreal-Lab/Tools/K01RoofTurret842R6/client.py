"""Photograph the far cheek in the existing Shipping renderer with a fixed pitch sequence."""
from pathlib import Path
import os
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01RoofTurret841Scope import capture as basis
from K01RoofTurret842 import client as art

game = art.game
OUT = art.EVIDENCE / HERE.name
PRIOR = art.EVIDENCE / 'K01RoofTurret842R5'
SOURCE = art.BASELINE / 'observer'


def observer(wide=False, yaw=False, *, folder=None, compose=None):
    folder = folder or OUT / ('observer-yaw-clear' if yaw else 'observer-wide' if wide else 'observer')
    folder.mkdir(parents=True, exist_ok=True)
    hashes = game.read(SOURCE/'build.json')['sourceHashes'].copy()
    pins = {k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    header = 'WayfarerRuntime/Private/WayfarerExteriorPresentation411.h'
    pins[header] = art.EVIDENCE/'K01Cowl834/observer'/Path(header).name
    owner = basis.observe.OWNER
    path = folder/Path(owner).name
    code = (SOURCE/path.name).read_text('utf8')
    start = code.index('        const bool DetailOnly')
    end = code.index('        Pilot.Camera->bUsePawn', start)
    code = code[:start]+'''        const bool Single = FPlatformMisc::GetEnvironmentVariable(TEXT("WF_FAR_CHEEK_SINGLE")) == TEXT("1");
        const int SampleCount = Single ? 1 : 33;
        const double Pitch = 21.0 - 27.0 * FMath::Cos(2.0 * PI * Step / 32.0);
        WFFreightPursuit::FState Display{};
        Display.Run.Gun.Pitch = Pitch;
        R.PresentFreightGun405(Display);
        const FVector Eye(-495,-405,615);
        const FVector Aim(-271,-3,460);
        const FRotator Angle = (Aim-Eye).Rotation();
        const float HFov = 32.f;
''' + code[end:]
    code = code.replace('if (++Warm<90)', 'if (++Warm<(Step==0 ? 90 : 5))', 1)
    start = code.index('            Name=Close ? TEXT("roof-service.png")')
    end = code.index('            Images.Add(',start)
    code = code[:start]+'            Name=FString::Printf(TEXT("pitch-%02d.png"),Step);\n'+code[end:]
    code = code.replace('{"camera",ActualEye.ToString()}', '{"pitch",Pitch},{"camera",ActualEye.ToString()}',1)
    code = code.replace('if (++Step==(DetailOnly ? 1 : ViewHeight>=1080 ? 3 : 2) || !Candidate)', 'if (++Step==SampleCount)')
    if wide:
        code = code.replace('Single ? 1 : 33','Single ? 1 : 3')
        code = code.replace('21.0 - 27.0 * FMath::Cos(2.0 * PI * Step / 32.0)','-6.0 + 27.0 * Step')
        code = code.replace('Eye(-495,-405,615)','Eye(-615,-585,695)').replace('Aim(-271,-3,460)','Aim(-248,-3,498)')
        code = code.replace('HFov = 32.f','HFov = 38.f')
    if yaw:
        code = code.replace('Single ? 1 : 33','Single ? 1 : 49')
        code = code.replace('21.0 - 27.0 * FMath::Cos(2.0 * PI * Step / 32.0)','12.0')
        code = code.replace('Display.Run.Gun.Pitch = Pitch;', '''Display.Run.Gun.Pitch = Pitch;
        const double Yaw = -52.0 * FMath::Sin(2.0 * PI * Step / 48.0);
        Display.Run.Gun.Yaw = Yaw;''')
        code = code.replace('Eye(-495,-405,615)','Eye(-638,586,705)').replace('Aim(-271,-3,460)','Aim(-255,0,434)')
        code = code.replace('HFov = 32.f','HFov = 38.f')
        code = code.replace('FScreenshotRequest::RequestScreenshot(ShotPath,true,false);',
                            'FScreenshotRequest::RequestScreenshot(ShotPath,false,false);',1)
        code = code.replace('pitch-%02d.png','yaw-%02d.png').replace('{"pitch",Pitch}','{"pitch",Pitch},{"yaw",Yaw}')
    if compose is not None:
        code = compose(code)
    path.write_bytes(code.encode('utf8'))
    pins[owner] = path
    hashes[owner] = game.digest(path)
    receipt = folder/'build.json'
    if not receipt.exists() or game.read(receipt)['sourceHashes'] != hashes:
        game.guard.idle(basis.H)
        with art.exterior.reserve('build'):
            basis.observe.build(folder,809,isolated_sources=pins)
    built = game.read(receipt)
    assert built['sourceHashes']==hashes and built['hostRestored']
    binary = folder/built['binary']
    assert game.digest(binary)==built['sha256']
    return binary


def capture(binary, mount, label, single, height=1080, yaw=False):
    folder = OUT / 'shipping' / label / str(height)
    count = 49 if yaw else 1 if single else (3 if height==720 else 33)
    axis = 'yaw' if yaw else 'pitch'
    names = [f'{axis}-{i:02d}.png' for i in range(count)]
    os.environ['WF_FAR_CHEEK_SINGLE'] = '1' if single else '0'
    def verify(metrics):
        assert metrics['passed'] and metrics['normalSessionUnchanged'] and metrics['normalEntry']
        samples = metrics['samples']
        assert [s['file'] for s in samples]==names
        for s in samples:
            assert all(s[k]==samples[0][k] for k in ('camera','exposure','fov','rotation'))
            assert s['dockedAt']=='haven'
            nodes = {m['asset'].split('.')[-1]:m for m in s['turret']}
            fixed = nodes['SM_K01Def_arm']
            moving = nodes['SM_K01Def_carrier']
            upper = nodes['SM_K01Def_barrels']
            pitch = lambda m:float(m['rotation'].split()[0].split('=')[1])
            assert moving['parent']==fixed['asset'] and upper['parent']==moving['asset']
            assert abs(pitch(fixed))<.001 and abs(pitch(moving)-s['pitch'])<.002 and upper['rotation']==moving['rotation']
            if yaw:
                base, turn = nodes['SM_K01Def_base_T2'], nodes['SM_K01Def_yaw']
                assert turn['parent']==base['asset'] and fixed['parent']==turn['asset']
                assert (base['rotation'],base['world'])==(home['rotation'],home['world'])
                for piece in (turn,fixed,moving,upper):
                    assert abs(float(piece['rotation'].split()[1][2:])-s['yaw'])<.002
                assert all(n['visible'] and n['projected'] for n in nodes.values())
    if yaw:
        original = game.read(OUT/'shipping'/label.parent/'1080/phase-110.json')['presentationMetrics']['samples'][0]
        home = next(m for m in original['turret'] if m['asset'].endswith('.SM_K01Def_base_T2'))
    if not (folder/'captures.json').exists():
        game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=mount,seed=art.SEED,
                     base_version=821,height=height,fixed_step=True,expected_images=names,distribution_check=verify)
    verify(game.read(folder/'phase-110.json')['presentationMetrics'])
    return folder


def run(mode):
    binary = observer(wide=mode=='wide',yaw=mode=='yaw')
    prior = Path(game.read(PRIOR/'selected-assets.json')['directory'])
    if mode=='observer':
        return
    if mode=='before':
        capture(binary,prior/'mounted','R5',True)
        return
    if mode=='wide':
        dest = Path(game.read(OUT/'selected-assets.json')['directory'])
        capture(binary,dest/'mounted',dest.name,False,720)
        return
    if mode=='yaw':
        dest = Path(game.read(OUT/'selected-assets.json')['directory'])
        mount = dest/'mounted'
        assert game.digest(mount/'files.json')==game.read(OUT/'playable.json')['bundleSha256']
        capture(binary,mount,Path(dest.name)/'yaw-clear',False,yaw=True)
        return
    rows = game.read(HERE/'model/manifest.json')['parts']
    dest = art.stage_rows(rows,HERE/'model',prior/'mounted','zzzzzzzzzzzzK01FarArm_17_P')
    game.write(OUT/'selected-assets.json',dict(directory=str(dest),previous=str(prior),meshes={k:v['sha256'] for k,v in rows.items()}))
    capture(binary,dest/'mounted',dest.name,False)
    art.playable(dest,output=OUT,prior_case=PRIOR,prefix='K01-FarCheek-R6-')


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    art.use_host_shell()
    with art.background_scope(OUT,task='isolated roof artwork pitch review'):
        run(sys.argv[1])
