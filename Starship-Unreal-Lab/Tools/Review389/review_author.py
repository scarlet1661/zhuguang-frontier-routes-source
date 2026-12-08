"""Verify the frozen MAIN388 record, source image identities and reproduced measurements."""
import hashlib,json,sqlite3
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Review389'
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-main388'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
package=read(E/'package.json');assert package['passed']
assert sha(P/'SHA256SUMS.txt')==package['manifestSHA']
assert all(sha(P/n)==h for n,h in package['files'].items())
inputs=read(P/'inputs.json');index=ROOT/inputs['review387']['index']
assert sha(index)==inputs['review387']['sha256']
frames=read(index)['images'];assert len(frames)==36
assert all(sha(Path(f['path']))==f['sha256'] for f in frames)
flow=read(P/'data/flow388.json')
for tier in flow['frames'].values():
    for f in tier.values():assert sha(ROOT/f['path'])==f['sha256']
for name,digest in inputs['frozenUnchanged'].items():
    q=P.parent/name
    assert sha(q/'SHA256SUMS.txt')==digest
    for line in (q/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        if line.strip():
            h,n=line.split(maxsplit=1);assert sha(q/n.lstrip('* '))==h
author=read(P/'data/occlusion387.json');rerun=read(E/'author-rerun/occlusion387.json')
assert author==rerun and rerun['passed']
for h in ('720','1080'):
    t=rerun['tiers'][h];assert t['check']['comparisons']==1342 and not t['check']['overlaps']
    near=[r['lamp'] for r in t['lamps'] if r['file']=='hud-near.png'];assert set(near)=={'left','right','top'}
    arrived=[r['lamp'] for r in t['lamps'] if r['file']=='hud-arrived.png'];assert set(arrived)=={'left','right'}
receipt=dict(task='MAIN389',authorRecordAccepted=True,packageSHA=package['manifestSHA'],sourceImagesVerified=36,
    reproducedOcclusion=True,comparisonsPerResolution=1342,overlaps=0,authorBlockingRepairs=[],
    finding=dict(id='F388-01',accepted=True,owner='engineering',scope='All practice buttons only; ordinary workbench retains keyboard focus'),
    clarification='Record timing predates verified editor MAIN388 installation; desktop remains MAIN387. No author repackage required.',
    limits=['Existing MAIN387 originals only; not a new MAIN389 GPU acceptance.','Source finding independently confirmed; full cancelled-click input route awaits ordinary Shipping acceptance.'],
    personalSaveAccessed=False,frozenPackagesModified=False)
write(E/'author-review.json',receipt)
# Retire only two known, unstarted MAIN388 release jobs. Completed evidence stays intact.
db=sqlite3.connect(LAB/'Automation/workflow-gpu.sqlite',isolation_level=None);db.row_factory=sqlite3.Row
db.execute('begin immediate')
try:
    rows=[dict(x) for x in db.execute('select * from jobs where id in (134,135)')]
    assert len(rows)==2 and {x['lane'] for x in rows}=={'flight388/1080','freight388/1080'}
    assert all(x['version']==388 and x['status'] in ('pending','superseded') for x in rows)
    db.execute("update jobs set status='superseded',note='F388-01: replace with MAIN389 focus-safe candidate; old verified evidence preserved' where id in (134,135) and status='pending'")
    db.commit()
except BaseException:db.rollback();raise
finally:db.close()
write(E/'superseded-release-jobs.json',dict(prior=rows,reason='F388-01 focus correction',replacedByVersion=389))
print(json.dumps(dict(recordAccepted=True,imagesVerified=36,overlaps=0,authorRepairs=[])))
