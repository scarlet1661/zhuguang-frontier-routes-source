"""Use the previous isolated Shipping observer and the accepted B-rim bundle."""
import sys,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01FlushLadder932.stage import last,art,game,gear
ev=art.EVIDENCE;prior=ev/'K01FlushLadder932/observer';out=ev/here.name;obs=out/'observer'
rim=ev/'K01LadderRim933';old=game.read(rim/'playable.json')
def build():
    lamp=gear.base.lamp;obs.mkdir(parents=True,exist_ok=True)
    src=art.LAB/'Plugins/WayfarerRuntime/Source'
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    hashes=game.read(prior/'build.json')['sourceHashes'].copy()
    pins['WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']=ev/'K01Cowl834/observer/WayfarerExteriorPresentation411.h'
    for k,h in hashes.items():
        for folder in (last.attitude.fade.prior.OBS,last.attitude.fade.aft.OBS,last.attitude.fade.OBS,last.attitude.OBS,last.last.OBS,last.OBS,prior):
            f=folder/Path(k).name
            if f.exists():pins[k]=f
        assert game.digest(pins.get(k,src/k))==h,k
    def edit(name,fn):
        k=next(k for k in hashes if k.endswith('/'+name));dst=obs/name
        dst.write_bytes(fn(pins[k].read_text('utf8')).encode('utf8'));pins[k]=dst;hashes[k]=game.digest(dst)
    once=last.attitude.once
    def mech(t):
        t=once(t,'for(int j=0;j<9;++j)','for(int j=0;j<13;++j)')
        t=once(t,'j==8?Key(TEXT("Cover")):Key(*FString::Printf(TEXT("StepPin%d"),j))','j>=9?Key(*FString::Printf(TEXT("GripStem%d"),j-9)):j==8?Key(TEXT("Cover")):Key(*FString::Printf(TEXT("StepPin%d"),j))')
        return t[:t.index('// First unseat')]+(here/'motion.inl').read_text('utf8')+'\n'+t[t.index('    const FVector H(236'):]
    edit('WayfarerMechanisms.cpp',mech)
    edit(Path(lamp.basis.observe.OWNER).name,lambda t:once(t,'Found==30,TEXT("30 service and flush access components")','Found==34,TEXT("34 service and flush access components")'))
    if not (obs/'build.json').is_file() or game.read(obs/'build.json')['sourceHashes']!=hashes:
        with art.background_scope(out,task='Build corrected retracting ladder in isolated Shipping'):
            game.guard.idle(lamp.basis.H)
            with art.exterior.reserve('build'):lamp.basis.observe.build(obs,809,isolated_sources=pins)
    assert game.read(obs/'build.json')['sourceHashes']==hashes
def stage():
    with art.background_scope(out,task='Import and reopen shallow ladder cassette, roof pockets and handrail'):
        gear.base.client.stage_rows(game.read(out/'model/manifest.json')['parts'],out/'model',out,gear.mount(rim),'z'*97+'K01LadderRetract934_96_P',canopy=True)
def capture():
    b=obs/game.read(obs/'build.json')['binary'];pack=gear.mount(out)
    folder=out/'shipping'/game.digest(b)[:12]/pack.parent.name/'1080'
    oldfolder=Path(game.read(rim/'result.json')['directory']);baseline=game.read(oldfolder/'phase-110.json')['presentationMetrics']['samples']
    names=[f['file'] for f in baseline]
    def verify(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        for f,g in zip(m['samples'],baseline,strict=True):
            assert all(f[k]==g[k] for k in ('camera','rotation','fov','exposure','ladder','file','vpWidth','vpHeight'))
            assert f['climbed'] and f['descended'] and f['roofSupport'] and len(f['meshParts'])==34
            for key in ('Lid','Pocket','Controller','Spare','Pump'):assert f['meshParts']['Roof931'+key]==g['meshParts']['Roof931'+key]
    if not (folder/'captures.json').is_file():
        with art.background_scope(out,task='Film full ladder stow and deployment at saved port camera'):
            game.capture('Distribution725',binary=b,folder=folder,bundle_dir=pack,seed=art.SEED,base_version=821,height=1080,fixed_step=True,expected_images=names,distribution_check=verify,shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
    report=game.read(folder/'phase-110.json');verify(report['presentationMetrics'])
    assert report['actualPackagedClient'] and report['passed'] and not any(report[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    game.write(out/'result.json',dict(directory=str(folder),binary=game.digest(b),bundle=pack.parent.name))
def playable():
    pack=gear.mount(out);b=obs/game.read(obs/'build.json')['binary']
    assert game.read(out/'result.json')['binary']==game.digest(b)
    art.prepare_playable(b,output=out,build_name='K01-LadderRetract934-'+pack.parent.name,release_manifest=art.NORMAL/'static.json',overlay=pack,shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
    r=game.read(out/'playable.json');launcher=Path(r['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(old['launcher'],launcher)
    game.write(out/'playable.json',dict(r,launcher=str(launcher),installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for act in sys.argv[1:]:dict(build=build,stage=stage,capture=capture,playable=playable)[act]()
