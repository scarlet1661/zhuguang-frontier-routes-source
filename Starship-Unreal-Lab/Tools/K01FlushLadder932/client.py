import sys,shutil
from stage import here,out,last,art,game,gear,old
from pathlib import Path
obs=out/'observer'
once=last.attitude.once
def build():
    obs.mkdir(exist_ok=True,parents=True)
    lamp=gear.base.lamp
    src=art.LAB/'Plugins/WayfarerRuntime/Source'
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    hashes=game.read(last.OBS/'build.json')['sourceHashes'].copy()
    pins['WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']=art.EVIDENCE/'K01Cowl834/observer/WayfarerExteriorPresentation411.h'
    for k,h in hashes.items():
        for folder in (last.attitude.fade.prior.OBS,last.attitude.fade.aft.OBS,last.attitude.fade.OBS,last.attitude.OBS,last.last.OBS,last.OBS):
            candidate=folder/Path(k).name
            if candidate.is_file():pins[k]=candidate
        assert game.digest(pins.get(k,src/k))==h,k
    def edit(name,fn):
        k=next(k for k in hashes if k.endswith('/'+name));p=obs/name
        p.write_bytes(fn(pins[k].read_text('utf8')).encode('utf8'));pins[k]=p;hashes[k]=game.digest(p)
    def mech(t):
        t=once(t,'const FString Asset=FString(i<14?', 'const FString Asset=i==3?TEXT("/Game/K01Flush932/Meshes/SM_K01_FlushBay"):FString(i<14?')
        mark='    auto* C=NewObject<UBoxComponent>(Ship,TEXT("Roof931LandingSurface"));'
        add='''
    for(int j=0;j<9;++j){
        const FString Id=j==8?Key(TEXT("Cover")):Key(*FString::Printf(TEXT("StepPin%d"),j));
        auto* Mount=NewObject<UStaticMeshComponent>(Ship,FName(*Id));Ship->AddInstanceComponent(Mount);
        Mount->SetupAttachment(Ship->GetRootComponent());Mount->SetMobility(EComponentMobility::Movable);
        Mount->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,j==8?TEXT("/Game/K01Flush932/Meshes/SM_K01_FlushSkin.SM_K01_FlushSkin"):
            TEXT("/Game/K01Service930/Meshes/SM_K01_ServiceRod.SM_K01_ServiceRod")));
        Mount->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mount->SetCanEverAffectNavigation(false);
        Mount->RegisterComponent();N.Add(Id,Mount);
    }
'''
        t=once(t,mark,add+mark)
        a=t.index('    const double U=Ease(Ladder,0,1)');b=t.index('    const FVector H(236',a)
        return once(t[:a]+(here/'motion.inl').read_text('utf8')+t[b:],'Dt,.55f','Dt,.26f')
    edit('WayfarerMechanisms.cpp',mech)
    def camera(t):
        a=t.index('const bool Wide=Step<73');b=t.index('        R.Stations->SetFlightPose',a)
        t=t[:a]+'''        const bool TopShot=Step==121,Hands=false;
        const double Time=Step/12.;
        const double L=TopShot?1.:FMath::Clamp((Time-.50)*.26,0.,1.)-FMath::Clamp((Time-5.65)*.26,0.,1.);
        const double H=0.,X=0.;
'''+t[b:]
        a=t.index('        if(Pocket||Hands)');b=t.index('        FRotator Angle=',a)
        t=t[:a]+t[b:]
        a=t.index('            Name=Wide?');b=t.index('            Images.Add(',a)
        t=t[:a]+'''            Name=TopShot?TEXT("top.png"):FString::Printf(TEXT("cycle-%03d.png"),Step);
'''+t[b:]
        return once(once(t,'Found==21,TEXT("21 service and roof components")','Found==30,TEXT("30 service and flush access components")'),'if(++Step==113)','if(++Step==122)')
    edit(Path(lamp.basis.observe.OWNER).name,camera)
    if not (obs/'build.json').exists() or game.read(obs/'build.json')['sourceHashes']!=hashes:
        with art.background_scope(out,task='Build flush access sequence in the isolated Shipping client'):
            game.guard.idle(lamp.basis.H)
            with art.exterior.reserve('build'):lamp.basis.observe.build(obs,809,isolated_sources=pins)
    assert game.read(obs/'build.json')['sourceHashes']==hashes

