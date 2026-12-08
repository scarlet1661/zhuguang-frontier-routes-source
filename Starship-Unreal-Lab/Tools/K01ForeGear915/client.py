"""Build and run the selected foreleg in the isolated Shipping client."""
import math
import os
from pathlib import Path
import re
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01ForeFootShip899.stage import art, client, game, setup
from K01ForeFootLamp904 import capture as lamp

OUT = art.EVIDENCE / HERE.name
BASE = art.EVIDENCE / 'K01Carrier912'

def build():
    old = art.EVIDENCE/'K01ForePlate909/observer'
    pins = game.read(old/'build.json')['sourceHashes']
    owner = 'WayfarerRuntime/Private/WayfarerMechanisms.cpp'
    original = old/Path(owner).name
    audit = old/Path(lamp.basis.observe.OWNER).name
    assert game.digest(original)==pins[owner] and game.digest(audit)==pins[lamp.basis.observe.OWNER]
    src = original.read_text('utf8')
    def once(src, old, new):
        assert src.count(old)==1, old
        return src.replace(old,new)
    src = once(src,'TEXT("Rocker"),TEXT("SlideBlock"),','')
    src = once(src,'Prefix=TEXT("/Game/K01ForeFoot903/','Prefix=TEXT("/Game/K01ForeGear915/')
    start=src.index('const FString Base=')
    end=src.index(';',start)
    src=src[:start]+'const FString Base=I<8 ? Prefix : FString(TEXT("/Game/K01ForeFoot908/Meshes/SM_K01_Box_"))'+src[end:]
    start=src.index('    const FVector2D Rear(595.')
    end=src.index('    auto Set=',start)
    src=src[:start]+'''    auto Angle=[](FVector2D V){return FMath::Atan2(V.Y,V.X);};
    auto Dir=[](double R){return FVector2D(FMath::Cos(R),FMath::Sin(R));};
    const FVector2D Foot(562.+17.*Phase(T,.56,1.),-46.6-103.9*T);
    const FVector2D Ankle=Foot+FVector2D(-30.,0.), Heel=Foot+FVector2D(38.,0.);
    const FVector2D ForwardRoot(548.,-46.6), StayRoot(586.,-46.6);
    const double A=FMath::DegreesToRadians(-68.)*T;
    const double B=UE_DOUBLE_PI+FMath::DegreesToRadians(65.)*T+FMath::DegreesToRadians(35.)*Phase(T,.72,1.);
    const FVector2D Main=ForwardRoot+55.*Dir(A), Stay=StayRoot+51.*Dir(B);
'''+src[end:]
    start=src.index('    const FVector2D Top=Ankle')
    src=src[:start]+src[src.index('    for(int I=0;I<2;',start):]
    src=once(src,'Id(10+I)','Id(8+I)')
    dest=OUT/'observer'/original.name
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(src,encoding='utf8')
    feed=once(audit.read_text('utf8'),'Calibrate ? 32 : 4*PerView','PerView')
    feed=once(feed,'Calibrate ? Step/16 : Step/PerView','3')
    with art.background_scope(OUT,task='Build isolated symmetric foregear mechanism and belly camera'):
        lamp.build_observer(feed,dest.parent,dest)

def stage():
    mount=Path(game.read(BASE/'selected-assets.json')['directory'])/'mounted'
    assert mount.parent.name==game.read(BASE/'result.json')['bundle']
    with art.background_scope(OUT,task='Import and cook twin legs, central stay and cast trapezoidal foot'):
        client.stage_rows(game.read(HERE/'model/manifest.json')['parts'],HERE/'model',OUT,mount,'z'*82+'K01ForeGear915_81_P')

