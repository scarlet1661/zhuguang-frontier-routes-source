"""Use the MAIN900 isolated observer, cameras and dual doors for the A design."""
import sys,math,re,shutil
from pathlib import Path
from stage import HERE,OUT,PRIOR,game,art,setup
from K01RoofTurret841Scope import capture as basis
owner='WayfarerRuntime/Private/WayfarerMechanisms.cpp'
names=['Mount','Carrier','Box','Fork','RearCarrier','Brace','BraceSlide','Shoe','Rocker','SlideBlock','DoorIn','DoorOut']
def modified():
    src=(PRIOR/'shipping-build/WayfarerMechanisms.cpp').read_text('utf8')
    a=src.index('constexpr const TCHAR* Names[]');b=src.index('constexpr int Count',a)
    src=src[:a]+'constexpr const TCHAR* Names[]={'+','.join('TEXT("'+k+'")' for k in names)+'};\n'+src[b:]
    src=src.replace('/Game/K01ForeFoot900/Meshes/SM_K01_Bay_', '/Game/K01ForeFoot903/Meshes/SM_K01_Box_')
    src=src.replace('Mesh[I]=LoadObject<UStaticMesh>(nullptr,*(Prefix+Names[I]));',
            'const FString Base=I<10 ? Prefix : FString(TEXT("/Game/K01ForeFoot900/Meshes/SM_K01_Bay_"));\n        Mesh[I]=LoadObject<UStaticMesh>(nullptr,*(Base+Names[I]));')
    src=src.replace('    Nodes[Id(0)]->SetRelativeLocation(Trunnion);','').replace('const FVector Trunnion(596.,180.,-45.6);','')
    a=src.index('void Pose(',a);b=src.index('AWayfarerMechanisms::AWayfarerMechanisms()',a)
    return src[:a]+(HERE/'BoxPose.inl').read_text('utf8')+'\n}\n\n'+src[b:]
def build():
    prior=PRIOR/'shipping-build';folder=OUT/'shipping-build';folder.mkdir(exist_ok=True,parents=True)
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    hdr='WayfarerRuntime/Private/WayfarerExteriorPresentation411.h'
    pins[hdr]=art.EVIDENCE/'K01Cowl834/observer'/Path(hdr).name
    hashes=game.read(prior/'build.json')['sourceHashes'].copy()
    srcroot=art.LAB/'Plugins/WayfarerRuntime/Source'
    for key in [owner,basis.observe.OWNER]:pins[key]=prior/Path(key).name
    assert all(game.digest(pins.get(k,srcroot/k))==v for k,v in hashes.items())
    f=folder/Path(owner).name;f.write_bytes(modified().encode());pins[owner]=f;hashes[owner]=game.digest(f)
    report=folder/'build.json'
    if not report.exists() or game.read(report)['sourceHashes']!=hashes:
        game.guard.idle(basis.H)
        with art.exterior.reserve('build'):basis.observe.build(folder,809,isolated_sources=pins)
    m=game.read(report);assert m['sourceHashes']==hashes and m['hostRestored']
    exe=folder/m['binary'];assert game.digest(exe)==m['sha256'];return exe
def xyz(s):return [float(x) for x in re.findall(r'=([-\d.]+)',s)]
NAMES=[f'side-{i:02}.png' for i in range(21)]+['belly-down.png','belly-up.png','ship-down.png','ship-up.png','side-back.png',
        'aperture-closed.png','aperture-opening.png','aperture-open.png','aperture-lowered.png','aperture-down.png']
def verify(m):
    assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
    expected=game.read(OUT/'expected-poses.json');rows=m['samples'];assert [s['file'] for s in rows]==NAMES
    base=Path(game.read(PRIOR/'selected-assets.json')['directory']).name
    before=game.read(PRIOR/'shipping'/base/'720/phase-110.json')['presentationMetrics']['samples']
    for s,old in zip(rows,before):
        assert all(s[k]==old[k] for k in ('camera','rotation','fov','exposure','vpWidth','vpHeight','landing','dockedAt'))
        parts=s['meshParts'];e=expected[str(round(s['landing']*200))]
        for k in names:
            v=parts['BayGear'+k];asset=('900/Meshes/SM_K01_Bay_' if k.startswith('Door') else '903/Meshes/SM_K01_Box_')+k
            assert v['visible'] and asset in v['mesh']
            assert math.dist(xyz(v['location']),e[k]['loc'])<.04,(v['location'],e[k]['loc'])
            p,y,r=map(math.radians,xyz(v['rotation']))
            forward=[math.cos(p)*math.cos(y),math.cos(p)*math.sin(y),math.sin(p)]
            up=[-math.cos(r)*math.sin(p)*math.cos(y)-math.sin(r)*math.sin(y),
                -math.cos(r)*math.sin(p)*math.sin(y)+math.sin(r)*math.cos(y),math.cos(r)*math.cos(p)]
            assert math.dist(forward,e[k]['forward'])<.001 and math.dist(up,e[k]['up'])<.001,(k,v,e[k])
        assert all(not parts[k]['visible'] for k in ('part_02205','part_02206','part_02212','part_02218','part_02219'))
def main():
    binary=build()
    if sys.argv[1:]==['build']:return
    bundle=Path(game.read(OUT/'selected-assets.json')['directory']);live=OUT/'shipping'/bundle.name/'720'
    if not (live/'captures.json').exists():
        sym=binary.with_suffix('.pdb')
        if not sym.exists():sym=Path(game.read(PRIOR/'playable.json')['executable']).with_suffix('.pdb')
        game.capture('Distribution725',binary=binary,folder=live,bundle_dir=bundle/'mounted',seed=art.SEED,base_version=821,
                     height=720,fixed_step=True,expected_images=NAMES,distribution_check=verify,shipping_symbols=sym)
    ph=game.read(live/'phase-110.json');verify(ph['presentationMetrics'])
    assert ph['actualPackagedClient'] and not any(ph[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    shots=game.read(live/'captures.json');assert shots['clientSha256']==game.digest(binary) and all(game.digest(live/n)==shots['images'][n] for n in NAMES)
    art.prepare_playable(binary,output=OUT,build_name='K01-ForeFoot-A-903-'+bundle.name,release_manifest=art.NORMAL/'static.json',
                         overlay=bundle/'mounted',shipping_symbols=Path(game.read(PRIOR/'playable.json')['executable']).with_suffix('.pdb'))
    row=game.read(OUT/'playable.json');stock=game.read(PRIOR/'playable.json');source=Path(stock['launcher']);dest=Path(row['workingDirectory'])/source.name
    if not dest.exists():shutil.copy2(source,dest)
    assert game.digest(dest)==stock['launcherSha256']
    game.write(OUT/'playable.json',dict(row,launcher=str(dest),launcherSha256=game.digest(dest),installedOnDesktop=False))
if __name__=='__main__':
    setup()
    with art.background_scope(OUT,task='Photograph deployed, moving and closed boxed leg in isolated Shipping'):main()
