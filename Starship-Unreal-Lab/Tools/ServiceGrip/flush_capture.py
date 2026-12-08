"""Photograph E2 in the released cargo aisle and from standing height at the right jamb."""
import sys
from pathlib import Path

lab = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(lab/'Tools/UI298'),str(lab/'Tools/RockStation613')]
import release as shipping_release  # load the release packager before the native guard's shipping alias
from candidate_review import game, observe_stop_request
from beacon_distance671 import build
from Workflow.resource_budget import reserve

out = lab/'Automation/Evidence/ServiceEntryE2'
release = out.parent/'RobotDispatch729/normal'
owner = 'WayfarerRuntime/Private/WayfarerAssets382Audit.inl'

# Normal standing eye height, ship-local centimetres, unchanged gameplay lens.
detail_photos = (
    ('shoulder-hab.png', (289,-23,162), (407,-78,238)),
    ('shoulder-cockpit.png', (556,-18,163), (448,76,239)),
    ('jamb-pocket.png', (395,-31,153), (432,91,141)),
    ('sill-foot.png', (311,24,157), (426,-76,8)),
    ('doorway-oblique.png', (90,56,160), (430,0,136)),
)

def prepare(shipwide=False, shoulder=False, cockpit_floor=False, formed_foot=False, cockpit_shoulders=False, cockpit_details=False):
    hashes = game.read(release/'static.json')['sourceHashes'].copy()
    refs = game.read(release/'acceptance-plan.json')['options']['baseline_sources']
    pins = {}
    for key,sha in hashes.items():
        if game.digest(lab/'Plugins/WayfarerRuntime/Source'/key)!=sha:
            pins[key] = lab/refs[key]
            assert game.digest(pins[key])==sha, key
    path = pins.get(owner,lab/'Plugins/WayfarerRuntime/Source'/owner)
    code = path.read_text('utf8')
    directory = out.parent/'K01Frames730' if shipwide else out
    changes = [('FVector(-780,0,168)','FVector(-605,-10,157)'),
               ('FVector(-952,0,140)-Eye','FVector(-717,-104,38)-Eye')]
    if shoulder:
        directory=out.parent/'ServiceShoulder732'
        directory.mkdir(exist_ok=True)
        changes=[('FVector(-780,0,168)','FVector(-561,-60,166)'),
                 ('FVector(-952,0,140)-Eye','FVector(-725,66,210)-Eye')]
    if cockpit_floor:
        directory=out.parent/('CockpitSill734r1' if formed_foot else 'CockpitSill734')
        directory.mkdir(exist_ok=True)
        changes=[('FVector(-200,30,166):FVector(-780,0,168)',
                  'FVector(0,15,160):FVector(240,-56,156)'),
                 ('FRotator(-2.7261769,-176.0995062,0):(FVector(-952,0,140)-Eye).Rotation()',
                  '(FVector(430,0,142)-Eye).Rotation():(FVector(426,10,7)-Eye).Rotation()')]
        if formed_foot:
            # Let the normal load notice expire. Exercise both real leaf nodes
            # only after the last photograph, so it cannot change either view.
            changes.append(('if(++Warm<90) return {};','if(++Warm<210) return {};'))
            end='if(++Step==2){auto Receipt=Result(true);Set(Receipt,"defaultCabinet",true);'
            changes.append((end,'''if(++Step==2){
                auto* Left=R.Ship->Resolve(TEXT("n01101"));
                auto* Right=R.Ship->Resolve(TEXT("n01107"));
                if(!Need(Left && Right,TEXT("cockpit pressure leaves present")))return Result(false);
                R.Ship->SetDoor(0,false); R.Ship->Advance(1);
                const double Shut=Right->GetRelativeLocation().Y-Left->GetRelativeLocation().Y;
                R.Ship->SetDoor(0,true); R.Ship->Advance(1);
                const double Open=Right->GetRelativeLocation().Y-Left->GetRelativeLocation().Y;
                R.Ship->SetDoor(0,false);
                if(!Need(FMath::IsNearlyEqual(Shut,90.,.05) && FMath::IsNearlyEqual(Open,280.,.05),
                         TEXT("cockpit pressure leaves close and retract"))) return Result(false);
                int32 Tris=0;
                for(TActorIterator<AActor> It(R.GetWorld()); It; ++It) if(It->ActorHasTag(TEXT("part_00739"))){
                    auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                    UStaticMesh* M=C?C->GetStaticMesh():nullptr;
                    if(M && M->GetRenderData() && C->IsVisible() && C->GetCollisionEnabled()==ECollisionEnabled::NoCollision)
                        Tris=M->GetRenderData()->LODResources[0].GetNumTriangles();
                }
                if(!Need(Tris>0,TEXT("cockpit walk plate loaded at original visual mount")))return Result(false);
                auto Receipt=Result(true); Set(Receipt,"floorTriangles",Tris);
                Set(Receipt,"closedLeafCentersCm",Shut); Set(Receipt,"openLeafCentersCm",Open);
                Set(Receipt,"defaultCabinet",true);'''))
    if cockpit_shoulders:
        directory=out.parent/'CockpitShoulder735'
        changes=[
            ('FVector(-200,30,166):FVector(-780,0,168)',
             'FVector(0,15,160):FVector(622,46,164)'),
            ('FRotator(-2.7261769,-176.0995062,0):(FVector(-952,0,140)-Eye).Rotation()',
             '(FVector(430,0,142)-Eye).Rotation():(FVector(430,-15,199)-Eye).Rotation()'),
            ('if(++Warm<90) return {};','if(++Warm<210) return {};'),
            ('if(++Step==2){auto Receipt=Result(true);Set(Receipt,"defaultCabinet",true);',
             '''if(++Step==2){
                int32 HeaderTriangles=0;
                for(TActorIterator<AActor> It(R.GetWorld()); It; ++It) if(It->ActorHasTag(TEXT("part_01041"))){
                    auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                    UStaticMesh* M=C?C->GetStaticMesh():nullptr;
                    if(M && C->IsVisible() && C->GetCollisionEnabled()==ECollisionEnabled::NoCollision && M->GetRenderData())
                        HeaderTriangles=M->GetRenderData()->LODResources[0].GetNumTriangles();
                }
                if(!Need(HeaderTriangles>0,TEXT("visible fixed cockpit header")))return Result(false);
                auto* Left=R.Ship->Resolve(TEXT("n01101")); auto* Right=R.Ship->Resolve(TEXT("n01107"));
                if(!Need(Left && Right,TEXT("cockpit leaves present"))) return Result(false);
                R.Ship->SetDoor(0,false); R.Ship->Advance(1);
                double Shut=Right->GetRelativeLocation().Y-Left->GetRelativeLocation().Y;
                R.Ship->SetDoor(0,true); R.Ship->Advance(1);
                double Open=Right->GetRelativeLocation().Y-Left->GetRelativeLocation().Y;
                if(!Need(FMath::IsNearlyEqual(Shut,90.,.05) && FMath::IsNearlyEqual(Open,280.,.05),TEXT("leaves close and retract")))return Result(false);
                R.Ship->SetDoor(0,false);
                auto Receipt=Result(true); Set(Receipt,"headerTriangles",HeaderTriangles);
                Set(Receipt,"closedLeafCentersCm",Shut); Set(Receipt,"openLeafCentersCm",Open);
                Set(Receipt,"defaultCabinet",true);''')]
    if cockpit_details:
        directory=out.parent/'CockpitShoulder735r1/detail'
        directory.mkdir(exist_ok=True)
        def vectors(points):
            return ','.join(f'FVector({x},{y},{z})' for x,y,z in points)
        eyes=vectors(eye for _,eye,_ in detail_photos)
        targets=vectors(target for _,_,target in detail_photos)
        names=','.join(f'TEXT("{name}")' for name,_,_ in detail_photos)
        changes=[
            ('const FVector Eye=Step==0?FVector(-200,30,166):FVector(-780,0,168);',
             'const FVector Eyes[]={'+eyes+'}; const FVector Eye=Eyes[Step];'),
            ('const FRotator Angle=Step==0?FRotator(-2.7261769,-176.0995062,0):(FVector(-952,0,140)-Eye).Rotation();',
             'const FVector Targets[]={'+targets+'}; const FRotator Angle=(Targets[Step]-Eye).Rotation();'),
            ('Name=Step==0?TEXT("aisle.png"):TEXT("service.png");',
             'const TCHAR* Files[]={'+names+'}; Name=Files[Step];'),
            ('if(++Warm<90) return {};','if(++Warm<(Step==0?210:60)) return {};'),
            ('if(++Step==2){auto Receipt=Result(true);Set(Receipt,"defaultCabinet",true);',
             'if(++Step==UE_ARRAY_COUNT(Eyes)){auto Receipt=Result(true);Set(Receipt,"defaultCabinet",true);')]
    if shipwide:
        # First-person review from the habitat side of all three remaining apertures.
        cases=game.read(directory/'profiles.json')
        ids=['part_01067']+[row['anchor'] for row in cases]
        triangles=[game.read(out/'reopen.json')['triangles']]+[row['triangles'] for row in cases]
        check='const TCHAR* Names[]={'+','.join('TEXT("'+k+'")' for k in ids)+'};\n'
        check+='const int Expected[]={'+','.join(str(n) for n in triangles)+'};\n'
        check+='''for(int I=0;I<4;++I){
            bool Found=false;
            for(TActorIterator<AActor> It(R.GetWorld()); It; ++It) if(It->ActorHasTag(FName(Names[I]))){
                auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                UStaticMesh* M=C?C->GetStaticMesh():nullptr;
                if(M && C->IsVisible() && C->GetCollisionEnabled()==ECollisionEnabled::NoCollision
                    && M->GetRenderData() && M->GetRenderData()->LODResources[0].GetNumTriangles()==Expected[I]) Found=true;
            }
            if(!Need(Found,Names[I]))return Result(false);
        }
        '''
        changes=[
            ('const FVector Eye=Step==0?FVector(-200,30,166):FVector(-780,0,168);',
             'const FVector Eyes[]={FVector(67,-22,160),FVector(150,12,160),FVector(-26,63,160)}; const FVector Eye=Eyes[Step];'),
            ('const FRotator Angle=Step==0?FRotator(-2.7261769,-176.0995062,0):(FVector(-952,0,140)-Eye).Rotation();',
             'const FVector Targets[]={FVector(-200,0,130),FVector(430,0,130),FVector(0,335,132)}; const auto Angle=(Targets[Step]-Eye).Rotation();'),
            ('Name=Step==0?TEXT("aisle.png"):TEXT("service.png");',
             check+'const TCHAR* Files[]={TEXT("cargo.png"),TEXT("cockpit.png"),TEXT("boarding.png")}; Name=Files[Step];'),
            ('if(++Step==2){auto Receipt=Result(true);Set(Receipt,"defaultCabinet",true);',
             'if(++Step==3){auto Receipt=Result(true);Set(Receipt,"fixedFrames730",true);Set(Receipt,"defaultCabinet",true);')]
    for old,new in changes:
        assert code.count(old)==1
        code = code.replace(old,new)
    cam = directory/'observer-source'/path.name
    cam.parent.mkdir(exist_ok=True)
    cam.write_bytes(code.encode('utf8'))
    pins[owner] = cam
    hashes[owner] = game.digest(cam)
    observer = directory/'observer'
    if not (observer/'build.json').exists():
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),directory/'authorization.json',0)
        with reserve('build'):
            build(observer,729,isolated_sources=pins)
    receipt = game.read(observer/'build.json')
    assert receipt['hostRestored'] and receipt['sourceHashes']==hashes
    exe=observer/receipt['binary']
    assert receipt['sha256']==game.digest(exe)
    return exe