def capture():
    b=obs/game.read(obs/'build.json')['binary'];pack=gear.mount(out)
    folder=out/'shipping'/game.digest(b)[:12]/pack.parent.name/'1080'
    names=[f'cycle-{i:03}.png' for i in range(121)]+['top.png']
    baseline=game.read(Path(game.read(last.OUT/'result.json')['directory'])/'phase-110.json')['presentationMetrics']['samples']
    def verify(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        s=m['samples'];assert [f['file'] for f in s]==names
        for i,f in enumerate(s):
            prev=baseline[73 if i==121 else 0]
            assert all(f[k]==prev[k] for k in ['camera','rotation','fov','vpHeight','vpWidth','exposure'])
            a=f['meshParts'];assert len(a)==30
            for suffix in ('Pocket','Lid','LidBack','Controller','Spare','Pump'):
                key='Roof931'+suffix
                assert a[key]==baseline[0]['meshParts'][key],key
            assert f['climbed'] and f['descended'] and f['roofSupport']
        assert s[0]['ladder']==s[120]['ladder']==0 and s[58]['ladder']==1
        import re
        for key, first in s[0]['meshParts'].items():
            final=s[120]['meshParts'][key]
            assert first.keys()==final.keys()
            for field,value in first.items():
                if key.startswith('Roof931Standoff') and field=='rotation':
                    angles=lambda t:[float(n) for n in re.findall(r'=\s*(-?[\d.]+)',t)]
                    a,b=angles(value),angles(final[field])
                    assert len(a)==len(b)==3 and max(abs(x-y) for x,y in zip(a,b))<.001
                else:
                    assert value==final[field],(key,field)
    raw=folder/'phase-110.json'
    if not (folder/'captures.json').exists() and raw.is_file() and all((folder/name).is_file() for name in names):
        # Reuse the completed Shipping run when only the offline verification has changed.
        d=game.read(raw)
        assert d['passed'] and d['actualPackagedClient'] and not any(d[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
        verify(d['presentationMetrics'])
        game.write(folder/'captures.json',dict(testOnly=True,installed=False,clientSha256=game.digest(b),images={name:game.digest(folder/name) for name in names},samples=d['presentationMetrics']['samples']))
    if not (folder/'captures.json').exists():
        with art.background_scope(out,task='Film a complete deploy and stow at the MAIN931 port camera'):
            game.capture('Distribution725',binary=b,folder=folder,bundle_dir=pack,seed=art.SEED,base_version=821,height=1080,fixed_step=True,expected_images=names,distribution_check=verify,shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
    d=game.read(folder/'phase-110.json');assert d['actualPackagedClient'] and not d['personalSaveAccessed'];verify(d['presentationMetrics'])
    game.write(out/'result.json',{'binary':game.digest(b),'directory':str(folder),'bundle':pack.parent.name})
def playable():
    b=obs/game.read(obs/'build.json')['binary'];pack=gear.mount(out)
    assert game.digest(b)==game.read(out/'result.json')['binary']
    art.prepare_playable(b,output=out,build_name='K01-Flush932-'+game.digest(b)[:12],release_manifest=art.NORMAL/'static.json',overlay=pack,shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
    p=game.read(out/'playable.json');launcher=Path(p['workingDirectory'])/'逐光.exe'
    if not launcher.is_file():shutil.copy2(old['launcher'],launcher)
    game.write(out/'playable.json',dict(p,launcher=str(launcher),installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for act in sys.argv[1:]:dict(build=build,capture=capture,playable=playable)[act]()

