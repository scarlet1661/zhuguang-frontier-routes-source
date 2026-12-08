"""MAIN396 only: nine representative originals, safe ordinary-client harness."""
import ctypes,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review396/normal'
sys.path.insert(0,str(LAB/'Tools'));from Session370 import capture as core
SHOTS={115:['patrol-running','full-paused','damaged-result','defend-running','incoming-aimed','incoming-strafe','reserve-running','reserve-result','escort-shieldstop']}
def seed():
 p=LAB/'Automation/Evidence/Crew368/shipping/720/crew368-state-107.json'
 assert core.sha(p)=='f62970ae4326a6cc44b269447cfc0023ac45c5f8d8e8c1f35b208b53476c5d4a'
 return p
def configure():
 core.OUT=OUT.parent/'terminal';core.SHOTS=SHOTS;core.native_identity=seed
def main(height):
 ctypes.windll.kernel32.SetErrorMode(0x8003);configure()
 result=core.capture(height,normal=OUT)
 if result.get('deferred'):raise RuntimeError('Player active or external GPU workload; deferred')
 p=core.read(core.OUT/f'shipping/{height}/phase-115.json')['presentationMetrics']
 assert p['passed'] and p['inputPassed'] and p['normalSessionUnchanged']
 core.write(OUT/f'terminal{height}.json',dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),normalEntry=p['normalSessionUnchanged'],inputPassed=p['inputPassed']))
 print({'passed':True,'height':height,'pictures':len(SHOTS[115])})
if __name__=='__main__':
 arg=sys.argv[1].removeprefix('terminal');assert arg in ('720','1080');main(int(arg))
