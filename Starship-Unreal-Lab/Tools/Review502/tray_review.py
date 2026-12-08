"""Check the industrial handoff tray against the released client and its original observers."""
import os
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'RockStation613'))
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

out=game.lab/'Automation/Evidence/Counter716'
family=game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-06-industrial-port-v1'
package=family/'candidate-counter-handoff-slot-p0'
asset='/Game/Industrial495/Interior/SM_W06I_CounterHandoff'
stock='/Game/Industrial495/Interior/SM_W06I_Counter'
layout=Path('Content/Industrial495/Data/assembly.json')

def admit():
    handoff=game.read(family/'handoff-main715-counter-handoff-slot.json')
    manifest=package/'SHA256SUMS.txt'
    assert game.digest(manifest)==handoff['deliver']['sha256sums']=='afab440139cfd7f836722a8a0f7837e8b03e09cfa728fb744786da5f5a4e38d3'
    files={}
    for line in manifest.read_text('utf-8-sig').splitlines():
        sha,name=line.split(maxsplit=1)
        item=(package/name).resolve()
        assert item.is_relative_to(package) and item not in files and game.digest(item)==sha,name
        files[item]=sha
    assert set(files)|{manifest}=={p for p in package.rglob('*') if p.is_file()}
    binding=game.read(package/'data/binding.json')
    assert game.digest(family/binding['source']['fbx'])==binding['source']['sha256']
    assert files[package/binding['newDisplay']['fbx']]==binding['newDisplay']['sha256']
    original=Path('Content/Industrial495/Interior/SM_W06I_Counter.uasset')
    original_sha=game.read(game.lab/'Automation/Evidence/Review497/asset-integration.json')['assets'][original.as_posix()]
    assert game.digest(game.lab/original)==game.digest(game.host/original)==original_sha
    table=game.read(game.lab/layout)
    rows={r['id']:r for r in table['pieces']}
    assert rows['industrial_exchange/interior/018']['asset']==rows['industrial_exchange/interior/019']['asset']==stock
    game.write(out/'admission.json',dict(packageManifest=game.digest(manifest),filesIncludingManifest=len(files)+1,
        privateFBX=binding['newDisplay']['sha256'],originalFBX=binding['source']['sha256'],originalAssetSHA=original_sha,
        originalLayout=game.digest(game.lab/layout),rollback=stock))

def native():
    admit()
    destination=out/'native'
    destination.mkdir(exist_ok=True)
    game.guard.idle(game.host)
    for phase in ('create','reopen'):
        if (destination/(phase+'.json')).is_file():continue
        env=dict(os.environ,WF496_PHASE=phase,WF496_OUT=str(destination),WF496_LAB=str(game.lab),WAYFARER_COMMANDLET='1')
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                '-script='+str(Path(__file__).with_name('tray_native.py')),*game.guard.FLAGS],
                game.host,phase,destination,env)
    result=game.read(destination/'reopen.json')
    assert result==game.read(destination/'create.json') and result['asset']==asset
    game.write(out/'asset.json',dict(asset=asset,meshInput=game.read(out/'admission.json')['privateFBX']))

def cook():
    admission=game.read(out/'admission.json')
    assert game.digest(game.lab/layout)==admission['originalLayout']
    scene=game.read(game.lab/layout)
    row=next(r for r in scene['pieces'] if r['id']=='industrial_exchange/interior/018')
    assert row['asset']==stock
    row['asset']=asset
    game.bundle(out,Path(asset[6:]),'Counter716Cook',assembly=scene,assembly_mount='Industrial495/Data/assembly.json')

def capture(height):
    game.capture('Hall501',folder=out/'shipping'/str(height),bundle_dir=out/'bundle',height=height,
        base_version=715,seed=game.lab/'Automation/Evidence/Review500/industrial-seed.json')

if __name__=='__main__':
    observe_stop_request()
    out.mkdir(exist_ok=True)
    mode,=sys.argv[1:]
    if mode in ('720','1080'):capture(int(mode))
    else:{'admit':admit,'import':native,'cook':cook}[mode]()
