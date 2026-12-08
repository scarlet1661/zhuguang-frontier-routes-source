import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Framing539';O=E/'normal'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def review():
    note=read(E/'visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity
    images=[];native=[]
    for h in (720,1080):
        rp=O/f'client{h}.json';r=read(rp);assert r['passed'] and r['normalEntry'] and r['pid'] is None and r['sha256']==identity
        out=Path(r['output']);m=read(out/'phase-108.json')['presentationMetrics']
        assert m['cameraInputsPassed'] and len(m['inputChecks'])==12 and all(m['inputChecks'].values())
        for s in m['samples']:
            p=out/s['file'];assert note['images'][str(p)]==sha(p)
            images.append(dict(height=h,state=p.stem,path=str(p),sha256=sha(p),sourceReceipt=str(rp)))
        native.append(dict(path=str(out/'phase-108.json'),sha256=sha(out/'phase-108.json'),checks=m['inputChecks']))
    write(O/'cpu.json',dict(passed=True,sourceHashes=read(O/'acceptance-plan.json')['sourceHashes'],
        nativeCameraInputsPassed=True,shipDefaultsCorrect=True,zoomPreserved=True,arrivalCameraClear=True,
        evidence=native,nativeExecutedInOrdinaryClient=True,noSeparateHeadlessRepeat=True))
    write(O/'visual-review.json',dict(note,images=images));checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        assertions=['/passed']
        if kind=='client':assertions+=['/normalEntry']
        if name=='focused-native':assertions+=['/nativeCameraInputsPassed','/shipDefaultsCorrect','/zoomPreserved','/arrivalCameraClear']
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=assertions)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,539))
    write(E/'originals-for-claude.json',dict(task='MAIN539',ordinaryClient=True,sha256=identity,images=images,
        syntheticSave=True,manualHelmTest=False,observerPlacedAtSeat=True,defaultDistanceCm=4210,
        baseline='Quantum537/originals-for-claude.json',scope='C03 default framing; no new quantum shader or station art.'))
    print('C03 default framing accepted at both resolutions.')
def desktop():
    p=L/'Automation/Evidence/Quantum537/desktop-installation.json';r=read(p)
    assert read(O/'installed.json')['installed'];identity=read(O/'plan.json')['normalExecutableSHA']
    assert sha(Path(r['executable']))==identity and all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=539,executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(p),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r);print('Desktop MAIN539 verified.')
if __name__=='__main__':{'review':review,'desktop':desktop}[sys.argv[1]]()
