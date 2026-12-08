"""Photograph the mounted hull under a repeatable low-angle work light in Shipping."""
import sys
import os
import shutil
import subprocess
from pathlib import Path
import whole as w
from K01LiftDeck965 import client as rig
from Workflow.resource_budget import acceptance_session

game=w.f.game
OUT=w.OUT.parent/'K01HullGeometry'
BASE=Path(game.read(w.OUT/'selected-assets.json')['directory'])
OBS=OUT/'observer'
CASES={
    'boarding':([1270,2390,630],[-80,35,95],64,1),
    'opposite':([1100,-2230,660],[-80,-30,95],65,-1),
    'stern':([-2510,1830,980],[-80,20,130],62,1),
    'top':([-640,710,2310],[-80,0,125],77,1),
    'belly':([1000,-1200,-1600],[-80,0,-50],75,-1),
}
LIGHT=r'''        static USpotLightComponent* Raking=nullptr;
        if(!Raking){
            const double Side=LocalEye.Y<0.?-1.:1.;
            const bool Below=LocalEye.Z< -180.;
            if(Below)R.Stations->SetFlightPose(G.NavigationPosition()+FVector(0,0,2300),G.NavigationRotation());
            FVector AimLight(-60.,Side*300.,Below?-120.:235.);
            FVector From(-2820.,Side*1080.,Below?-780.:850.);
            Raking=NewObject<USpotLightComponent>(&R);
            R.AddInstanceComponent(Raking);
            Raking->SetMobility(EComponentMobility::Movable);
            Raking->SetIntensityUnits(ELightUnits::Candelas);
            const FString Cd=FPlatformMisc::GetEnvironmentVariable(TEXT("WF_HULL_RAKE_CD"));
            Raking->SetIntensity(Cd.IsEmpty()?2900.f:FCString::Atof(*Cd));
            Raking->SetAttenuationRadius(6500);
            Raking->SetSourceRadius(24);
            Raking->SetInnerConeAngle(28);Raking->SetOuterConeAngle(43);
            Raking->SetCastShadows(true);
            const FVector P=Ship.TransformPosition(From);
            Raking->SetWorldLocationAndRotation(P,(Ship.TransformPosition(AimLight)-P).Rotation());
            Raking->RegisterComponent();
        }
'''
def build():
    original=rig.obs
    pins=game.read(original/'build.json')['sourceHashes']
    ordinary=game.read(rig.art.NORMAL/'acceptance-plan.json')['options']['baseline_sources']
    folders=[original,*sorted(w.OUT.parent.glob('K01*/observer'),reverse=True)]
    sources={}
    for key,digest in pins.items():
        paths=[rig.art.LAB/'Plugins/WayfarerRuntime/Source'/key]
        paths.append(w.OUT.parent/'Exterior411/interrupted-host/Source'/key)
        if key in ordinary:paths.append(rig.art.LAB/ordinary[key])
        paths.extend(d/Path(key).name for d in folders if d!=OBS)
        sources[key]=next(p for p in paths if p.is_file() and game.digest(p)==digest)
    OBS.mkdir(exist_ok=True,parents=True)
    key=next(k for k in pins if k.endswith('/WayfarerAssets382Audit.inl'))
    text=sources[key].read_text('utf8')
    match='        const float Fov=CustomFov;'
    assert text.count(match)==1
    dst=OBS/Path(key).name
    light=LIGHT
    if OBS.name=='lifted-observer':
        # The flight presentation repositions the station each game tick.
        # Keep the floor clear through exposure warmup and the captured frame.
        light='        R.Stations->SetFlightPose(G.NavigationPosition()+FVector(0,0,3600),G.NavigationRotation());\n'+light.replace(
            'if(Below)R.Stations->SetFlightPose(G.NavigationPosition()+FVector(0,0,2300),G.NavigationRotation());','')
    dst.write_bytes(text.replace(match,light+match).encode())
    sources[key]=dst
    expected={k:game.digest(p) for k,p in sources.items()}
    if not (OBS/'build.json').is_file() or game.read(OBS/'build.json')['sourceHashes']!=expected:
        with rig.art.exterior.reserve('build'):
            rig.game.guard.idle(rig.prev.prior.old.host.H)
            rig.prev.prior.old.host.observer.builder.build(OBS,809,isolated_sources=sources)
def capture(mount,cases):
    for name,(eye,aim,fov,side) in cases.items():
        target=OUT/('lifted' if OBS.name=='lifted-observer' else 'raking')/mount.name/name
        receipt=target/'capture_summary.json'
        if not receipt.is_file():
            subprocess.run([sys.executable,'-X','utf8',str(w.OUT.parent/'K01LiftDeck960/capture.py'),'capture',
                '--obs',str(OBS),'--mount',str(mount/'mounted'),'--eye',*map(str,eye),'--aim',*map(str,aim),
                '--fov',str(fov),'--height','720','--poses','1:ground.png','--out',str(target)],check=True)
        proof=game.read(receipt)
        assert proof['mountFilesSha256']==game.digest(mount/'mounted/files.json') and proof['binarySha256']==game.read(OBS/'build.json')['sha256'] and proof['localEye']==eye and proof['localAim']==aim and proof['fov']==fov
if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    rig.art.use_host_shell()
    with rig.art.background_scope(OUT,task='Inspect whole K01 in grazing light'),acceptance_session():
        build()
        mount=BASE if len(sys.argv)<2 or sys.argv[1]=='base' else Path(game.read(OUT/'selected-assets.json')['directory'])
        cases=CASES if len(sys.argv)<3 else game.read(OUT/'details.json')
        capture(mount,cases)
