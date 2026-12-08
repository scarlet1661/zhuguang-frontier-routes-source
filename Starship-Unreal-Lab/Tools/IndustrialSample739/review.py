"""Review the removable sample trays against the ordinary MAIN738 industrial hall."""
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path[:0] = [str(LAB/'Tools/UI298'), str(LAB/'Tools/RockStation613'), str(LAB/'Tools')]
import release  # Bind the ordinary Shipping packager prior to loading the guard.
from candidate_review import game, observe_stop_request
from beacon_distance671 import build
from Workflow.resource_budget import reserve

OUT = LAB/'Automation/Evidence/IndustrialSample739'
FAMILY = LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-06-industrial-port-v1'
PACKAGE = FAMILY/'candidate-sample-cassette-p0'
MANIFEST = 'e8743b29889a70eac70f2d52b6552119f2b41e7b6da9522d411bc4f4d88518b1'
LAYOUT = Path('Content/Industrial495/Data/assembly.json')
BASE = LAB/'Automation/Evidence/PumpCore738r3/normal'
SEED = LAB/'Automation/Evidence/Review500/industrial-seed.json'
RACK = 'industrial_exchange/interior/s01'


def admit():
    handoff = game.read(FAMILY/'handoff-sample-cassette-p0.json')
    manifest = PACKAGE/'SHA256SUMS.txt'
    assert MANIFEST == game.digest(manifest) == handoff['deliver']['sha256sums']
    files = {}
    for line in manifest.read_text('utf-8-sig').splitlines():
        expected, name = line.split(maxsplit=1)
        path = (PACKAGE/name).resolve()
        assert path.is_relative_to(PACKAGE) and path not in files and game.digest(path)==expected, name
        files[path] = expected
    assert set(files)|{manifest} == {p for p in PACKAGE.rglob('*') if p.is_file()}
    assert len(files)+1 == handoff['deliver']['files'] == 24
    binding = game.read(PACKAGE/'data/binding.json')
    assert binding['flags']==handoff['flags'] and not any(binding['flags'].values())
    assert game.digest(LAB/'Automation/Evidence/IndustrialSampleSelection/claude-brief.md') == binding['brief']['sha256']
    fbx = binding['fbx']
    assert files[PACKAGE/fbx['file']]==fbx['sha256'] and game.digest(FAMILY/fbx['template']['path'])==fbx['template']['sha256']
    assert game.read(PACKAGE/'data/mount.json')==binding['mount'] and binding['mount']['id']==RACK
    assert game.digest(LAB/LAYOUT)==game.digest(LAB/'Automation/Evidence/DoorFrame717r1/bundle/assembly.json')
    for row in binding['slots']:
        path = Path('Content')/(row['material'][6:]+'.uasset')
        assert game.digest(LAB/path)==game.digest(game.host/path)
    game.write(OUT/'admission.json',dict(commit='da481fce',manifest=MANIFEST,files=len(files)+1,
        fbx=fbx['sha256'],brief=binding['brief']['sha256'],installedLayoutSHA=game.digest(LAB/LAYOUT)))


def assets():
    if not (OUT/'admission.json').is_file():
        admit()
    binding = game.read(PACKAGE/'data/binding.json')
    native = OUT/'native'
    native.mkdir(exist_ok=True)
    for phase in ('create','reopen'):
        if (native/(phase+'.json')).is_file():
            continue
        with reserve('texture'):
            game.guard.idle(game.host)
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                '-script='+str(HERE/'native.py'),*game.guard.FLAGS],game.host,phase,native,
                dict(os.environ, WF496_PHASE=phase, WF496_OUT=str(native), WF496_LAB=str(LAB), WAYFARER_COMMANDLET='1'))
        assert (native/(phase+'.json')).is_file(), phase
    assert game.read(native/'create.json')==game.read(native/'reopen.json')
    mount = binding['mount']
    scene = game.read(LAB/LAYOUT)
    assert len(scene['pieces'])==28 and len(scene['contacts'])==36 and not any(r['id']==RACK for r in scene['pieces'])
    scene['pieces'].append({k:mount[k] for k in ('id','asset','locationUeCm','xAxisUe','yAxisUe','zAxisUe')})
    if not (OUT/'bundle/files.json').exists():
        game.write(OUT/'asset.json',dict(asset=mount['asset'],meshInput=binding['fbx']['sha256'],cookSinglePackageNoRefs=True))
        game.bundle(OUT,Path(mount['asset'][6:]),'SampleCassette739Cook',assembly=scene,
            assembly_mount='Industrial495/Data/assembly.json',container_name='zzzIndustrialSample739_30_P')
    assert game.read(OUT/'bundle/assembly.json')==scene


