"""Stage a shared aft cassette, build the four-station K-01, and verify normal Shipping frames."""
import math
import os
from pathlib import Path
import re
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeGear915 import client as base
art,game=base.art,base.game
OUT=art.EVIDENCE/HERE.name
BASE=art.EVIDENCE/'K01DoorBeads917'
POSES=[0,18,32,40,50,62,82,100]
VIEWS=['fore-port','aft-port','ship','aft-starboard']
LEGACY=[2177,2183,2184,*range(2186,2192),2194,2195,*range(2197,2203),2205,2206,2212,
        *range(2214,2220),2222,2223,*range(2225,2231),2444,2445,2446,2447]

def mount(folder):
    return Path(game.read(folder/'selected-assets.json')['directory'])/'mounted'

def stage():
    old=mount(BASE)
    assert game.digest(old/'files.json')==game.read(BASE/'playable.json')['bundleSha256']
    model=HERE/'model'
    with art.background_scope(OUT,task='Import and reopen aft gear wells in the isolated host'):
        base.client.stage_rows(game.read(model/'manifest.json')['parts'],model,OUT,old,'z'*85+'K01FourGear918_84_P')

def build():
    old=art.EVIDENCE/'K01ForeGear915/observer'
    pins=game.read(old/'build.json')['sourceHashes']
    owner='WayfarerRuntime/Private/WayfarerMechanisms.cpp'
    mech=old/Path(owner).name
    audit=old/Path(base.lamp.basis.observe.OWNER).name
    assert game.digest(mech)==pins[owner] and game.digest(audit)==pins[base.lamp.basis.observe.OWNER]
    src=mech.read_text('utf8')
    src=src[:src.index('namespace BayGear')]+(HERE/'install.inl').read_text('utf8')+src[src.index('AWayfarerMechanisms::AWayfarerMechanisms()')-2:]
    dest=OUT/'observer'/mech.name
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(src,encoding='utf8')
    feed=audit.read_text('utf8')
    a=feed.index('        static const bool Calibrate=')
    b=feed.index('        static TWeakObjectPtr<USpotLightComponent>',a)
    feed=feed[:a]+'''        constexpr bool Calibrate=false;
        constexpr int Half=50,PerView=101;
        const int Poses[]={0,18,32,40,50,62,82,100};
        const int StillCount=UE_ARRAY_COUNT(Poses), SampleCount=3*StillCount+PerView;
        const int ViewId=FMath::Min(Step/StillCount,3),Level=0;
        const int Frame=ViewId==3?Step-3*StillCount:Poses[Step%StillCount];
        const double LandingSample=FMath::Abs(Frame-Half)/double(Half);
        const bool Rear=ViewId==1||ViewId==3;
        const double Side=ViewId<=1?-1.:1.;
        auto Station=[&](FVector P){return FVector(P.X-(Rear?1363.:0.),Side*(P.Y+(Rear?160.:0.)),FMath::Max(-158.,P.Z-(Rear?57.:0.)));};
'''+feed[b:]
    a=feed.index('            Lamp->SetIntensity(22.f);')
    feed=feed[:a]+'''            auto AimLight=[&](USpotLightComponent* Light,FVector Source,FVector Target){
                const FVector P=Station(Source),Q=Station(Target);Light->SetWorldLocationAndRotation(P,(Q-P).Rotation());};
            AimLight(Lamp.Get(),FVector(342,333,-99),FVector(485,190,-114));
            AimLight(Front.Get(),FVector(759,104,-145),FVector(510,185,-100));
            AimLight(Bay.Get(),FVector(574,169,-145),FVector(543,191,-49));
'''+feed[a:]
    feed=feed.replace('if(Calibrate || Frame==0)','if(ViewId!=3 || Frame==0)').replace('First=Calibrate ? 1 : Frame','First=ViewId!=3 ? 1 : Frame')
    a=feed.index('        const FVector Eyes[]=')
    b=feed.index('        Pilot.Camera->bUsePawnControlRotation',a)
    feed=feed[:a]+'''        const FVector Eye=ViewId==2?FVector(1170.,2300.,-72.):Station(FVector(762.,382.,-154.));
        const FVector Aim=ViewId==2?FVector(-75.,0.,65.):Station(FVector(547.,180.,-80.));
        const FRotator Angle=(Aim-Eye).Rotation();
        const float HFov=ViewId==2?65.f:58.f;
'''+feed[b:]
    feed=feed.replace('Calibrate || Frame==0 ? 20 : 5','ViewId!=3 || Frame==0 ? 20 : 5')
    a=feed.index('for (const TCHAR* Id : {TEXT("part_02205")')
    b=feed.index('}) {',a)
    ids=sorted(set(LEGACY+[2478,2479,2484,2487,2488,2513,2514]))
    feed=feed[:a]+'for (const TCHAR* Id : {'+','.join('TEXT("part_%05d")'%i for i in ids)+feed[b:]
    feed=feed.replace('TEXT("front"),TEXT("under"),TEXT("rear"),TEXT("cycle")',','.join(f'TEXT("{v}")' for v in VIEWS))
    with art.background_scope(OUT,task='Build isolated four-gear Shipping client'):
        base.lamp.build_observer(feed,dest.parent,dest)

