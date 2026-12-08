"""Photograph the entire installed mine from two fixed site-relative inspection cameras."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'UI298'))
import release
from candidate_review import game, observe_stop_request
from beacon_distance671 import build
from Workflow.resource_budget import reserve

out = game.lab / 'Automation/Evidence/DriftCut719/whole-motherrock/exterior-reference'
normal = game.lab / 'Automation/Evidence/DeskHint720/normal'
key = 'WayfarerRuntime/Private/WayfarerCavern613Audit.inl'


def observer(rear_only, *, both_wide=None):
    # Specialize the existing observer in the isolated build only. Its seat entry,
    # voyage, docked-scene checks, screenshot readback and exposure data stay intact.
    original = game.lab / 'Plugins/WayfarerRuntime/Source' / key
    code = original.read_text(encoding='utf8')
    begin = code.index('    if(Settle==0){\n        const double Distance=Body.Size();')
    end = code.index('    if(++Settle<45)', begin)
    code = code[:begin] + '''    if(!Docked)return {};
    const FVector SiteEye=Frame==0?FVector(92000,-83000,59000):FVector(-94000,48000,-50000);
    const FVector EyeWorld=ST.TransformPosition(SiteEye);
    const auto Look=(ST.TransformPosition(FVector(-3000,400,0))-EyeWorld).Rotation();
    Pilot.Camera->bUsePawnControlRotation=false;
    Pilot.Camera->SetWorldLocationAndRotation(EyeWorld,Look);
    Pilot.Camera->SetFieldOfView(52.f);
    PC->PlayerCameraManager->UpdateCamera(0);
''' + code[end:]
    for before, after in (
        ('TEXT("approach-far"),TEXT("approach-near"),TEXT("mouth"),TEXT("berth-wide")',
         'TEXT("approach-shoulder"),TEXT("rear-underside")'),
        ('const auto& PP=View->FinalPostProcessSettings;',
         'if(!Eye.Equals(EyeWorld,2.) || !Rot.Vector().Equals(Look.Vector(),.001))return End(false,TEXT("overview camera mismatch"));\n        const auto& PP=View->FinalPostProcessSettings;'),
        ('FScreenshotRequest::RequestScreenshot(ShotPath,true,false);WaitingImage=true;',
         'FScreenshotRequest::RequestScreenshot(ShotPath,false,false);WaitingImage=true;'),
        ('if(ReleaseCheck&&!BeaconReview&&Frame==2)++Frame;',
         'if(Frame==2)return End(true,TEXT("whole rock exterior reference"));'),
    ):
        assert code.count(before) == 1, before
        code = code.replace(before, after)
    if rear_only:
        code = code.replace('Frame==0?FVector(92000,-83000,59000):FVector(-94000,48000,-50000)',
                            'FVector(-118000,60500,-63000)')
        code = code.replace('TEXT("approach-shoulder"),TEXT("rear-underside")','TEXT("rear-underside")')
        code = code.replace('if(Frame==2)return End(true,TEXT("whole rock exterior reference"));',
                            'if(Frame==1)return End(true,TEXT("whole rock exterior reference"));')
    if both_wide is not None:
        assert not rear_only and code.count('FVector(-94000,48000,-50000)') == 1
        code = code.replace('FVector(-94000,48000,-50000)', 'FVector(-118000,60500,-63000)')
        dest = both_wide / original.name
    else:
        dest = (out / 'rear-full' if rear_only else out) / original.name
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_bytes(code.encode('utf8'))
    return dest


def main():
    observe_stop_request()
    out.mkdir(parents=True, exist_ok=True)
    rear_only = '--rear' in sys.argv[1:]
    source = observer(rear_only)
    pins = game.read(normal / 'acceptance-plan.json')['options']['baseline_sources']
    overrides = {k:game.lab / v for k,v in pins.items()}
    overrides[key] = source
    expected = game.read(normal / 'static.json')['sourceHashes'] | {key:game.digest(source)}
    dest = source.parent / 'build'
    if not (dest/'build.json').exists():
        with reserve('build'):
            build(dest,720,isolated_sources=overrides)
    proof = game.read(dest/'build.json')
    binary = dest / proof['binary']
    assert proof['hostRestored'] and proof['sourceHashes']==expected and game.digest(binary)==proof['sha256']
    folder = source.parent / '720'
    if not (folder/'phase-108.json').exists():
        game.capture('Cavern615',binary=binary,folder=folder,height=720,base_content_only=True,base_version=720,
                     seed=game.lab/'Automation/Evidence/BerthContact641/terminal/shipping/720/crew-seed.json')
    report = game.read(folder/'phase-108.json')
    metrics = report['presentationMetrics']
    assert report['passed'] and metrics['reason']=='whole rock exterior reference' and metrics['arrived']
    assert metrics['rimAtBerth'] and metrics['wallAtBerth'] and metrics['bridgeAtBerth']
    frames = metrics['samples']
    assert [s['file'] for s in frames]==(['rear-underside.png'] if rear_only else ['approach-shoulder.png','rear-underside.png'])
    exposure = game.read(out/'reference.json')['frames'][0]['sample']['exposure'] if rear_only else frames[0]['exposure']
    assert all(s['exposure']==exposure for s in frames)
    game.write(source.parent/'reference.json',dict(stockVersion=720,observerSHA=proof['sha256'],mesh=metrics['berthRockPath'],
               scope='Stock mine, docked, two fixed inspection cameras; no player flight to these positions.',
               frames=[dict(sample=s,path=str((folder/s['file']).relative_to(game.lab)),sha256=game.digest(folder/s['file'])) for s in frames]))
    print(metrics['reason'],metrics['berthRockPath'])


if __name__=='__main__':
    main()
