"""Receive the frozen seven-profile candidate; no writes into author material."""
import hashlib,json,shutil,sys,time
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Review396'
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/candidate-variants-p0'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
def receive():
 rows={}
 for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
  h,n=line.split(maxsplit=1);n=n.lstrip('* ');p=P/n
  assert p.resolve().is_relative_to(P.resolve()) and sha(p)==h,n
  rows[n]=h
 assert set(rows)|{'SHA256SUMS.txt'}=={p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}
 write(E/'package.json',dict(passed=True,files=rows,manifestSHA=sha(P/'SHA256SUMS.txt'),package=str(P)))
 module=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
 for n in ('Private/WayfarerPracticeHUD393.inl','Private/WayfarerPackageAudit.cpp','Public/WayfarerPracticePresentation.h','Private/WayfarerPracticePresentation.cpp'):
  dest=E/'backup'/n
  if not dest.exists():dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(module/n,dest)
 sys.path.insert(0,str(LAB/'Tools/Playable273'));from package import guard
 players=guard.player_activity(guard.processes());g=guard.GpuLoad()
 try:time.sleep(1);gpu=g.sample()
 finally:g.close()
 write(E/'gpu-gate.json',dict(players=players,gpu=gpu,graphicsStarted=False))
 print(json.dumps(dict(files=len(rows)+1,sha=sha(P/'SHA256SUMS.txt'),players=players,gpu=gpu['externalBusyPercent']),ensure_ascii=False))
if __name__=='__main__':receive()
