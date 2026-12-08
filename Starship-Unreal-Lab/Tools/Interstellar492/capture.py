"""One guarded ordinary-client campaign; no personal profile or OS input."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Interstellar492';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as core
SHOTS={125:['jump-core-quote','jump-core-save-failed','jump-core-installed','interstellar-route'],
       126:['interstellar-quantum','industrial-port','industrial-trade'],127:['returned-ledger']}
def seed():
 r=core.read(L/'Automation/Evidence/Interstellar488/native-current.json');assert r['passed']
 return Path(r['folder'])/'before-manufacture.json'
def run(height):
 core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed
 result=core.capture(height,normal=O)
 if result.get('deferred'):return result
 rows=[core.read(core.OUT/f'shipping/{height}/phase-{p}.json')['presentationMetrics'] for p in SHOTS]
 assert all(x['passed'] and x['normalEntry'] and x['transactionRecovery'] and x['flightHandoff'] for x in rows)
 assert rows[0]['finalState']==rows[1]['loadedState'] and rows[1]['finalState']==rows[2]['loadedState']
 final=rows[2]['finalState'];assert final['economy']['hold']['parts']['units']==0
 core.write(O/f'journey{height}.json',dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),
     normalEntry=True,transactionRecovery=True,flightHandoff=True,crossProcessFreight=True))
 return dict(passed=True,height=height,pictures=8)
if __name__=='__main__':
 if sys.argv[1]=='gate':core.OUT=E;print(core.gate()[1])
 else:print(run(int(sys.argv[1])))
