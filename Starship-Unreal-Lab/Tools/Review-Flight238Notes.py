"""Fixed CPU/read-only E237-01 review; preserve the author's failed reference check."""
from pathlib import Path
import hashlib,json,subprocess,sys
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-01-flight-visuals-v1/staging-p1-notes'
O=LAB/'Automation/Evidence/RobotRuntime238-20261030'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def snap():return {p.relative_to(P).as_posix():sha(p) for p in P.rglob('*') if p.is_file()}
def save(name,v):(O/name).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
before=snap()
assert before['SHA256SUMS.txt']=='f485fe9dd9537a746d2fc859ed66409327a7bf89d8172e725994e18a60d531a3'
entries={s[66:]:s[:64].lower() for s in (P/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines() if s.strip()}
assert len(before)==15 and len(entries)==14 and set(entries)|{'SHA256SUMS.txt'}==set(before)
assert all(before[k]==v for k,v in entries.items())
report=O/'flight-notes-author-check.json'
r=subprocess.run([sys.executable,'-X','utf8','-B',str(P/'source/fl_notes_check.py'),str(P),str(ROOT),'--package','--report',str(report)],capture_output=True,text=True,encoding='utf-8',creationflags=subprocess.CREATE_NO_WINDOW)
(O/'flight-notes-author-check.log').write_text(r.stdout+r.stderr,encoding='utf-8')
d=json.loads(report.read_text(encoding='utf-8'));bad=[c for c in d['checks'] if not c['ok']]
assert r.returncode==1 and len(bad)==1 and bad[0]['check']=='referencesBySha',bad
rel='Starship-Unreal-Lab/Docs/ArtContracts/ART-FLIGHT-01-main237-review.json'
assert bad[0]['mismatches']==[rel]
refs=json.loads((P/'source/notes_reuse.json').read_text(encoding='utf-8'))['files']
archive=LAB/'Automation/Evidence/FlightVisuals237-20261030/review-native-before-integration.json'
expected=next(r['sha256'] for r in refs if r['path']==rel)
assert sha(archive)==expected=='620c9a0ca3fda47a996b903e14d843fb262ca894f2c08089d32ca1b27bb50265'
assert before==snap(),'Frozen package changed'
result=dict(task='MAIN238',decision='E237-01 accepted; no author blocker or repack',package=str(P),sha256sums=before['SHA256SUMS.txt'],files=15,hashEntries=14,
    authorCheck=dict(passed=8,total=9,failedCheck='referencesBySha',originalReport=str(report)),
    resolvedReference=dict(path=rel,expected=expected,archivedExactCopy=str(archive),currentSha=sha(ROOT/rel),reason='Codex finalized the mutable MAIN237 review after the notes were built; exact prior revision is retained'),
    review=['continuous clock uses Animate; one-shot clock uses AllowCues and FCursor independently','paused pose holds; failure/interior/load/view controls consume stale edges','only runtime/stateMapping/revision documentation changed; original 51-file art package intact','16 cross fixtures and negative mutations re-run; no GPU claim'],
    packageUnchanged=True,gpuRunThisReview=False,installedArtUnchanged=True,authorRework=[])
save('flight-notes-review.json',result)
print(json.dumps(result,ensure_ascii=False))
