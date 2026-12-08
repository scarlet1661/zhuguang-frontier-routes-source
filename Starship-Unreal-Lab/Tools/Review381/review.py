"""Frozen C-prime receipt. Author checker only runs against a small external copy."""
import hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent
PKG=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-OPT-02-model-detail-v1/candidate-p1'
OUT=LAB/'Automation/Evidence/Review381'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,obj):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),'utf8')
def verify():
 assert sha(PKG/'SHA256SUMS.txt')=='41a0ca8864305af4a140036d5340cc1f3a0a0b8020652e91c2ae1d34c225765b'
 entries={n:h for h,n in (x.split('  ',1) for x in (PKG/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines())}
 assert set(entries)|{'SHA256SUMS.txt'}=={p.relative_to(PKG).as_posix() for p in PKG.rglob('*') if p.is_file()}
 assert all(sha(PKG/n)==h for n,h in entries.items())
 write(OUT/'frozen.json',dict(package=str(PKG),sha256=sha(PKG/'SHA256SUMS.txt'),files=entries,userSelectedSection='C-prime',productionReplacement=False))
 work=OUT/'checker-copy';assert not work.exists();work.mkdir(parents=True)
 for n in ['source/c1_check.py','source/fbx_raw.py','data/candidate-geometry.json','fbx/batch_010_part_01838.fbx','logs/pivot/part_01838_original_reexport.fbx']:
  dest=work/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(PKG/n,dest)
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
 with (OUT/'cpu-check.log').open('wb') as log:
  r=subprocess.run([sys.executable,'-B','-X','utf8',str(work/'source/c1_check.py'),str(ROOT),str(work)],env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS,timeout=240)
 assert r.returncode==0
 result=json.loads((work/'data/checks.json').read_bytes());assert result['pass']
 write(OUT/'cpu.json',result)
 assert all(sha(PKG/n)==h for n,h in entries.items())
 print('Frozen C-prime geometry checker passed; native and graphics pending')
if __name__=='__main__':verify()
