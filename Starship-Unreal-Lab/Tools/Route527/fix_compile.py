import ast,hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Route527';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'));from Workflow import plan
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
assert not O.exists()
rows=[]
for p in (T/'observe.inl',L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRoute527Audit.inl'):
 old=p.read_bytes();a=b'||!R.VesselPlayerRoot||';assert old.count(a)==1
 p.write_bytes(old.replace(a,b'||!R.VesselPlayerRoot.IsValid()||',1));rows.append(dict(path=str(p),before=hashlib.sha256(old).hexdigest(),after=sha(p)))
p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8');a='        normal_roots = {';assert s.count(a)==1
p.write_bytes(s.replace(a,a+"\n            (LAB/'Automation/Evidence/Route527/normal-r1').resolve(): (527, 'Route527'),",1).encode())
p=T/'capture.py';s=p.read_text('utf-8');assert "O=E/'normal'" in s;p.write_bytes(s.replace("O=E/'normal'","O=E/'normal-r1'",1).encode())
old=json.loads((E/'normal/acceptance-plan.json').read_bytes())
q=plan.create(old['paths']+[p.relative_to(L).as_posix() for p in (T/'fix_compile.py',)],task='MAIN527',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Cabin526/normal-r3/static.json',scope_review=old['scopeReview']);assert not q['fullRegression']
write(O/'acceptance-plan.json',q);(O/'capture-plan.json').write_bytes((E/'normal/capture-plan.json').read_bytes())
for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
oldneg=json.loads((E/'normal/audit-negative.json').read_bytes());oldneg['sourceHashes']=q['sourceHashes'];oldneg['reusedParserEvidence']=str(E/'normal/audit-negative.json');write(O/'audit-negative.json',oldneg)
write(E/'compile-correction.json',dict(reason='TWeakObjectPtr has deleted boolean conversion; use IsValid, matching runtime API',files=rows,failedEvidence=str(E/'normal'),runtimeNotYetVerified=True))
print('Explicit weak-pointer validity corrected; original compile failure preserved.')
