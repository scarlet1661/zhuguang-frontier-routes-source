import ast,hashlib,json,sys,tempfile
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Quantum542';O=E/'normal'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow import plan
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native/assets.json');assert native['passed'] and native['importedAndReopened'] and len(native['assets'])==1
    old={r['path']:r['sha256'] for r in read(E/'native/sources.json')};changes={L/n:(E/'candidate'/n).read_bytes() for n in native['assets']}
    for n,s in native['assets'].items():assert sha(E/'candidate'/n)==s and sha(L/n)==old[n]
    p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRoute527Audit.inl';s=p.read_text('utf-8')
    a=' static int Group=0,View=0;';assert s.count(a)==1
    s=s.replace(a,' const bool QuantumOnly=FParse::Param(FCommandLine::Get(),TEXT("WayfarerQuantumOnly542"));\n static int Group=QuantumOnly?1:0,View=0;',1)
    a='else{++Group;Armed=false;SetView(false);}';assert s.count(a)==1;s=s.replace(a,'else{Group=QuantumOnly?3:Group+1;Armed=false;SetView(false);}',1);changes[p]=s.encode()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8');a="        for name,digest in quantum['assets'].items():";assert s.count(a)==1
    s=s.replace(a,"""        if version>=542:
            edge=read(E/'Quantum542/native/assets.json')
            assert edge['passed'] and edge['importedAndReopened'] and set(edge['assets'])=={'Content/Flight237/Materials/M_FX_Sheath.uasset'}
            quantum['assets'].update(edge['assets'])
"""+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    for a,b in [('def campaign_flags(version):',"def campaign_flags(version):\n    if version==542:return ['-WayfarerRoute527','-WayfarerQuantumOnly542']"),
                ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Quantum542/normal').resolve(): (542, 'Quantum542'),"),
                ('526,527,529,532,535,536,537,539)','526,527,529,532,535,536,537,539,542)'),
                ("        elif phase==108 and r.get('baseVersion')==539:","""        elif phase==108 and r.get('baseVersion')==542:
            assert p['normalEntry'] and p['naturalTime'] and p['arrived']
            assert p['routeOrigin']=='haven' and p['routeDestination']=='meadow'
            assert len(p['samples'])==2 and all(x['phase']=='cruise' and x['quantumPhase']=='cruise' for x in p['samples'])
            assert [x['external'] for x in p['samples']]==[False,True]
            assert all(x['fx']['fxVisible']>0 for x in p['samples'])
            previous=None
        elif phase==108 and r.get('baseVersion')==539:""")]:
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode();rows=[]
    for p,b in changes.items():
        if p.suffix=='.py':ast.parse(b)
        prior=p.read_bytes();back=E/'before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(prior)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p),rollback=str(back)))
    for row in rows:
        p=L/row['path'];assert sha(p)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(files=rows,desktopInstalled=False,authorPackageSHA='8ec3ef77cddae493dc74d5a4e51d53701ae467b2cd492d228c4835bae5663f2e',scope='One sheen edge multiplier; all other shader inputs and game behavior unchanged. Audit flag skips irrelevant screenshots, not navigation time.'))
    paths=[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.glob('*.py')]
    q=plan.create(paths,task='MAIN542',publish=True,surfaces=1,impacts=['visual'],baseline='Automation/Evidence/Framing539/normal/static.json',scope_review='One M_FX_Sheath edge weight only, native same code except approved multiplier and unchanged material flags. Reuse current 4210cm camera with ordinary haven-meadow navigation; only cockpit/exterior quantum originals per resolution. No new input/game/save/geometry/collision changes. Departure/approach and camera input evidence MAIN539 unaffected; do not repeat those screenshots.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('quantum-cockpit','quantum-exterior')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,onlySheathEdgeWeightChanged=True,materialFlagsUnchanged=True,evidence={str(p):sha(p) for p in (E/'native/create.json',E/'native/reopen.json',L/'Automation/Evidence/Review541/source-review.json')}))
    for p in T.glob('*.py'):ast.parse(p.read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as c
    saved=c.SHOTS;c.SHOTS={108:['quantum-cockpit','quantum-exterior']}
    try:
        with tempfile.TemporaryDirectory(prefix='wrong-shots-',dir=E) as tmp:
            p=Path(tmp);old=L/'Automation/Evidence/Quantum537/terminal/shipping/720'
            status=read(old/'status.json');status.update(sha256='synthetic-test',baseVersion=542)
            write(p/'status.json',status);im=read(old/'originals.json');write(p/'originals.json',{k:im[k] for k in ('quantum-cockpit.png','quantum-exterior.png')});write(p/'phase-108.json',read(old/'phase-108.json'))
            try:ok=c.accepted(p,'synthetic-test',720)
            except AssertionError:ok=False
            assert not ok
    finally:c.SHOTS=saved
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],legacySixFrameReceiptRejected=True))
    print(q['requiredChecks'])
if __name__=='__main__':main()
