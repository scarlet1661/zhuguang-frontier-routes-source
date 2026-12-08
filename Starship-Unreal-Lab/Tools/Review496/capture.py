"""Same ordinary client, necessary interstellar/industrial views and installed deck."""
import sys,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review496';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as core
from Interstellar492.capture import seed
SHOTS={125:['jump-core-quote','jump-core-save-failed','jump-core-installed','interstellar-route'],
       126:['interstellar-quantum','industrial-approach','industrial-port','industrial-window','industrial-counter','industrial-trade'],127:['returned-ledger']}
def run(h):
    core.OUT=E/'client/terminal';core.SHOTS=SHOTS;core.native_identity=seed
    result=core.capture(h,normal=O)
    if result.get('deferred'):return result
    rows=[core.read(core.OUT/f'shipping/{h}/phase-{p}.json')['presentationMetrics'] for p in SHOTS]
    assert all(x['passed'] and x['normalEntry'] and x['transactionRecovery'] and x['flightHandoff'] for x in rows)
    assert rows[1]['industrialWalking'] and all(a['finalState']==b['loadedState'] for a,b in zip(rows,rows[1:]))
    core.write(O/f'journey{h}.json',dict(result,resolution=[h*16//9,h],output=str(core.OUT/f'shipping/{h}'),normalEntry=True,transactionRecovery=True,flightHandoff=True,crossProcessFreight=True,industrialWalking=True))
    return dict(passed=True,height=h,pictures=11)
def lift(h):
    core.OUT=E/'client/terminal-lift';core.SHOTS={108:['lift-deck-installed']}
    p=L/'Tools/Lift484/capture.py';spec=importlib.util.spec_from_file_location('lift_seed',p);c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
    core.native_identity=c.native_identity
    result=core.capture(h,normal=O)
    if result.get('deferred'):return result
    m=core.read(core.OUT/f'shipping/{h}/phase-108.json')['presentationMetrics'];assert m['passed'] and m['installedAssets'] and m['meshSwaps']==0
    core.write(O/f'lift{h}.json',dict(result,resolution=[h*16//9,h],output=str(core.OUT/f'shipping/{h}'),installedAssets=True))
    return dict(passed=True,height=h,pictures=1)
if __name__=='__main__':
    if sys.argv[1]=='gate':core.OUT=E;print(core.gate()[1])
    elif sys.argv[1]=='lift':print(lift(int(sys.argv[2])))
    else:print(run(int(sys.argv[1])))
