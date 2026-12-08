"""MAIN185: immutable source receipts and CPU-only r6 failure probes; no engine."""
from pathlib import Path
import ast,ctypes,datetime,hashlib,json,os,shutil,subprocess,sys,uuid
LAB=Path(__file__).resolve().parents[1]; ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
E=LAB/'Automation/Evidence/TransitR3-20261026'
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    assert not ctypes.windll.shell32.IsUserAnAdmin();ctypes.windll.kernel32.SetErrorMode(0x8003)
    latest='--tool-fix' in sys.argv
    E.mkdir(exist_ok=True,parents=True);run=E/(('tool-fix-' if latest else 'tool-')+uuid.uuid4().hex[:8]);run.mkdir()
    root=ART/'ART-GP-006D-qinghe-terrain-material';r6=root/('staging-r5-tool-fix' if latest else 'staging-r6');transit=ART/'ART-FUT-TRANSIT-01-concept-r3/staging'
    packs=[(r6,'8eceeafda552a3e51857c52c27289e9a502a16fbae1ae0541994868d47609e6e' if latest else 'f55f62fd54c4bdad8332b7ae1ec30180b058f4e056540a635725cec7282e78fa'),(transit,'2b62033beb7dfbe4a52c98fc6913affd29efa91fa6e119658dc261df3e9a96ae')]
    packs +=[(root/d['staging'],d['sha256sumsSha256']) for d in read(root/'staging-r6/manifest.json')['dependsOn']]
    if latest:packs.append((root/'staging-r6','f55f62fd54c4bdad8332b7ae1ec30180b058f4e056540a635725cec7282e78fa'))
    packs +=[(ART.parent.parent/d['deliveryDir'],d['sha256sumsSha256']) for d in read(transit/'manifest.json')['dependencies']['frozenDeliveries (re-verified file by file, unchanged)'].values()]
    checks=[];before={}
    for p,h in dict(packs).items():
        listed={line.split(None,1)[1].lstrip('*'):line.split(None,1)[0] for line in (p/'SHA256SUMS.txt').read_text().splitlines()}
        actual={f.relative_to(p).as_posix() for f in p.rglob('*') if f.is_file()}
        ok=sha(p/'SHA256SUMS.txt')==h and actual==set(listed)|{'SHA256SUMS.txt'}
        for rel,expected in listed.items():
            f=(p/rel).resolve();assert f.is_relative_to(p.resolve());v=sha(f);before[str(f)]=v;ok &= v==expected
        before[str(p/'SHA256SUMS.txt')]=sha(p/'SHA256SUMS.txt')
        checks.append(dict(package=str(p),passed=bool(ok),entries=len(listed),sha=sha(p/'SHA256SUMS.txt')))
    assert all(c['passed'] for c in checks)
    scripts=run/'scripts';shutil.copytree(r6/'source/scripts',scripts)
    old=E.parent/'QingheR5-20261026/source-review.json';wrapper=run/'no_window.py'
    shutil.copy2(Path(read(old)['run'])/'no_window.py',wrapper)
    # Every interpreter inherits this tiny policy hook, including the author's nested harness.
    policy=run/'policy';policy.mkdir();(policy/'sitecustomize.py').write_text('import ctypes,subprocess\nctypes.windll.kernel32.SetErrorMode(0x8003)\nP=subprocess.Popen\ndef launch(*a,**k):\n k["creationflags"]=k.get("creationflags",0)|subprocess.CREATE_NO_WINDOW\n k["shell"]=False\n return P(*a,**k)\nsubprocess.Popen=launch\n',encoding='utf-8')
    env=dict(os.environ,PYTHONPATH=str(policy),PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    def execute(args,label):
        with (run/(label+'.log')).open('wb') as f:
            p=subprocess.Popen([sys.executable,'-B']+list(map(str,args)),stdout=f,stderr=subprocess.STDOUT,cwd=run,env=env,creationflags=subprocess.CREATE_NO_WINDOW,shell=False)
            try:return p.wait(timeout=120)
            except BaseException:p.kill();p.wait();raise
    author_source=None
    if '--reuse-author-case' in sys.argv:
        name=sys.argv[sys.argv.index('--reuse-author-case')+1];assert name.startswith('tool-fix-') and '/' not in name and '\\' not in name
        author_source=E/name;assert sha(author_source/'scripts/run_textures_sequential.py')==sha(scripts/'run_textures_sequential.py')
        shutil.copy2(author_source/'author-result.json',run/'author-result.json');code=0
    else:code=execute([scripts/'test_batch_failstop.py',run/'author-cases',run/'author-result.json'],'author-cases')
    authored=read(run/'author-result.json');assert code==0
    fake=scripts/'probe.py';fake.write_text('''import argparse,json,pathlib,sys
p=argparse.ArgumentParser();p.add_argument('--case');p.add_argument('--out');p.add_argument('--stats');p.add_argument('--cap-gb');a=p.parse_args()
pathlib.Path(a.out,a.case+'.started').write_text('started')
if a.case=='raw-status':
 import ctypes
 ctypes.windll.kernel32.ExitProcess(0xC0000005) # synthetic raw exit status, no invalid memory operation
if a.case=='missing':sys.exit(0)
d={'memory':{'capApplied':True,'processPeak':{'peakCommitMB':1.0,'peakWorkingSetMB':1.0}}}
if a.case=='empty-peak':d['memory']['processPeak']={}
if a.case=='bad-peak':d['memory']['processPeak']={'peakCommitMB':'unknown'}
if a.case=='cap-false':d['memory']['capApplied']=False
if a.case=='broken':pathlib.Path(a.stats).write_text('{broken')
else:pathlib.Path(a.stats).write_text(json.dumps(d))
''',encoding='utf-8')
    probes=[]
    cases=[('missing',4),('cap-false',4),('broken',4),('empty-peak',4),('bad-peak',4),('out-is-file',5),('prepare-error',6)]
    if latest:cases.append(('raw-status',1))
    for name,expect_code in cases:
        c=run/name;c.mkdir();out=c/'out';record=c/'record.json'
        steps=[dict(name=n,script='probe.py',args=['--case',n],capGB=1,expect=[]) for n in ('ok',name,'later')]
        if name=='prepare-error':steps[1]['env']=1
        if name=='out-is-file':out.write_text('keep')
        write(c/'plan.json',dict(steps=steps));rc=execute([scripts/'run_textures_sequential.py','--plan',c/'plan.json','--out',out,'--record',record],name)
        r=read(record) if record.exists() else {};ss=r.get('steps',[])
        ok=rc==expect_code and r.get('driverExitCode',r.get('exitCode'))==expect_code and len(ss)==3 and ss[-1].get('state')=='notStarted' and ss[-1].get('pid') is None
        if name=='prepare-error':ok &= ss[0].get('state')=='done' and ss[1].get('state')=='failed'
        probes.append(dict(case=name,expected=expect_code,actual=rc,passed=bool(ok),recordWritten=record.exists(),steps=[{k:s.get(k) for k in ('index','name','state','exitCode','childExitCode','pid')} for s in ss],record=str(record)))
    flags=[]
    for f in ('run_textures_sequential.py','test_batch_failstop.py'):
        tree=ast.parse((scripts/f).read_text(encoding='utf-8'))
        for n in ast.walk(tree):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess' and n.func.attr in ('Popen','run'):
                flags.append(dict(file=f,line=n.lineno,keywords=[k.arg for k in n.keywords]))
    res=dict(task='MAIN185',run=str(run),receipts=checks,authorCases=authored,extraCases=probes,launchCalls=flags,sourceUnchanged=all(sha(Path(f))==h for f,h in before.items()),safety='test policy forces CREATE_NO_WINDOW/shell=False/error-dialog suppression in every Python process; delivered source launch calls reviewed separately',gpuUsed=False,engineStarted=False)
    res['delivery']=r6.name
    res['authorEvidenceSource']=str(author_source) if author_source else str(run)
    write(run/'review.json',res);write(E/('tool-fix-review.json' if latest else 'tool-review.json'),res)
    print(json.dumps(dict(run=str(run),receiptsPassed=all(c['passed'] for c in checks),authorCasesPassed=authored['passed'],extraCases=probes,launchCalls=flags,sourceUnchanged=res['sourceUnchanged']),ensure_ascii=False))
if __name__=='__main__':main()
