"""Four representative frames per resolution; one real regional route across two processes."""
import ctypes,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Outer425';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
SHOTS={125:['outer-hub-trade'],126:['belt-mine-arrival','silent-relay-arrival','recovery-save-failed']}
def seed():
 r=core.read(E/'native-current.json');p=Path(r['fullProof'])/'start-seed.json'
 assert core.read(Path(r['fullProof'])/'journey.json')['passed']
 d=core.read(p);assert d['flight']['dock']=='haven' and d['stage']=='available' and d['state_schema']==15
 return p
def run(height):
 ctypes.windll.kernel32.SetErrorMode(0x8003);core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed
 result=core.capture(height,normal=OUT)
 if result.get('deferred'):return result
 a=core.read(core.OUT/f'shipping/{height}/phase-125.json')['presentationMetrics'];b=core.read(core.OUT/f'shipping/{height}/phase-126.json')['presentationMetrics']
 assert a['passed'] and b['passed'] and a['flightHandoff'] and b['transactionRecovery'] and a['finalState']==b['loadedState']
 assert b['finalState']['stage']=='settled' and b['finalState']['order_key']=='relay_recovery'
 core.write(OUT/f'outer{height}.json',dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),normalEntry=a['normalEntry'] and b['normalEntry'],transactionRecovery=True,flightHandoff=True,crossProcessFreight=True))
 return dict(passed=True,height=height,pictures=4)
if __name__=='__main__':print(run(int(sys.argv[1])))
