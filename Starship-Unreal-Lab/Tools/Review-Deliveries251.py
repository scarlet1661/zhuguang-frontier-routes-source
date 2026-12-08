"""MAIN251 fixed frozen deliveries: hash inventory, readonly author checks, GPU gate."""
from pathlib import Path
import sys,json,hashlib,subprocess,importlib.util,time,datetime
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1]; ROOT=LAB.parent
OUT=LAB/'Automation/Evidence/Deliveries251-20261030'
ART=ROOT/'Starship-Interior/artifacts/gameplay-art'
PACKAGES={
 'socket':(ART/'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix','9f2656a06ae12fe95a09dbf4232ce671651cac5808ba8a835bc3b5570a9675c4','k01p1_sockcheck.py'),
 'combat':(ART/'ART-COMBAT-01-visual-integration-v1/staging-p0','3520ed69eb60f09ba9f03fe32a4924c20c13240ec470bc275c425702fbd027c0','c01_check.py')}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf-8')
def read(p):return json.loads(p.read_text('utf-8-sig'))
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def snapshot(p):return {str(f.relative_to(p)).replace('\\','/'):sha(f) for f in p.rglob('*') if f.is_file()}
def main():
 OUT.mkdir(exist_ok=True);action=sys.argv[1:];assert action in (['packages'],['gate'],['after'])
 if action==['gate']:
  g=mod('guard251',LAB/'Tools/Verify-ShippingRuntime.py');r=dict(task='MAIN251',checkedAt=datetime.datetime.now().astimezone().isoformat(),state='checking',samples=[],gpuLaunched=False)
  meter=g.GpuLoad();low=None
  try:
   for i in range(25):
    procs=g.processes();players=g.player_activity(procs)
    if players:r.update(state='deferred-player-active',players=players);break
    if 'consent.exe' in procs.values():r['state']='deferred-authorization-active';break
    time.sleep(1);s=meter.sample();r['samples'].append(s);now=time.monotonic()
    if s['externalBusyPercent']<=15:
     if low is None:low=now
     if now-low>=20:r['state']='ready';break
    else:low=None
   if r['state']=='checking':r['state']='deferred-no-sustained-idle'
  finally:meter.close();write(OUT/'gpu-gate.json',r)
  print(json.dumps(r,ensure_ascii=False));return
 if action==['after']:
  r={k:snapshot(p)==read(OUT/(k+'-before.json')) for k,(p,h,s) in PACKAGES.items()};write(OUT/'packages-after.json',r);assert all(r.values());print(r);return
 results={}
 for key,(p,h,script) in PACKAGES.items():
  assert sha(p/'SHA256SUMS.txt')==h
  lines=(p/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines();listed={}
  for line in lines:
   if not line.strip():continue
   digest,name=line[:64],line[64:].strip().lstrip('*');f=(p/name).resolve();assert f.is_relative_to(p.resolve());assert sha(f)==digest,(key,name);listed[name.replace('\\','/')]=digest
  actual=snapshot(p);assert set(actual)==set(listed)|{'SHA256SUMS.txt'}
  before=OUT/(key+'-before.json')
  if before.exists():assert read(before)==actual
  else:write(before,actual)
  with (OUT/(key+'-author.stdout.log')).open('wb') as f:
   rc=subprocess.run([sys.executable,'-X','utf8','-B',str(p/'source'/script),str(p),str(ROOT),'--report',str(OUT/(key+'-author.json'))],stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW).returncode
  results[key]=dict(files=len(actual),entries=len(listed),sha256sums=h,authorExit=rc,unchanged=snapshot(p)==actual)
  assert results[key]['unchanged']
 write(OUT/'packages.json',results);print(json.dumps(results));assert all(x['authorExit']==0 for x in results.values())
if __name__=='__main__':main()
