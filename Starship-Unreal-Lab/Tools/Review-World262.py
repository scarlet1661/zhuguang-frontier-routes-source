"""Fixed read-only WORLD02 P0 receipt, author checks and evidence. CPU only."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
LAB=Path(__file__).resolve().parents[1]; ROOT=LAB.parent
KIT=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p0'
OUT=LAB/'Automation/Evidence/World262-20261031'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def snapshot():return {p.relative_to(KIT).as_posix():sha(p) for p in KIT.rglob('*') if p.is_file()}
def check():
    OUT.mkdir(exist_ok=True);before=snapshot();assert len(before)==66
    assert before['SHA256SUMS.txt'].startswith('689bfb9f')
    entries={line[66:]:line[:64].lower() for line in (KIT/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines() if line.strip()}
    assert set(entries)==set(before)-{'SHA256SUMS.txt'}
    assert all(before.get(k)==v for k,v in entries.items())
    write(OUT/'package-before.json',before)
    write(OUT/'independent-check.json',dict(passed=True,files=len(before),hashEntries=len(entries),sha256Sums=before['SHA256SUMS.txt'],cpuOnly=True))
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
    args=[sys.executable,'-X','utf8','-B',str(KIT/'source/w02_check.py'),str(KIT),str(ROOT),'--report',str(OUT/'author-check.json')]
    with (OUT/'author-check.stdout.log').open('w',encoding='utf-8') as log:
        r=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=360)
    after=snapshot();write(OUT/'package-after.json',after);assert before==after
    assert r.returncode==0,(r.returncode,str(OUT/'author-check.stdout.log'))
    report=json.loads((OUT/'author-check.json').read_text('utf-8-sig'));assert report['pass'] and report['passed']==report['total']==10
    print('WORLD262: 66 files intact; author CPU 10/10; no engine/GPU or frozen-file writes.',flush=True)
if __name__=='__main__':check()
