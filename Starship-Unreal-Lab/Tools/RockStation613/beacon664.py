"""Pair stock and painted mine beacon mounts in the same frozen voyage frames."""
import sys
from foreground660_native import game, observe_stop_request

out = game.lab / 'Automation/Evidence/Beacon664'


def edit(name, raw):
    code = raw.decode('utf-8')
    def replace(old, new):
        nonlocal code
        assert code.count(old) == 1, old
        code = code.replace(old, new)
    replace('    static FString File;', '''    static FString File;
    static bool Painted=false;
    static TArray<UStaticMeshComponent*> Mounts;
    static UMaterialInterface* Paint=nullptr;''')
    replace('        ActionsDone=true;', '''        for(auto* C:Parts){
            if(C->ComponentTags.Contains(TEXT("belt_mine/reuse04"))||C->ComponentTags.Contains(TEXT("belt_mine/reuse05"))){
                if(C->GetMaterial(0)->GetName()!=TEXT("MI_AGP006_StructureDark")||
                   C->GetMaterial(1)->GetName()!=TEXT("MI_AGP006_Beacon")||C->ForcedLodModel!=3)
                    return End(false,TEXT("beacon664 slot mismatch"));
                Mounts.Add(C);
            }
        }
        Paint=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/World428/Finish563/MI_W11_MineShell.MI_W11_MineShell"));
        if(Mounts.Num()!=2||!Paint)return End(false,TEXT("beacon664 fixture missing"));
        ActionsDone=true;''')
    replace('File=FString(Names[Frame])+TEXT(".png");','File=FString(Names[Frame])+(Painted?TEXT("-paint.png"):TEXT(".png"));')
    replace('    ++Frame;', '''    if(!Painted){
        for(auto* C:Mounts)C->SetMaterial(0,Paint);
        Painted=true;WaitingImage=false;Settle=1;return {};
    }
    for(auto* C:Mounts)C->SetMaterial(0,nullptr);
    Painted=false;
    ++Frame;''')
    replace('    if(ReleaseCheck&&Frame==2)++Frame;', '    /* Include the 180 m threshold in this material study. */')
    return code.encode('utf-8')


def build():
    sys.path.insert(0, str(game.lab/'Tools/Patrol334'))
    import flight_audit
    flight_audit.OUT = out/'build'
    flight_audit.OUT.mkdir(parents=True, exist_ok=True)
    source = game.lab/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    flight_audit.build(prepare=lambda: None, audit=source/'WayfarerPatch323Audit.inl',
                       edit_names={'WayfarerCavern613Audit.inl'}, edit_source=edit, marker='beacon664 fixture missing')


def capture(height):
    receipt = game.read(out/'build/build.json')
    binary = out/'build'/game.exe.name
    assert receipt['hostRestored'] and game.digest(binary) == receipt['sha']
    seed = out.parent/'BerthContact641/terminal/shipping/720/crew-seed.json'
    game.capture('Cavern615', binary=binary, folder=out/'shipping'/str(height),
                 base_content_only=True, height=height, base_version=661, seed=seed)


if __name__ == '__main__':
    observe_stop_request()
    if sys.argv[1] == 'build':
        build()
    else:
        capture(int(sys.argv[1]))