def photograph_guide_track(revision=False):
    """Reuse both approved camera binaries and the original photographs."""
    import shutil
    base=out.parent/'CockpitShoulder735r1'
    track=out.parent/('CockpitTrack736r1' if revision else 'CockpitTrack736')
    stack=track/'layered'
    stack.mkdir(exist_ok=True)
    files={}
    for bundle in (base/'layered',track/'bundle'):
        for name,sha in game.read(bundle/'files.json').items():
            assert name not in files and game.digest(bundle/name)==sha
            if not (stack/name).exists():
                shutil.copy2(bundle/name,stack/name)
            assert game.digest(stack/name)==sha
            files[name]=sha
    game.write(stack/'files.json',files)
    seed=out.parent/'K01DoorOverview732/shipping-720/crew-seed.json'
    assert game.digest(seed)==game.read(base/'review.json')['isolatedSaveSha256']
    for height,observer,baseline in (
            (720,out.parent/'CockpitShoulder735/observer',base/'after'),
            (1080,base/'detail/observer',base/'detail/1080')):
        before=game.read(baseline/'captures.json')
        binary=observer/game.read(observer/'build.json')['binary']
        assert game.digest(binary)==before['clientSha256']
        target=track/'shipping'/str(height)
        if not (target/'captures.json').exists():
            game.capture('Distribution725',binary=binary,folder=target,base_version=731,
                         bundle_dir=stack,height=height,fixed_step=True,seed=seed,
                         expected_images=[sample['file'] for sample in before['samples']])
        after=game.read(target/'captures.json')
        assert after['samples']==before['samples'] and before['clientSha256']==after['clientSha256']

