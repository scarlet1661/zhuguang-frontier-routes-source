"""Read-only receipt of the frozen compact legacy exercise UI."""
import ctypes,hashlib,json,shutil,sys,time
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review393'
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/candidate-legacy-p0'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
def frozen():
 assert sha(P/'SHA256SUMS.txt')=='0b44669d8e87df5b0c2d91fe591a7cfac36737fb68a3b66aab5204ee6bc49195'
 rows={}
 for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
  h,n=line.split(maxsplit=1);n=n.lstrip('* ');p=P/n
  assert p.resolve().is_relative_to(P.resolve()) and sha(p)==h,n
  rows[n]=h
 assert set(rows)|{'SHA256SUMS.txt'}=={p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}
 return rows
if __name__=='__main__':
 ctypes.windll.kernel32.SetErrorMode(0x8003)
 rows=frozen();write(E/'package.json',dict(passed=True,files=rows,manifestSHA=sha(P/'SHA256SUMS.txt')))
 module=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
 for n in ('Private/WayfarerClientHUD.cpp','Private/WayfarerPractice390Audit.inl','Public/WayfarerPracticePresentation.h','Private/WayfarerPracticePresentation.cpp'):
  dest=E/'backup'/n
  if not dest.exists():dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(module/n,dest)
 sys.path.insert(0,str(L/'Tools/Playable273'));from package import guard
 players=guard.player_activity(guard.processes());g=guard.GpuLoad()
 try:time.sleep(1);gpu=g.sample()
 finally:g.close()
 write(E/'gpu-gate.json',dict(players=players,gpu=gpu,graphicsStarted=False))
 print(json.dumps(dict(packageFiles=len(rows)+1,players=players,gpu=gpu['externalBusyPercent']),ensure_ascii=False))