def files():
    return [f'{v}-{n:03}.png' for v in VIEWS for n in (range(101) if v==VIEWS[-1] else POSES)]

def verify(metrics):
    assert metrics['normalEntry'] and metrics['normalSessionUnchanged'] and metrics['passed']
    shots=metrics['samples']
    assert [s['file'] for s in shots]==files()
    dim=game.read(HERE.parent/'K01ForeGear915/model/manifest.json')['parts']
    dim.update(game.read(HERE.parent/'K01DoorBeads917/model/manifest.json')['parts'])
    wells=game.read(HERE/'model/manifest.json')['parts']
    def vec(t):return [float(x) for x in re.findall(r'=([-\d.]+)',t)]
    for s in shots:
        parts=s['meshParts']
        assert all(not parts['part_%05d'%n]['visible'] for n in LEGACY)
        assert len([k for k in parts if k.startswith('BayGear')])==42
        for prefix,side,rear in [('BayGear',1,False),('BayGearPF',-1,False),('BayGearPA',-1,True),('BayGearSA',1,True)]:
            for id,row in dim.items():
                v=parts[prefix+id.removeprefix('SM_K01_Box_')]
                assert v['visible'] and v['collision']==0 and v['mesh'].split('.')[0]==row['asset'] and v['triangles']==row['triangles']
                assert vec(v['scale'])==[1,side,1]
            if rear:
                well=parts[prefix+'Well'];assert well['visible'] and well['triangles']==wells['SM_K01_AftBayCassette']['triangles']
            foot=vec(parts[prefix+'Shoe']['location'])
            source=vec(parts['BayGearShoe']['location'])
            u=(-46.6-source[2])/103.9
            assert abs(foot[1]-side*(160 if rear else 0))<.002
            assert abs(foot[2]-(-46.6-(57 if rear else 0)-(46.9 if rear else 103.9)*u))<.005
            if abs(s['landing']-1.)<.0001:assert abs(foot[2]-13+163.5)<.005
            for name,sign in [('DoorIn',1),('DoorOut',-1)]:
                v=parts[prefix+name];ref=parts['BayGear'+name]
                assert abs(vec(v['rotation'])[2]-side*vec(ref['rotation'])[2])<.005
                expected=[561-(1363 if rear else 0),side*(180-sign*40.1+(160 if rear else 0)),-60.72-(57 if rear else 0)]
                assert math.dist(vec(v['location']),expected)<.01

def film(height):
    os.environ.update(WF_GEAR907_PASS='motion',WF_GEAR907_FRONT='1',WF_GEAR907_BAY='0')
    build=game.read(OUT/'observer/build.json');binary=OUT/'observer'/build['binary']
    assert game.digest(binary)==build['sha256']
    assets=mount(OUT);folder=OUT/'shipping'/assets.parent.name/str(height)
    syms=Path(game.read(BASE/'playable.json')['executable']).with_suffix('.pdb')
    with art.background_scope(OUT,task='Photograph all four K-01 gear stations through the Shipping landing cycle'):
        if not (folder/'phase-110.json').exists():
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=assets,seed=art.SEED,base_version=821,
                       height=height,fixed_step=True,expected_images=files(),distribution_check=verify,shipping_symbols=syms)
        report=game.read(folder/'phase-110.json');verify(report['presentationMetrics'])
        assert report['passed'] and report['actualPackagedClient'] and not any(report[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
        assert all((folder/f).stat().st_size>1024 for f in files())
        game.write(OUT/f'result-{height}.json',dict(directory=str(folder),frames=len(files()),bundleSha256=game.digest(assets/'files.json'),clientSha256=build['sha256']))

def playable():
    result=game.read(OUT/'result-720.json')
    binary=OUT/'observer'/game.read(OUT/'observer/build.json')['binary']
    assert game.digest(binary)==result['clientSha256'] and game.digest(mount(OUT)/'files.json')==result['bundleSha256']
    old=game.read(BASE/'playable.json')
    art.prepare_playable(binary,output=OUT,build_name='K01-FourGear-918-'+mount(OUT).parent.name,
        release_manifest=art.NORMAL/'static.json',overlay=mount(OUT),shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
    row=game.read(OUT/'playable.json');launcher=Path(row['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(old['launcher'],launcher)
    assert game.digest(launcher)==old['launcherSha256']
    game.write(OUT/'playable.json',dict(row,launcher=str(launcher),launcherSha256=old['launcherSha256'],installedOnDesktop=False))

if __name__=='__main__':
    base.setup()
    {'stage':stage,'build':build,'720':lambda:film(720),'1080':lambda:film(1080),'playable':playable}[sys.argv[1]]()
