"""Keep failed startup-to-arrival probe; add diagnostics without relaxing it."""
import ast, hashlib, json, sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Hood588';O=E/'normal-r1'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
assert not O.exists()
for name in ('release.py','capture.py'):
 p=L/'Tools/Hood588'/name;s=p.read_text('utf8')
 for a,b in (('Hood588/normal','Hood588/normal-r1'),('Hood588/terminal','Hood588/terminal-r1'),("E / 'terminal'","E / 'terminal-r1'"),("E / 'normal'","E / 'normal-r1'"),("normal/client{h}","normal-r1/client{h}")):
  s=s.replace(a,b)
 ast.parse(s);backup=E/'observer-r1-before'/name;backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes());p.write_bytes(s.encode())
p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
a='        normal_roots = {';assert s.count(a)==1
s=s.replace(a,a+'\n            (LAB/"Automation/Evidence/Hood588/normal-r1").resolve(): (588,"Hood588"),',1)
a="        if normal_version==577 and Path(normal).name=='normal-r10':";assert s.count(a)==1
s=s.replace(a,"        if normal_version==588 and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'\n"+a,1)
ast.parse(s);b=E/'observer-r1-before/Session370-capture.py';b.write_bytes(p.read_bytes());p.write_bytes(s.encode())
old=read(E/'normal/acceptance-plan.json')
paths=sorted(set(old['paths']+['Tools/Hood588/prepare_pair_scope.py']))
q=plan.create(paths,task='MAIN588',publish=True,**old['options'],baseline=old['baseline']['path'],scope_review=old['scopeReview']+' Observer r1: only record startup-to-arrival binding differences; original baseline and failure assertion retained. Failed original run remains under normal and terminal.')
assert not q['fullRegression']
write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',read(E/'normal/capture-plan.json'))
for name in ('workflow-tests.json','audit-negative.json','cpu.json'):
 d=read(E/'normal'/name)
 if 'inputHashes' in d:d['inputHashes']=q['inputs']
 if 'sourceHashes' in d:d['sourceHashes']=q['sourceHashes']
 write(O/name,d)
write(E/'observer-scope-correction.json',dict(failedReceipt=str(E/'terminal/shipping/720/phase-108.json'),reason='Only record startup-to-arrival differences; do not modify baseline or failure assertion.',runtimeAssetChange=False))
print(q['requiredChecks'])
