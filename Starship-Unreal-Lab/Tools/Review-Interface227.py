"""Fixed B3 frozen package verification. Writes only MAIN227 evidence."""
from pathlib import Path
import sys,json,hashlib,subprocess,os
L=Path(__file__).resolve().parents[1];G=L.parent
A=G/'Starship-Interior/artifacts/gameplay-art/ART-UI-01-interface-rebuild-v1/staging-b3'
O=L/'Automation/Evidence/Interface227-20261029';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text('utf-8-sig'))
expected='c6a60199ac1c42c66057c44928ecf1905c023ca3a0399b13f4dfea10d11bc952'
assert sha(A/'SHA256SUMS.txt')==expected
entries=[]
for line in (A/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
 h,r=line.split(None,1);r=r.lstrip('*');p=(A/r).resolve();assert p.is_relative_to(A.resolve()) and sha(p)==h,(r,h)
 entries.append(dict(path=r,sha256=h))
assert len(entries)==83 and {p.relative_to(A).as_posix() for p in A.rglob('*') if p.is_file()}=={x['path'] for x in entries}|{'SHA256SUMS.txt'}
old=G/'Starship-Interior/artifacts/freight-art-v132';dry=old/'work/precision-main161/signs'
args=[A/'data/signs-b3.json',A/'fbx',dry/'fbx',A/'data/checks-scene.json',A/'data/fbx-verify.json',dry/'signs.json',old/'staging/signage/data/checks.json',A.parent/'staging-b2/copy/sign-copy-b2.json',A/'data/compare-vs-dry.json',O/'author-check.json']
cmd=[sys.executable,'-X','utf8','-B',str(A/'source/check_signs_b3.py'),*map(str,args)]
with (O/'author-check.log').open('wb') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,timeout=240)
assert r.returncode==0,(r.returncode,str(O/'author-check.log'))
assert all(sha(A/x['path'])==x['sha256'] for x in entries)
(O/'package-check.json').write_text(json.dumps(dict(task='MAIN227',passed=True,sha256sums=expected,entries=entries,sourceUnchanged=True,installed=False,gpuVerified=False),indent=2),'utf-8')
print(json.dumps(dict(passed=True,files=84,hashes=83,evidence=str(O))))
