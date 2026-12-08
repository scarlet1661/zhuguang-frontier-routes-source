"""Compare the isolated normal edit with the existing Cavern arrival observer."""
from pathlib import Path
import sys
from crew_module_review import game, import_and_reopen, observe_stop_request

out = game.lab/'Automation/Evidence/Foreground660'


def prepare():
    game.guard.idle(game.host)
    import_and_reopen(out)
    spec = game.read(out/'admission.json')
    assembly = game.read(game.lab/'Content/World428/Data/assembly.json')
    rock, = (r for r in assembly['pieces'] if r['id']=='belt_mine/foundation574/rock00')
    assert rock['visualAsset'] == spec['original']
    rock['visualAsset'] = spec['asset']
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(spec['asset'][6:]),'Foreground660Cook',assembly=assembly)


def build():
    sys.path.insert(0,str(game.lab/'Tools/Patrol334'))
    import flight_audit
    flight_audit.OUT = out/'build-candidate'
    flight_audit.OUT.mkdir(exist_ok=True)
    if (flight_audit.OUT/'build.json').exists():
        return
    ref = game.read(out/'admission.json')
    def check_candidate(name,raw):
        if name=='WayfarerOuterArt.cpp':
            expected=('VisualPath==TEXT("'+ref['original']+'")').encode()
            assert raw.count(expected)==1
            return raw.replace(expected,('VisualPath==TEXT("'+ref['asset']+'")').encode())
        def path(key):
            asset = ref[key]
            return (asset+'.'+asset.split('/')[-1]).encode()
        assert raw.count(path('original')) == 1
        return raw.replace(path('original'),path('asset'))
    source=game.lab/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    flight_audit.build(prepare=lambda:None,audit=source/'WayfarerPatch323Audit.inl',
        edit_names={'WayfarerCavern613Audit.inl','WayfarerOuterArt.cpp'},edit_source=check_candidate,marker=ref['asset'])


def capture(height):
    receipt=game.read(out/'build-candidate/build.json')
    binary=out/'build-candidate'/game.exe.name
    assert receipt['hostRestored'] and game.digest(binary)==receipt['sha']
    seed=out.parent/'BerthContact641/terminal/shipping/720/crew-seed.json'
    game.capture('Cavern615',binary=binary,folder=out/'shipping'/str(height),bundle_dir=out/'bundle',
                 height=height,base_version=661,seed=seed)


if __name__=='__main__':
    observe_stop_request()
    action=sys.argv[1]
    if action=='prepare':prepare()
    elif action=='build':build()
    else:capture(int(action))
