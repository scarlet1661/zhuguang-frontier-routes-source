from pathlib import Path
import sys,json,shutil
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ServiceLadder930 import client as last
gear,art,game,attitude=last.gear,last.art,last.game,last.attitude
OUT=art.EVIDENCE/HERE.name
OBS=OUT/'observer'
BASE=last.OUT
OLD=game.read(BASE/'playable.json')
def stage():
    pack=gear.mount(BASE);assert game.digest(pack/'files.json')==OLD['bundleSha256']
    with art.background_scope(OUT,task='Import, reopen and cook conformal low hatch and roof access ladder'):
        gear.base.client.stage_rows(game.read(OUT/'model/manifest.json')['parts'],OUT/'model',OUT,pack,'z'*94+'K01Roof931_93_P',canopy=True)
def build():
    lamp=gear.base.lamp;OBS.mkdir(exist_ok=True)
    src=art.LAB/'Plugins/WayfarerRuntime/Source'
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    hashes=game.read(last.OBS/'build.json')['sourceHashes'].copy()
    pins['WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']=art.EVIDENCE/'K01Cowl834/observer/WayfarerExteriorPresentation411.h'
    for key,h in hashes.items():
        for folder in (attitude.fade.prior.OBS,attitude.fade.aft.OBS,attitude.fade.OBS,attitude.OBS,last.OBS):
            candidate=folder/Path(key).name
            if candidate.is_file():pins[key]=candidate
        assert game.digest(pins.get(key,src/key))==h,key
    def edit(name,fn):
        k=next(k for k in hashes if k.endswith('/'+name));p=OBS/name
        p.write_bytes(fn(pins[k].read_text('utf8')).encode('utf8'));pins[k]=p;hashes[k]=game.digest(p)
    def replace(t,start,end,s):
        a=t.index(start);b=t.index(end,a);return t[:a]+s+'\n'+t[b:]
    def owner(t):
        op=(last.HERE/'operator.inl').read_text('utf8')
        op=op[op.index('double AWayfarerMechanisms::InspectServiceOperator'):]
        op=attitude.once(op,'FVector(144,-437,73.45)','FVector(197,-400,-163.5)')
        op=attitude.once(op,'const FVector Drawer=Nodes[PortService::Key(TEXT("Controller"))]->GetRelativeLocation();','const FTransform Drawer=Nodes[RoofAccess::Key(TEXT("Controller"))]->GetRelativeTransform();')
        op=attitude.once(op,'Drawer+FVector(-Side*15.,-8.,0.)','Drawer.TransformPosition(FVector(-Side*15.,-8.,0.))')
        t=replace(t,'// Port-side service installation','AWayfarerMechanisms::AWayfarerMechanisms()', (HERE/'rig.inl').read_text('utf8')+'\n'+op)
        t=attitude.once(t,'PortService::Install(this,Nodes);InspectService(0);','RoofAccess::Install(this,Nodes);RoofPose(0,0,0);')
        return replace(t,'    if (ServiceClock>=0.f)','    Extension=FMath', '    UpdateRoofControls(Dt);')
    edit('WayfarerMechanisms.cpp',owner)
    edit('WayfarerMechanisms.h',lambda t:replace(t,'    void InspectService(', '    virtual void Tick(', (HERE/'methods.inl').read_text('utf8')))
    layout=game.read(OUT/'layout.json')
    audit=Path(lamp.basis.observe.OWNER).name
    def camera(t):
        a=t.index('        const bool Detail=Step>=217')
        b=t.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))',a)
        return t[:a]+(HERE/'shots.inl').read_text('utf8')+'\n'+t[b:]
    edit(audit,camera)
    if not (OBS/'build.json').exists() or game.read(OBS/'build.json')['sourceHashes']!=hashes:
        with art.background_scope(OUT,task='Build the independent roof climb and ground service controls'):
            game.guard.idle(lamp.basis.H)
            with art.exterior.reserve('build'):lamp.basis.observe.build(OBS,809,isolated_sources=pins)
    assert game.read(OBS/'build.json')['sourceHashes']==hashes
def capture():
    pack=gear.mount(OUT);b=OBS/game.read(OBS/'build.json')['binary']
    folder=OUT/'shipping'/game.digest(b)[:12]/pack.parent.name/'1080'
    files=[f'roof-{i:03}.png' for i in range(73)]+['top.png','pocket.png']+[f'climb-{i:03}.png' for i in range(37)]+['hands.png']
    def check(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        s=m['samples'];assert [x['file'] for x in s]==files
        base=game.read(Path(game.read(BASE/'result.json')['directory'])/'phase-110.json')['presentationMetrics']['samples'][0]
        assert all(all(v[k]==base[k] for k in ['camera','rotation','fov','exposure','vpHeight','vpWidth']) for v in s[:73])
        assert s[-2]['climbed'] and s[-2]['descended'] and s[-2]['roofSupport'] and s[-2]['maxMoveCm']<8,s[-2]
        assert s[-1]['palmError']>=0 and s[-1]['palmError']<.1,s[-1]
    if not (folder/'captures.json').exists():
        with art.background_scope(OUT,task='Film roof ladder, low service hatch and verify pilot round trip on private save'):
            game.capture('Distribution725',binary=b,folder=folder,bundle_dir=pack,seed=art.SEED,base_version=821,height=1080,fixed_step=True,expected_images=files,distribution_check=check,shipping_symbols=Path(OLD['executable']).with_suffix('.pdb'))
    m=game.read(folder/'phase-110.json');assert m['actualPackagedClient'] and not m['personalSaveAccessed']
    check(m['presentationMetrics']);game.write(OUT/'result.json',dict(directory=str(folder),binary=game.digest(b),bundle=pack.parent.name))
def playable():
    b=OBS/game.read(OBS/'build.json')['binary'];pack=gear.mount(OUT)
    assert game.read(OUT/'result.json')['binary']==game.digest(b)
    art.prepare_playable(b,output=OUT,build_name='K01-Roof931-'+game.digest(b)[:12],release_manifest=art.NORMAL/'static.json',overlay=pack,shipping_symbols=Path(OLD['executable']).with_suffix('.pdb'))
    p=game.read(OUT/'playable.json');launcher=Path(p['workingDirectory'])/'逐光.exe'
    if not launcher.is_file():shutil.copy2(OLD['launcher'],launcher)
    game.write(OUT/'playable.json',dict(p,launcher=str(launcher),installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for action in sys.argv[1:]:dict(stage=stage,build=build,capture=capture,playable=playable)[action]()

