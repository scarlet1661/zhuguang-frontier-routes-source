"""Private native import, cook and same-view Shipping comparison of the bridge deck."""
import os
import sys
from pathlib import Path

from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

out=game.lab/'Automation/Evidence/BridgeTreadArt/native'
out.mkdir(exist_ok=True)
base='/Game/World428/BinBridge637/SM_OreBinAccessBridgeEnds'
candidate='/Game/BridgeTreadArt/SM_MineBridge_CassetteDeck'
normal=game.lab/'Automation/Evidence/RobotDispatch722/normal'
assembly=game.lab/'Content/World428/Data/assembly.json'
seed=game.lab/'Automation/Evidence/BerthContact641/terminal/shipping/720/crew-seed.json'


def prepare():
    native=game.host/'Content'/(base[6:]+'.uasset')
    baseline=game.read(game.lab/'Automation/Evidence/BinBridge637/ends/release-input.json')['meshSHA']
    assert game.digest(native)==game.digest(game.lab/'Content'/(base[6:]+'.uasset'))==baseline
    for phase in ('create','reopen'):
        if (out/(phase+'.json')).exists(): continue
        game.guard.idle(game.host)
        args=[str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
              '-script='+str(Path(__file__).with_name('bridge_tread_native.py')),*game.guard.FLAGS]
        with reserve('texture'):
            game.run_tool(args,game.host,phase,out,dict(os.environ,BRIDGE_TREAD_LAB=str(game.lab),
                          BRIDGE_TREAD_PHASE=phase,WAYFARER_COMMANDLET='1'))
        assert (out/(phase+'.json')).is_file(),out/(phase+'.log')
    info=game.read(out/'reopen.json')
    assert info==game.read(out/'create.json') and info['asset']==candidate
    game.write(out/'asset.json',info)
    table=game.read(assembly)
    row,=[r for r in table['pieces'] if r['id']=='belt_mine/bridge637']
    assert row['asset']==base and not row.get('visualAsset')
    # The runtime requires this exact stock path. The observation program sets
    # the mesh on this display component after arrival in the private voyage.
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(candidate[6:]),'MineBridgeTreadArtCook',assets_only=True,container_name='MineBridgeTread_7_P')
    assert game.digest(native)==baseline


if __name__=='__main__':
    observe_stop_request()
    prepare()
