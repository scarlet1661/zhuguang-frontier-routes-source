import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Route555';O=E/'normal'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow import acceptance
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def contains(poly,pt):
    crosses=[(b[0]-a[0])*(pt[1]-a[1])-(b[1]-a[1])*(pt[0]-a[0]) for a,b in zip(poly,poly[1:]+poly[:1])]
    return all(x>=0 for x in crosses) or all(x<=0 for x in crosses)
def review():
    note=read(E/'visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA'];q=read(O/'acceptance-plan.json')
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity
    images=[];projection=[];timings={}
    for h in (720,1080):
        rp=O/f'client{h}.json';r=read(rp);assert r['passed'] and r['normalEntry'] and r['pid'] is None and r['sha256']==identity
        out=Path(r['output']);p=read(out/'phase-108.json')['presentationMetrics'];assert p['arrived'] and p['naturalTime']
        old=read(L/f'Automation/Evidence/Route551/terminal/shipping/{h}/phase-108.json')['presentationMetrics']
        assert any(ref['centerErrorCm']>1000 for f in old['nativeProjectionFrames'] for ref in f['references']), 'baseline must reproduce the old lag'
        for f in p['nativeProjectionFrames']:
            for ref in f['references']:
                assert ref['centerErrorCm']<.01
                poly=[c['pixel'] for c in ref['corners']];w=f['width'];height=f['height']
                assert all(contains(poly,v) for v in ([0,0],[w,0],[w,height],[0,height]))
                projection.append(dict(height=h,file=f['file'],centerErrorCm=ref['centerErrorCm'],viewportCovered=True))
        for s in p['samples']:
            img=out/s['file'];assert note['images'][str(img)]==sha(img)
            images.append(dict(height=h,state=img.stem,path=str(img),sha256=sha(img),sourceReceipt=str(rp)))
        timings[str(h)]=dict(before=old['frameTimes'],after=p['frameTimes'],kind='wall time between observer callbacks, not GPU time or uncapped FPS benchmark')
    native=read(L/'Automation/Evidence/Route553/native/reload.json');assert native['temporalResponsiveness']==1 and native['depthTest'] and native['privateOnly']
    write(E/'projection-verification.json',dict(passed=True,baselineReproducesFailure=True,frames=projection))
    write(E/'frame-times.json',timings)
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeMaterial=str(L/'Automation/Evidence/Route553/native/reload.json'),projectionVerification=str(E/'projection-verification.json'),baselineRejectsOldBehaviour=True,ordinaryVoyageCompleted=True))
    write(O/'visual-review.json',dict(note,images=images));checks={}
    for name,kind in q['requiredChecks'].items():
        path=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        checks[name]=dict(receipt=str(path),sha256=sha(path),assertions=['/passed']+(['/normalEntry'] if kind=='client' else []))
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,555))
    write(E/'originals-for-claude.json',dict(task='MAIN555',ordinaryClient=True,sha256=identity,images=images,syntheticSave=True,scope='Natural-time haven-to-meadow C03 voyage, current camera projection and instrument digits; no manual OS input or player save.'))
    print('Same-frame background coverage and ordinary voyage accepted in both resolutions.')
def desktop():
    prev=L/'Automation/Evidence/Identity550/desktop-installation.json';r=read(prev);assert read(O/'installed.json')['installed'];identity=read(O/'plan.json')['normalExecutableSHA']
    assert sha(Path(r['executable']))==identity and all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=555,executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(prev),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False);write(E/'desktop-installation.json',r)
    print('Desktop MAIN555 verified.')
if __name__=='__main__':{'review':review,'desktop':desktop}[sys.argv[1]]()
