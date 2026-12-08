"""Check the C00 banding on the actual inbound leg with the released RockMain surface."""
import sys

from candidate_review import game, observe_stop_request

out = game.lab / 'Automation/Evidence/Approach619'
release = game.lab / 'Automation/Evidence/ServiceLOD618'
private = game.lab / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'


def observer(name, raw):
    assert name == 'WayfarerCavern613Audit.inl'
    source = raw.decode('utf8').replace('\r\n', '\n')
    marker = '        ActionsDone=true;'
    assert source.count(marker) == 1
    before = '''        UStaticMeshComponent* Visual=nullptr;
        UStaticMeshComponent* Query=nullptr;
        for(auto* Part:Parts){
            if(!Part->ComponentTags.Contains(TEXT("belt_mine/environment/middle/C00")))continue;
            if(Part->ComponentTags.Contains(TEXT("MineEnvironmentContact571")))Query=Part;
            if(Part->ComponentTags.Contains(TEXT("MineEnvironment571")))Visual=Part;
        }
        if(!Visual||!Query||!Visual->GetStaticMesh()||!Query->GetStaticMesh()||
            !Visual->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/World428/Finish568/Meshes/SM_W04_Mine_RockMain."))||
            !Query->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/World428/Placed/SM_W04_Mine_RockMain."))||
            !Query->GetRelativeTransform().Equals(Visual->GetRelativeTransform()))
            return End(false,TEXT("C00 original visual/query pair missing"));
        auto* Replacement=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/World428/RockMain583/Meshes/SM_W04_Mine_RockMain"));
        if(!Replacement||!Replacement->GetBoundingBox().Equals(Query->GetStaticMesh()->GetBoundingBox(),.03)||
            !Visual->SetStaticMesh(Replacement))return End(false,TEXT("C00 private mesh unavailable"));
        auto* Surface=Visual->CreateDynamicMaterialInstance(0);
        if(!Surface)return End(false,TEXT("C00 visual material missing"));
        const double Scale=Visual->GetRelativeScale3D().X;
        Surface->SetScalarParameterValue(TEXT("DetailTiling"),420.*Scale/3.);
        Surface->SetScalarParameterValue(TEXT("SecondTiling"),420.*Scale/7.5);
        '''
    source = source.replace(marker, before.rstrip() + '\n' + marker)
    marker = 'if(!WaitingImage){'
    assert source.count(marker) == 1
    source = source.replace(marker, marker + '''
        if(!B(R.Stations->AuditMineEnvironment571(),"passed"))return End(false,TEXT("C00 contact/context mismatch"));''')
    return source.encode('utf8')


def build():
    sys.path.insert(0, str(game.lab / 'Tools/Patrol334'))
    import flight_audit
    flight_audit.OUT = out / 'build'
    flight_audit.OUT.mkdir(parents=True, exist_ok=True)
    assert not (flight_audit.OUT / 'build.json').exists()
    flight_audit.build(prepare=lambda: None, audit=private/'WayfarerPatch323Audit.inl',
                       edit_names={'WayfarerCavern613Audit.inl'}, edit_source=observer,
                       marker='C00 original visual/query pair missing')


def fly(height):
    receipt = game.read(out/'build/build.json')
    binary = out/'build'/game.exe.name
    assert receipt['hostRestored'] and game.digest(binary) == receipt['sha']
    game.capture('Cavern615', binary=binary, folder=out/str(height), height=height,
                 base_version=618, base_content_only=True)


if __name__ == '__main__':
    observe_stop_request()
    if sys.argv[1]=='build':
        build()
    else:
        fly(int(sys.argv[1]))
