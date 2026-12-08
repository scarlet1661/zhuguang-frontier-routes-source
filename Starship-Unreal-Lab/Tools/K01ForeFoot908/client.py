from pathlib import Path
import sys,os,re,math
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFootLights907 import capture as prev
from K01ForeFootShip899.stage import art,game,client,setup
lamp=prev.cycle.lamp
OUT=art.EVIDENCE/HERE.name
BASE=lamp.RIG

def build():
    owner=lamp.basis.observe.OWNER
    source=prev.OUT/'observer'/Path(owner).name
    assert game.digest(source)==game.read(source.parent/'build.json')['sourceHashes'][owner]
    mech=BASE/'shipping-build/WayfarerMechanisms.cpp'
    spec=mech.read_text('utf8')
    def changed(old,new):
        nonlocal spec
        assert spec.count(old)==1
        spec=spec.replace(old,new)
    changed('const FString Base=I<10 ?', 'const FString Base=(I==2 || I==7 || I>=10) ? FString(TEXT("/Game/K01ForeFoot908/Meshes/SM_K01_Box_")) : I<10 ?')
    changed('const double Open=Phase(Landing,0.,.22), T=Phase(Landing,.22,1.);','const double T=Phase(Landing,.38,1.);')
    changed('const int Side=I==0?1:-1;', '''const int Side=I==0?1:-1;
        const double Begin=I==0 ? 0. : .032, End=I==0 ? .335 : .365;
        const double Stroke=FMath::Clamp((double(Landing)-Begin)/(End-Begin),0.,1.);
        const double Ease=Stroke-.38*Stroke*(1.-Stroke);
        const double Open=Ease*Ease*Ease*(10.+Ease*(-15.+6.*Ease));''')
    m=OUT/'observer'/mech.name;m.parent.mkdir(parents=True,exist_ok=True);m.write_text(spec,encoding='utf8')
    with art.background_scope(OUT,task='Build private Shipping foregear and doors'):
        return lamp.build_observer(source.read_text('utf8'),m.parent,m)

def stage():
    parent=Path(game.read(BASE/'selected-assets.json')['directory'])/'mounted'
    assert game.digest(parent/'files.json')==game.read(BASE/'playable.json')['bundleSha256']
    with art.background_scope(OUT,task='Import, reopen and cook four private foregear parts'):
        client.stage_rows(game.read(HERE/'model/manifest.json')['parts'],HERE/'model',OUT,parent,'z'*77+'K01ForeFoot908_76_P')

def film():
    os.environ.update(WF_GEAR907_PASS='motion',WF_GEAR907_FRONT='1',WF_GEAR907_BAY='0')
    before=Path(game.read(prev.OUT/'motion-f1-b0/result.json')['directory'])
    expected=game.read(OUT/'expected-poses.json')
    old=game.read(before/'phase-110.json')['presentationMetrics']['samples']
    files=[r['file'] for r in old]
    models=game.read(HERE/'model/manifest.json')['parts']
    def vec(s):return [float(x) for x in re.findall(r'=([-\d.]+)',s)]
    def validate(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        for s,b in zip(metrics['samples'],old,strict=True):
            assert all(s[k]==b[k] for k in ('file','camera','rotation','fov','exposure','landing','lightCd','frontCd','bayCd','frontPos','bayPos','vpWidth','vpHeight'))
            poses=expected[str(round(s['landing']*200))]
            for k,p in poses.items():
                row=s['meshParts']['BayGear'+k]
                assert row['visible'] and math.dist(vec(row['location']),p['loc'])<.055,(s['file'],k)
                assert ('K01ForeFoot908' in row['mesh'])==(k in ('Box','Shoe','DoorIn','DoorOut'))
                pitch,yaw,roll=map(math.radians,vec(row['rotation']))
                cp,cy,cr=map(math.cos,(pitch,yaw,roll));sp,sy,sr=map(math.sin,(pitch,yaw,roll))
                forward=(cp*cy,cp*sy,sp);up=(-cr*sp*cy-sr*sy,cy*sr-cr*sp*sy,cr*cp)
                if k=='Carrier' and abs(abs(pitch)-math.pi/2)<1.e-7:
                    # UE's quaternion-to-Rotator output snaps to +/-90 at its
                    # singularity. Measure this planar link using both native pin centres.
                    root=vec(row['location']);tip=vec(s['meshParts']['BayGearBox']['location'])
                    forward=tuple((b-a)/55. for a,b in zip(root,tip));up=(-forward[2],0.,forward[0])
                    assert abs(forward[2]-sp)<.00001
                assert math.dist(forward,p['forward'])<.0003
                assert math.dist(up,p['up'])<.0003
                if 'SM_K01_Box_'+k in models:
                    asset=models['SM_K01_Box_'+k]
                    assert row['triangles']==asset['triangles'] and row['collision']==0
                    assert {n:v.split('.')[0] for n,v in row['materials'].items()}==asset['slotAssets']
                if k.startswith('Door'):
                    roll=vec(row['rotation'])[2]
                    assert abs(roll-math.degrees(math.atan2(p['up'][1],p['up'][2])))<.045
    dest=Path(game.read(OUT/'selected-assets.json')['directory'])/'mounted'
    report=game.read(OUT/'observer/build.json');binary=OUT/'observer'/report['binary']
    assert game.digest(binary)==report['sha256']
    folder=OUT/'shipping'/dest.parent.name/'720'
    symbols=binary.with_suffix('.pdb')
    if not symbols.exists():symbols=Path(game.read(BASE/'playable.json')['executable']).with_suffix('.pdb')
    with art.background_scope(OUT,task='Photograph revised gear with three lights and four synchronized views'):
        if not (folder/'phase-110.json').exists():
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=dest,seed=art.SEED,base_version=821,
                         height=720,fixed_step=True,expected_images=files,distribution_check=validate,shipping_symbols=symbols)
        ph=game.read(folder/'phase-110.json');validate(ph['presentationMetrics'])
        assert ph['passed'] and ph['actualPackagedClient'] and not any(ph[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
        if not (folder/'captures.json').exists():
            # Revalidate original raw frames when only the offline checker changed.
            from PIL import Image
            safety=game.read(folder/'client-safety.json')
            assert safety['exitCode']==safety['windows']==safety['endpoints']==0
            assert {p.name for p in folder.glob('*.png')}==set(files)
            for name in files:
                with Image.open(folder/name) as img:
                    assert img.size==(1280,720);img.verify()
            game.write(folder/'captures.json',dict(testOnly=True,installed=False,clientSha256=report['sha256'],
                images={f:game.digest(folder/f) for f in files},samples=ph['presentationMetrics']['samples']))
        images=game.read(folder/'captures.json')['images'];assert all(game.digest(folder/f)==images[f] for f in files)
        game.write(OUT/'result.json',dict(directory=str(folder),before=str(before),frames=len(files),bundle=dest.parent.name))

if __name__=='__main__':
    setup()
    {'build':build,'stage':stage,'film':film}[sys.argv[1]]()
