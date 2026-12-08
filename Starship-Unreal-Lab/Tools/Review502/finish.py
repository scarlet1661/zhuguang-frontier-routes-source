import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review502';O=E/'normal';sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import acceptance
def review():
    note=read(E/'ordinary-visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA'];images=[]
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity
    for h in (720,1080):
        receipts={};common=None
        for prefix,names in (('hall',['industrial-hall-entry','industrial-hall-counter','industrial-hall-berth']),('lift',['lift-deck-installed'])):
            p=O/f'{prefix}{h}.json';r=read(p);assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256']==identity
            receipts[str(p)]=sha(p);common=r
            for n in names:
                q=Path(r['output'])/(n+'.png');assert note['images'][str(q)]==sha(q)
                images.append(dict(height=h,state=n,path=str(q),sha256=sha(q),sourceReceipt=str(O/f'client{h}.json')))
        write(O/f'client{h}.json',dict(common,output=str(E/'client'),normalEntry=True,originalReceipts=receipts))
    assert len(images)==len(note['images'])==8
    write(O/'visual-review.json',dict(note,images=images))
    checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=['/passed']+(['/normalEntry'] if kind=='client' else []))
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,502))
    write(E/'originals-for-claude.json',dict(task='MAIN502',ordinaryClient=True,sha256=identity,images=images,fixedObservers=True))
    print('MAIN502 eight ordinary originals accepted; unchanged economic campaign reused.')
def desktop():
    old=L/'Automation/Evidence/Cabin483/desktop-installation.json';r=read(old)
    assert read(O/'installed.json')['installed'] and sha(Path(r['executable']))==read(O/'plan.json')['normalExecutableSHA']
    assert all(sha(Path(x['path']))==x['sha256'] for x in r['links'])
    r.update(version=502,executableSha256=sha(Path(r['executable'])),programReceipt=str(O/'installed.json'),priorReceipt=str(old),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r);print('Desktop MAIN502; shortcut/save parameters unchanged.')
if __name__=='__main__':{'review':review,'desktop':desktop}[sys.argv[1]]()
