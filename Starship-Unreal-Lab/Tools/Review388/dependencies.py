from pathlib import Path
import hashlib,json
L=Path(__file__).resolve().parents[2];P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-p0'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(P/'SHA256SUMS.txt')=='26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462'
rows=[]
for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
 if not line.strip():continue
 h,n=line.split(maxsplit=1);n=n.lstrip('* ');assert sha(P/n)==h,n;rows.append(n)
d=dict(passed=True,p0Unchanged=True,manifestSHA=sha(P/'SHA256SUMS.txt'),checkedFiles=len(rows))
(L/'Automation/Evidence/Review388/dependencies.json').write_text(json.dumps(d,indent=2),'utf8');print(d)