def observer():
    """Pin the desktop sources; allow one named display row and photograph it on/off."""
    hashes = game.read(BASE/'static.json')['sourceHashes'].copy()
    refs = game.read(LAB/'Automation/Evidence/RobotDispatch729/normal/acceptance-plan.json')['options']['baseline_sources']
    source = LAB/'Plugins/WayfarerRuntime/Source'
    pins = {}
    for name,expected in hashes.items():
        if game.digest(source/name)!=expected:
            ref=LAB/refs[name]
            assert game.digest(ref)==expected, name
            pins[name]=ref
    staging=OUT/'observer-inputs'
    staging.mkdir(exist_ok=True)

    def edit(name, edits):
        key = 'WayfarerRuntime/Private/'+name
        content = pins.get(key,source/key).read_text('utf8')
        for old,new in edits:
            assert content.count(old)==1,(name,old[:55])
            content=content.replace(old,new)
        path=staging/name
        path.write_bytes(content.encode('utf8'))
        pins[key]=path
        hashes[key]=game.digest(path)

    edit('WayfarerStationInterior.cpp', [('if(Pieces.Num()!=(Industrial?28:24)',
        'const bool SampleRack=Industrial && Ids.Contains(TEXT("industrial_exchange/interior/s01"));\n'
        '    if(Pieces.Num()!=(Industrial?(SampleRack?29:28):24)')])
    start='if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerEquipment504")))return Equipment504(R,Pilot);'
    activation='if(!Check(TEXT("hall501 installed private interior active"),Root&&I(Inside,"visible")==32))return End(false);'
    photos='if(!Check(TEXT("hall501 observer does not change campaign"),Equal(V(Before).Data,V(G.Session.Data()).Data)))return End(false);'
    edit('WayfarerHall501Audit.inl', [
        (start,start+'\n static UStaticMeshComponent* SampleRack=nullptr; static bool StockDone=false; static int StockWarm=0;'),
        (activation,(HERE/'rack-check.inl').read_text('utf8')),
        (photos,photos+'\n'+(HERE/'rack-photo.inl').read_text('utf8')),
        ('if(++View==3)return End(true);Warm=0;Pending=false;', 'if(++View==3)return End(true);Warm=0;Pending=false;StockDone=false;StockWarm=0;')])
    dest=OUT/'observer'
    if not (dest/'build.json').is_file():
        with reserve('build'):
            build(dest,738,isolated_sources=pins)
    receipt=game.read(dest/'build.json')
    assert receipt['sourceHashes']==hashes and receipt['hostRestored']
    assert game.digest(dest/receipt['binary'])==receipt['sha256']
    return dest/receipt['binary']


def capture(height):
    folder=OUT/str(height)
    if not (folder/'captures.json').is_file():
        game.capture('Hall501',binary=observer(),bundle_dir=OUT/'bundle',folder=folder,
                     height=height,base_version=738,seed=SEED,fixed_step=True)


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    observe_stop_request()
    mode=sys.argv[1]
    if mode=='admit':
        admit()
    elif mode=='run':
        assets()
        for h in (720,1080):
            capture(h)
    else:
        raise SystemExit('Use admit or run')
