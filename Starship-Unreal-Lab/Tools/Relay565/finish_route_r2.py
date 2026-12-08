"""Accept corrected ordinary route images and reuse unchanged material evidence."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Relay567';O=E/'normal-r2'
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def review():
    note=read(E/'route-observations-r2.json');identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity
    old=read(E/'normal-r1/static.json')['sourceHashes'];now=read(O/'static.json')['sourceHashes']
    changed=[k for k in set(old)|set(now) if old.get(k)!=now.get(k)]
    assert changed==['WayfarerRuntime/Private/WayfarerOuterRouteAudit.inl'],changed
    assert read(E/'normal-r1/acceptance-verified.json')['passed']
    for f,h in read(E/'visual-observations.json')['images'].items():assert sha(Path(f))==h
    images=[]
    for h in (720,1080):
        rp=O/f'client{h}.json';r=read(rp);assert r['passed'] and r['normalEntry'] and r['pid'] is None and r['sha256']==identity
        out=Path(r['output']);p=read(out/'phase-108.json')['presentationMetrics']
        assert p['passed'] and p['naturalTime'] and p['arrived'] and len(p['samples'])==6
        for s in p['samples']:
            assert s['shipInFrame'];f=out/s['file'];assert note['images'][str(f)]==sha(f)
            images.append(dict(height=h,state=f.stem,path=str(f),sha256=sha(f),sourceReceipt=str(rp)))
    write(O/'visual-review.json',dict(note,images=images))
    checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else
             'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=['/passed']+(['/normalEntry'] if kind=='client' else []))
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,567))
    write(E/'originals-route-for-claude.json',dict(task='MAIN567-r2',ordinaryClient=True,sha256=identity,images=images,
       syntheticSave=True,materialOriginals=str(E/'originals-for-claude.json'),materialOriginalsUnchanged=True,
       scope='Existing natural-time route with corrected audit camera. Earlier material comparisons retained with their original binary identity; only observer source differs.'))
    print('MAIN567 r2 actual route accepted; unchanged native/material evidence reused.')
def desktop():
    prev=L/'Automation/Evidence/Mine566/desktop-installation.json';r=read(prev)
    assert read(O/'installed.json')['installed'];identity=read(O/'plan.json')['normalExecutableSHA']
    assert sha(Path(r['executable']))==identity and all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=567,revision='r2',executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(prev),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r)
    print('Desktop MAIN567 r2 verified; both shortcut bytes and original save arguments retained.')
if __name__=='__main__':{'review':review,'desktop':desktop}[sys.argv[1]]()