def film():
    os.environ.update(WF_GEAR907_PASS='motion',WF_GEAR907_FRONT='1',WF_GEAR907_BAY='0')
    before=Path(game.read(BASE/'result.json')['directory'])
    previous=game.read(before/'phase-110.json')['presentationMetrics']['samples']
    reference=[s for s in previous if s['file'].startswith('cycle-')]
    assert len(reference)==101
    poses=game.read(OUT/'poses.json')
    meshes=game.read(HERE/'model/manifest.json')['parts']
    def vec(v):
        return [float(x) for x in re.findall(r'=([-\d.]+)',v)]
    def verify(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        for shot,old in zip(metrics['samples'],reference,strict=True):
            for k in ('file','camera','rotation','fov','exposure','landing','frontCd','bayCd','lightCd','lightShadows','frontPos','bayPos','lampPosition','vpWidth','vpHeight'):
                assert shot[k]==old[k],(shot['file'],k)
            actual=shot['meshParts']
            assert set(actual)==set(old['meshParts'])-{'BayGearRocker','BayGearSlideBlock'}
            for name,row in actual.items():
                key=name.removeprefix('BayGear')
                if name==key or key.startswith('Door'):
                    reference_part = old['meshParts'][name]
                    assert vec(row['rotation'])==vec(reference_part['rotation']),(name,shot['file'])
                    assert dict(row,rotation=reference_part['rotation'])==reference_part,(name,shot['file'])
                    continue
                part=meshes['SM_K01_Box_'+key]
                assert row['mesh'].split('.')[0]==part['asset'] and row['triangles']==part['triangles'],(name,row)
                assert row['visible'] and row['collision']==0
                assert {k:v.split('.')[0] for k,v in row['materials'].items()}==part['slotAssets'],(name,row['materials'])
                pose=poses[str(round(shot['landing']*50))][key]
                assert math.dist(vec(row['location']),pose['loc'])<.055,(name,shot['file'],row,pose)
                pitch,yaw,roll=map(math.radians,vec(row['rotation']))
                cp,cy,cr=map(math.cos,(pitch,yaw,roll))
                sp,sy,sr=map(math.sin,(pitch,yaw,roll))
                forward=(cp*cy,cp*sy,sp)
                up=(-cr*sp*cy-sr*sy,cy*sr-cr*sp*sy,cr*cp)
                if key=='RearCarrier' and abs(pitch)==math.pi/2:
                    # FRotator snaps near-vertical pitch to 90 degrees when reported.
                    # Measure the 51 cm link from its two native pivot positions instead.
                    ends=zip(vec(actual['BayGearBrace']['location']),vec(row['location']))
                    direction=[b-a for b,a in ends]
                    length=math.hypot(*direction)
                    assert abs(length-51)<.002 and direction[1]==0 and sp*direction[2]>0
                    forward=tuple(n/length for n in direction)
                    up=(-forward[2],0.,forward[0])
                assert math.dist(forward,pose['forward'])<.0004,(name,shot['file'])
                assert math.dist(up,pose['up'])<.0004,(name,shot['file'])
    build=game.read(OUT/'observer/build.json')
    binary=OUT/'observer'/build['binary']
    assert game.digest(binary)==build['sha256']
    mount=Path(game.read(OUT/'selected-assets.json')['directory'])/'mounted'
    folder=OUT/'shipping'/mount.parent.name/'720'
    syms=Path(game.read(lamp.RIG/'playable.json')['executable']).with_suffix('.pdb')
    files=[s['file'] for s in reference]
    with art.background_scope(OUT,task='Capture one full ordinary Shipping gear cycle below the belly'):
        if not (folder/'phase-110.json').exists():
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=mount,seed=art.SEED,base_version=821,
                         height=720,fixed_step=True,expected_images=files,distribution_check=verify,shipping_symbols=syms)
        report=game.read(folder/'phase-110.json')
        verify(report['presentationMetrics'])
        assert report['passed'] and report['actualPackagedClient'] and not any(report[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
        assert set(files)=={p.name for p in folder.glob('*.png')}
        images = {f:game.digest(folder/f) for f in files}
        if not (folder/'captures.json').is_file():
            game.write(folder/'captures.json',dict(testOnly=True,installed=False,clientSha256=build['sha256'],
                       images=images,samples=report['presentationMetrics']['samples']))
        assert images==game.read(folder/'captures.json')['images']
        game.write(OUT/'result.json',dict(directory=str(folder),before=str(before),frames=len(files),bundle=mount.parent.name,
                                        bundleSha256=game.digest(mount/'files.json')))

def playable():
    shots = game.read(OUT/'result.json')
    capture = game.read(Path(shots['directory'])/'captures.json')
    build = game.read(OUT/'observer/build.json')
    binary = OUT/'observer'/build['binary']
    mount = Path(game.read(OUT/'selected-assets.json')['directory'])/'mounted'
    assert capture['clientSha256']==build['sha256']==game.digest(binary)
    assert shots['bundleSha256']==game.digest(mount/'files.json')
    previous = game.read(lamp.RIG/'playable.json')
    art.prepare_playable(binary,output=OUT,build_name='K01-ForeGear-915-'+shots['bundle'],
                         release_manifest=art.NORMAL/'static.json',overlay=mount,
                         shipping_symbols=Path(previous['executable']).with_suffix('.pdb'))
    row = game.read(OUT/'playable.json')
    launcher = Path(previous['launcher'])
    target = Path(row['workingDirectory'])/launcher.name
    if not target.exists():
        shutil.copy2(launcher,target)
    assert game.digest(target)==previous['launcherSha256']
    game.write(OUT/'playable.json',dict(row,launcher=str(target),launcherSha256=previous['launcherSha256'],installedOnDesktop=False))

if __name__=='__main__':
    setup()
    {'build':build,'stage':stage,'film':film,'playable':playable}[sys.argv[1]]()
