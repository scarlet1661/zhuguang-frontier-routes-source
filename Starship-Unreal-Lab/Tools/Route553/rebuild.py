import ast,sys
from pathlib import Path
from prepare import L,E,R,read,write,sha
sys.path.insert(0,str(L/'Tools'));from Workflow import plan,shared_markdown as md
O=E/'normal-r1';assert not O.exists()
p=R/'WayfarerRoute551Audit.inl';s=p.read_text('utf8');a=s.index('   for(auto* W:Widgets)');b=s.index('\n  Route551Frames.Add',a)
t=s[a:b].replace('auto* W:Widgets','auto* Widget:Widgets').replace('W->','Widget->');assert t!=s[a:b]
p.write_bytes(md.crlf(s[:a]+t+s[b:]))
p=L/'Tools/Route553/capture.py';s=p.read_text('utf8');assert "O=E/'normal'" in s;p.write_bytes(s.replace("O=E/'normal'","O=E/'normal-r1'").encode())
p=L/'Tools/Session370/capture.py';s=p.read_text('utf8');a="            (LAB/'Automation/Evidence/Route553/normal').resolve(): (553, 'Route553'),"
assert s.count(a)==1;p.write_bytes(s.replace(a,a+"\n            (LAB/'Automation/Evidence/Route553/normal-r1').resolve(): (553, 'Route553'),").encode())
old=read(E/'normal/acceptance-plan.json');names=sorted(set(old['inputs'])|{'Tools/Route553/rebuild.py'})
q=plan.create(names,task='MAIN553',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Route552/normal/static.json',scope_review=old['scopeReview'] if 'scopeReview' in old else 'Same MAIN553 scope: private widget TemporalResponsiveness, one raw texture observer, unchanged tested background. Rename observer pointer to avoid shadowing viewport width. Initial compiler failure retained, no new game behaviour.')
write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',read(E/'normal/capture-plan.json'))
for n in names:
    if n.endswith('.py'):ast.parse((L/n).read_bytes())
write(O/'workflow-tests.json',dict(passed=True,syntax=True,inputHashes=q['inputs']))
from Session370 import capture as c
assert not c.accepted(L/'Automation/Evidence/Route552/terminal/shipping/720','old-shader',720)
write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],oldMaterialClientRejected=True))
write(E/'compiler-correction.json',dict(reason='C4456 observer Widget pointer shadowed viewport width W; renamed pointer only',originalLog=str(E/'normal/cook-125425.log'),productionChanged=False))
print(q['requiredChecks'])
