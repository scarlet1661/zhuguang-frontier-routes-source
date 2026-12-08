"""Photograph a complete gear cycle with the MAIN904 light and a fixed belly view."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01ForeFootLamp904 import capture as lamp

game = lamp.game
OUT = lamp.art.EVIDENCE / HERE.name
FILES = [f'cycle-{i:03}.png' for i in range(101)]


def build():
    owner = Path(lamp.basis.observe.OWNER).name
    folder = lamp.OUT / 'observer'
    source_path = folder / owner
    assert game.digest(source_path) == game.read(folder/'build.json')['sourceHashes'][lamp.basis.observe.OWNER]
    source = source_path.read_text('utf8')
    first = source.index('        constexpr int SampleCount=16;')
    end = source.index('        static TWeakObjectPtr<USpotLightComponent>', first)
    source = source[:first] + '''        constexpr int Half = 50, SampleCount = Half*2+1;
        const double LandingSample = FMath::Abs(Step-Half)/double(Half);
''' + source[end:]
    first = source.index('            if(!Step){R.Ship->SetActorTickEnabled')
    end = source.index('        Pilot.Camera->bUsePawnControlRotation', first)
    source = source[:first] + '''            if (Step==0) {
                R.Ship->SetActorTickEnabled(false);
                R.Ship->SetLanding(true,true);
                R.Ship->SetLanding(false);
                Lamp->SetIntensity(22.f);
            } else {
                if (Step==Half+1) R.Ship->SetLanding(true);
                const float EndSlack = (Step==Half || Step==2*Half) ? 0.00001f : 0.f;
                R.Ship->Advance(1.f/(Half*.7f)+EndSlack);
            }
        }
        const FVector Eye(762,382,-154), Aim(538,181,-83);
        const FRotator Angle=(Aim-Eye).Rotation();
        const float HFov=58.f;
''' + source[end:]
    first = source.index('            Name=Step==0 ? TEXT("side-off')
    end = source.index('            Images.Add', first)
    source = source[:first] + '            Name=FString::Printf(TEXT("cycle-%03d.png"),Step);\n' + source[end:]
    source = source.replace('Step==0 ? 90 : 24', 'Step==0 ? 90 : 5')
    return lamp.build_observer(source, OUT/'observer')


def validate(metrics):
    assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
    rows = metrics['samples']
    assert [s['file'] for s in rows] == FILES
    original = Path(game.read(lamp.OUT/'result.json')['directory'])
    lit = next(r for r in game.read(original/'phase-110.json')['presentationMetrics']['samples'] if r['file']=='side-22.png')
    gear_ids = [k for k in lit['meshParts'] if k.startswith('BayGear')]
    assert len(gear_ids)==12
    expected = game.read(lamp.RIG/'expected-poses.json')
    from math import dist
    import re
    def values(s):
        return [float(v) for v in re.findall(r'=([-\d.]+)',s)]
    for i,s in enumerate(rows):
        land = abs(i-50)/50
        assert abs(s['landing']-land)<1e-6 and all(s[k]==lit[k] for k in ('lampPosition','lightCd','lightShadows','exposure','vpWidth','vpHeight','dockedAt'))
        assert all(s[k]==rows[0][k] for k in ('camera','rotation','fov'))
        poses = expected[str(round(land*200))]
        for k in gear_ids:
            part = s['meshParts'][k]
            assert part['visible'] and part['mesh']==lit['meshParts'][k]['mesh']
            assert dist(values(part['location']),poses[k[7:]]['loc'])<.05, (i,k)
        t = min(1.,land/.22)
        for door,sign in [('DoorIn',1),('DoorOut',-1)]:
            roll = values(s['meshParts']['BayGear'+door]['rotation'])[2]
            assert abs(roll-sign*92*t*t*(3-2*t))<.04,(i,door,roll)


def run_cycle(output,build_observer,files,validate_shots):
    lamp.setup()
    with lamp.art.background_scope(output,task='Capture the illuminated foregear and belly doors through a full cycle'):
        binary = build_observer()
        bundle = Path(game.read(lamp.RIG/'selected-assets.json')['directory'])
        assert game.digest(bundle/'mounted/files.json')==game.read(lamp.RIG/'playable.json')['bundleSha256']
        folder = output/'shipping'/game.digest(binary)[:12]/'720'
        symbol = binary.with_suffix('.pdb')
        if not symbol.exists():
            symbol = Path(game.read(lamp.RIG/'playable.json')['executable']).with_suffix('.pdb')
        if not (folder/'captures.json').is_file():
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=bundle/'mounted',seed=lamp.art.SEED,
                         base_version=821,height=720,fixed_step=True,expected_images=files,distribution_check=validate_shots,shipping_symbols=symbol)
        phase=game.read(folder/'phase-110.json')
        validate_shots(phase['presentationMetrics'])
        assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
        images=game.read(folder/'captures.json')['images']
        assert all(game.digest(folder/f)==images[f] for f in files)
        game.write(output/'result.json',dict(directory=str(folder),bundle=bundle.name,frames=len(files)))

if __name__=='__main__':
    run_cycle(OUT,build,FILES,validate)
