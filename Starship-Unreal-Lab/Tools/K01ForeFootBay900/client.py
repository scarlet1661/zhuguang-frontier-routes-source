"""Build an isolated Shipping client on the checked 899 code and photograph the interlock."""
from pathlib import Path
import sys,re,math,shutil
from stage import HERE,OUT,PRIOR,game,art,setup
from K01RoofTurret841Scope import capture as basis
NAMES=[f'side-{i:02}.png' for i in range(21)]+['belly-down.png','belly-up.png','ship-down.png','ship-up.png','side-back.png',
      'aperture-closed.png','aperture-opening.png','aperture-open.png','aperture-lowered.png','aperture-down.png']
SRC=art.LAB/'Plugins/WayfarerRuntime/Source'
OWNER='WayfarerRuntime/Private/WayfarerMechanisms.cpp'

def one(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def build():
    prior=PRIOR/'shipping-build'
    folder=OUT/'shipping-build';folder.mkdir(exist_ok=True,parents=True)
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    hdr='WayfarerRuntime/Private/WayfarerExteriorPresentation411.h'
    pins[hdr]=art.EVIDENCE/'K01Cowl834/observer'/Path(hdr).name
    audit=basis.observe.OWNER
    hashes=game.read(prior/'build.json')['sourceHashes'].copy()
    for key in [OWNER,audit]:pins[key]=prior/Path(key).name
    assert all(game.digest(pins.get(k,SRC/k))==v for k,v in hashes.items())
    def save(k,s):
        p=folder/Path(k).name;p.write_bytes(s.encode('utf8'));pins[k]=p;hashes[k]=game.digest(p)
    code=pins[OWNER].read_text('utf8')
    i=code.index('namespace FootA3');j=code.index('AWayfarerMechanisms::AWayfarerMechanisms()',i)
    save(OWNER,(code[:i]+(HERE/'BayGear.inl').read_text('utf8')+'\n'+code[j:]).replace('FootA3::','BayGear::'))
    code=pins[audit].read_text('utf8').replace('TEXT("A3Foot")','TEXT("BayGear")')
    code=one(code,'const int SampleCount=26;','const int SampleCount=31;')
    code=one(code,'const double Fold=Step<=20 ? Step/20. : (Step==22||Step==24 ? 1. : 0.);',
       'const double Extra[]={1.,.89,.78,.45,0.};\n        const double Fold=Step>=26 ? Extra[Step-26] : Step<=20 ? Step/20. : (Step==22||Step==24 ? 1. : 0.);')
    code=one(code,'const FVector Eye=Whole ?', 'const FVector Eye=Step>=26 ? FVector(594,214,-156) : Whole ?')
    code=one(code,'const FVector Aim=Whole ?', 'const FVector Aim=Step>=26 ? FVector(554,178,-56) : Whole ?')
    code=one(code,'const float HFov = Whole ?', 'const float HFov = Step>=26 ? 74.f : Whole ?')
    code=one(code,'Images.Add(V(Make({{"file",Name},{"camera",ActualEye.ToString()}', '''if (Step>=26) {
                    const TCHAR* Close[]={TEXT("aperture-closed.png"),TEXT("aperture-opening.png"),TEXT("aperture-open.png"),TEXT("aperture-lowered.png"),TEXT("aperture-down.png")};
                    Name=Close[Step-26];
                }
                Images.Add(V(Make({{"file",Name},{"camera",ActualEye.ToString()}''')
    save(audit,code)
    report=folder/'build.json'
    if not report.exists() or game.read(report)['sourceHashes']!=hashes:
        game.guard.idle(basis.H)
        with art.exterior.reserve('build'):basis.observe.build(folder,809,isolated_sources=pins)
    m=game.read(report);assert m['sourceHashes']==hashes and m['hostRestored']
    exe=folder/m['binary'];assert game.digest(exe)==m['sha256']
    return exe
def xyz(p):
    return [float(v) for v in re.findall(r'=([-\d.]+)',p)]
def verify(m):
    assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
    rows=m['samples'];assert [s['file'] for s in rows]==NAMES
    for s in rows:
        p=s['meshParts'];land=s['landing']
        assert (s['vpWidth'],s['vpHeight'])==(1280,720) and s['dockedAt']=='haven'
        groups={k:v for k,v in p.items() if k.startswith('BayGear')}
        assert len(groups)==10 and all(x['visible'] and '/Game/K01ForeFoot900/' in x['mesh'] for x in groups.values())
        assert not any(p[k]['visible'] for k in ['part_02205','part_02206','part_02212','part_02218','part_02219'])
        def phase(a,b):
            t=min(1.,max(0.,(land-a)/(b-a)));return t*t*(3.-2.*t)
        ang=math.radians(2.2)+(math.atan2(106.4,151.)-math.radians(2.2))*phase(.22,.43)
        length=41.8+(math.hypot(106.4,151.)-41.8)*phase(.43,1.)
        def tip(d):return [596.-math.cos(ang)*d,180.,-45.6-math.sin(ang)*d]
        assert math.dist(xyz(p['BayGearShoe']['location']),tip(length))<.04
        for i in range(6):
            v=p['BayGearStage'+str(i)]
            assert math.dist(xyz(v['location']),tip((length-38.5)*i/5))<.04
            assert abs(xyz(v['rotation'])[0]-math.degrees(ang))<.03
        for k,sgn in [('BayGearDoorIn',1),('BayGearDoorOut',-1)]:
            assert abs(xyz(p[k]['rotation'])[2]-sgn*84*phase(0,.22))<.03
    for a,b in [(0,20),(21,22),(23,24),(0,25),(26,30)]:
        assert all(rows[a][k]==rows[b][k] for k in ('camera','rotation','exposure','fov'))
def main():
    binary=build()
    if sys.argv[1:]==['build']:return
    bundle=Path(game.read(OUT/'selected-assets.json')['directory'])
    sym=Path(game.read(PRIOR/'playable.json')['executable']).with_suffix('.pdb')
    live=OUT/'shipping'/bundle.name/'720'
    if not (live/'captures.json').exists():
        game.capture('Distribution725',binary=binary,folder=live,bundle_dir=bundle/'mounted',seed=art.SEED,base_version=821,
             height=720,fixed_step=True,expected_images=NAMES,distribution_check=verify,shipping_symbols=sym)
    phase=game.read(live/'phase-110.json');verify(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    shots=game.read(live/'captures.json');assert shots['clientSha256']==game.digest(binary)
    assert all(game.digest(live/n)==shots['images'][n] for n in NAMES)
    art.prepare_playable(binary,output=OUT,build_name='K01-ForeFoot-Bay-900-'+bundle.name,
          release_manifest=art.NORMAL/'static.json',overlay=bundle/'mounted',shipping_symbols=sym)
    item=game.read(OUT/'playable.json');source=Path(game.read(PRIOR/'playable.json')['launcher'])
    launch=Path(item['workingDirectory'])/source.name
    if not launch.exists():shutil.copy2(source,launch)
    assert game.digest(launch)==game.read(PRIOR/'playable.json')['launcherSha256']
    game.write(OUT/'playable.json',dict(item,launcher=str(launch),launcherSha256=game.digest(launch),installedOnDesktop=False))
if __name__=='__main__':
    setup()
    with art.background_scope(OUT,task='Operate the retracting landing leg in isolated Shipping'):main()