if __name__=='__main__':
    observe_stop_request()
    if '--guide-track' in sys.argv or '--guide-track-r1' in sys.argv:
        photograph_guide_track(revision='--guide-track-r1' in sys.argv)
        sys.exit(0)
    if '--cockpit-details' in sys.argv:
        root=out.parent/'CockpitShoulder735r1'
        dest=root/'detail/1080'
        if not (dest/'captures.json').exists():
            seed=out.parent/'K01DoorOverview732/shipping-720/crew-seed.json'
            assert game.digest(seed)==game.read(root/'review.json')['isolatedSaveSha256']
            binary=prepare(cockpit_details=True)
            game.capture('Distribution725',binary=binary,folder=dest,base_version=731,seed=seed,
                         bundle_dir=root/'layered',height=1080,fixed_step=True,
                         expected_images=[name for name,_,_ in detail_photos])
        sys.exit(0)
    if '--cockpit-shoulders' in sys.argv:
        import shutil
        fitted='--seat-face' in sys.argv
        directory=out.parent/('CockpitShoulder735r1' if fitted else 'CockpitShoulder735')
        previous=out.parent/'CockpitSill734r1/bundle'
        binary=prepare(cockpit_shoulders=True)
        if '--build' in sys.argv:
            sys.exit(0)
        stack=directory/'layered'
        seed=out.parent/'K01DoorOverview732/shipping-720/crew-seed.json'
        for side in ('before','after'):
            if fitted and side=='before':
                continue  # Same observer, seed and unchanged MAIN734 frames already captured.
            if side=='after' and '--baseline' in sys.argv:
                continue
            if side=='after':
                stack.mkdir(exist_ok=True)
                files={}
                for bundle in (previous,directory/'bundle'):
                    for name,sha in game.read(bundle/'files.json').items():
                        assert name not in files and game.digest(bundle/name)==sha
                        files[name]=sha
                        shutil.copyfile(bundle/name,stack/name)
                game.write(stack/'files.json',files)
            for height in (720,1080):
                dest=directory/(side if height==720 else f'{side}-{height}')
                if not (dest/'captures.json').exists():
                    game.capture('Distribution725',binary=binary,folder=dest,base_version=731,
                                 bundle_dir=stack if side=='after' else previous,seed=seed,
                                 height=height,fixed_step=True)
        sys.exit(0)
    shipwide='--ship' in sys.argv
    shoulder='--shoulder' in sys.argv
    formed_foot='--formed-foot' in sys.argv
    cockpit_floor=formed_foot or '--cockpit-floor' in sys.argv
    binary = prepare(shipwide,shoulder,cockpit_floor,formed_foot)
    if cockpit_floor:
        directory=out.parent/('CockpitSill734r1' if formed_foot else 'CockpitSill734')
        seed=out.parent/'K01DoorOverview732/shipping-720/crew-seed.json'
        heights=(720,1080) if '--both-sizes' in sys.argv else (720,)
        for height in heights:
            for side in ('before','after'):
                dest=directory/(side if height==720 else f'{side}-{height}')
                if '--build' in sys.argv or ('--baseline' in sys.argv and side=='after') or (dest/'captures.json').exists():
                    continue
                overlay=out.parent/'CockpitReturn733r1/bundle' if side=='before' else directory/'bundle'
                game.capture('Distribution725',binary=binary,folder=dest,base_version=731,bundle_dir=overlay,
                             fixed_step=True,height=height,seed=seed)
    elif shoulder:
        directory=out.parent/'ServiceShoulder732'
        for side in ('before','after'):
            dest=directory/side
            if '--build' in sys.argv or ('--baseline' in sys.argv and side=='after') or (dest/'captures.json').exists():
                continue
            bundle=directory/'bundle' if side=='after' else None
            game.capture('Distribution725',binary=binary,folder=dest,base_version=731,height=720,
                         bundle_dir=bundle,base_content_only=bundle is None,fixed_step=True,
                         seed=out.parent/'Circuit16/normal/shipping/720/crew-seed.json')
    elif shipwide and '--build' not in sys.argv:
        directory=out.parent/'K01Frames730'
        if not (directory/'fitted/captures.json').exists():
            game.capture('Doorways730',binary=binary,folder=directory/'fitted',bundle_dir=directory/'bundle',
                height=720,base_version=729,fixed_step=True,seed=out.parent/'Circuit16/normal/shipping/720/crew-seed.json')
    elif '--build' not in sys.argv:
        seed = out.parent/'Circuit16/normal/shipping/720/crew-seed.json'
        for side,bundle in [('before',out.parent/'ServiceEntryContinuousR1/bundle'),('after',out/'bundle')]:
            dest=out/side
            if not (dest/'captures.json').exists():
                game.capture('Distribution725',binary=binary,folder=dest,bundle_dir=bundle,
                             height=720,base_version=729,fixed_step=True,seed=seed)
        before,after=[game.read(out/s/'captures.json') for s in ('before','after')]
        assert before['samples']==after['samples'] and before['clientSha256']==after['clientSha256']
        assert all(before['images'][f]!=after['images'][f] for f in ('aisle.png','service.png'))
