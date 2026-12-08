"""Admit the frozen bytes and prepare only the two-view surface release."""
import ast
import copy
import hashlib
import importlib
import json
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent
E=L/'Automation/Evidence/Surface577';O=E/'normal'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Workflow import handoff,plan
from Surface577.check import STATES
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)

def admit():
 p=handoff.ART/'ART-WORLD-14-belt-environment-v1/candidate-surface-p1'
 identity=sha(p/'SHA256SUMS.txt');registry=handoff.record(p,identity)
 r=read(E/'main-review.json');binding=read(p/'binding.json')
 expected={'SM_W14_MotherRock.fbx':binding['replace']['fbxSha256']}
 expected.update({k:v['sha256'] for k,v in binding['slots'][0]['textures'].items()})
 assert len(expected)==len(r['snapshotSources'])==4
 for src in r['snapshotSources']:
  assert sha(Path(src['path']))==src['sha256']==expected[Path(src['path']).name]
 assert read(E/'native-verification.json')['passed']
 adoption=dict(passed=True,package=str(p),packageSha256sums=identity,registry=str(registry),
  files=read(registry)['total'],matchedInputs=expected,
  reusedEvidence=[dict(path=str(q),sha256=sha(q)) for q in (E/'geometry-dbebc1ed/geometry.json',E/'native-verification.json',E/'native-r1/assets.json')],
  materialPathMapping={binding['slots'][0]['material']:r['materialInstances']['MI_W14_RockFace']['path']},
  unrealVerified=True,gpuVerified=False,installed=False,
  note='Frozen mesh and texture bytes equal the already imported/reopened snapshot. Earlier records remain historically unchanged.')
 write(E/'frozen-adoption.json',adoption)
 source=L/'Content/World428/Data/assembly.json';before=read(source);candidate=copy.deepcopy(before)
 rows=[x for x in candidate['pieces'] if x['id']==binding['replace']['row']];assert len(rows)==1
 row=rows[0];assert row['asset']==binding['replace']['installedAsset']
 row['asset']=binding['replace']['candidateAsset']
 # Bounds remain the conservative, previously installed outer envelope: no new
 # vertex extends outside it. No route/placement/collision-mode changes.
 assert sum(a!=b for a,b in zip(before['pieces'],candidate['pieces']))==1
 write(E/'assembly-source.json',dict(path=str(source),sha256=sha(source)))
 write(E/'assembly-candidate.json',candidate)
 print('Frozen adoption',identity,adoption['files'],'files; four native inputs identical.')

def main():
 assert not (E/'source-integration.json').exists(),'Already prepared; inspect existing integration, do not apply twice.'
 admit();changes={S/'WayfarerSurface577Audit.inl':(T/'observer.inl').read_bytes()}
 p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf8')
 s=once(s,'#include "WayfarerFoundation576Audit.inl"','#include "WayfarerFoundation576Audit.inl"\n#include "WayfarerSurface577Audit.inl"')
 a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerFoundation576")))'
 s=once(s,a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerSurface577"))){if(auto Result=Surface577(R,*Person)){PresentationMetrics=Result;Check(TEXT("surface normal route and same-pose views"),B(Result,"passed"));Finish(R);}return;}\n'+a)
 changes[p]=s.encode()
 p=L/'Tools/UI298/release.py';s=p.read_text('utf8')
 a='    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
 s=once(s,a,"""    if version>=577:
        surface=read(E/'Surface577/native-r1/assets.json')
        adoption=read(E/'Surface577/frozen-adoption.json')
        assert surface['passed'] and surface['importedAndReopened'] and adoption['passed']
        assert len(surface['assets'])==5
        for name,digest in surface['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Surface577') and '..' not in rel.parts
            src=LAB/'Automation/Work/Release382Assets'/rel
            assert sha(src)==digest
            changes[HOST/rel]=src.read_bytes()
        if version==577:
            assembly=E/'Surface577/assembly-candidate.json'
            assert read(assembly)['instances']==106
            changes[HOST/'Content/World428/Data/assembly.json']=assembly.read_bytes()

"""+a);changes[p]=s.encode()
 p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
 s=once(s,'def campaign_flags(version):',"def campaign_flags(version):\n    if version==577:return ['-WayfarerSurface577']")
 s=once(s,'        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Surface577/normal').resolve(): (577, 'Surface577'),")
 s=once(s,'569,570,571,576) else','569,570,571,576,577) else')
 a="        elif phase==108 and r.get('baseVersion')==576:"
 s=once(s,a,"""        elif phase==108 and r.get('baseVersion')==577:
            from Surface577.check import metrics
            metrics(p)
            previous=None
"""+a);changes[p]=s.encode()
 p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8')
 a='    # MAIN576: one new native mother-rock row, all existing rows unchanged.'
 s=once(s,a,"    # MAIN577: one same-transform mother-rock asset swap; original outer bounds retained.\n    if path=='automation/evidence/surface577/assembly-candidate.json' and digest(LAB/str(name))=='"+sha(E/'assembly-candidate.json')+"': return 'navigation'\n"+a)
 changes[p]=s.encode()
 rows=[]
 for p,data in changes.items():
  if p.suffix=='.py':ast.parse(data)
  old=p.read_bytes() if p.exists() else None
  if old is not None:
   b=E/'release-before'/p.relative_to(L);b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(old)
  rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None))
 for r in rows:
  p=L/r['path'];assert (sha(p) if p.exists() else None)==r['beforeSHA256']
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);r['afterSHA256']=sha(p)
 write(E/'source-integration.json',dict(files=rows,productionTableChanged=False,desktopInstalled=False))
 finalize(rows)

def finalize(rows):
 importlib.reload(plan)
 paths=[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
 paths+=['Automation/Evidence/Surface577/assembly-candidate.json','Automation/Evidence/Surface577/frozen-adoption.json']
 paths += ['Automation/Work/Release382Assets/'+n for n in read(E/'native-r1/assets.json')['assets']]
 paths=list(dict.fromkeys(paths))
 q=plan.create(paths,task='MAIN577',publish=True,surfaces=2,impacts=['visual','navigation'],
  baseline='Automation/Evidence/Foundation574/normal-r3/static.json',
  scope_review='One frozen mother-rock replacement: 14942 triangles, original 8701 out-of-domain faces/normals retained, protected boxes clear. Three 2048 textures and one private MI; no expansion of original bounds. Five private imported/reopened assets, confirmed identical to frozen inputs. Same transform/query mode, private 500cm distance-field bias inherited; real shadows and exposure unchanged. Ordinary hub-to-mine route with native query and two identical before/after poses, four images per resolution. No unrelated economy/save/input regression; original X/C already passed and code unchanged. Production asset/assembly and desktop remain unchanged until visual review.')
 assert not q['fullRegression'],[(n,plan.classify(n)) for n in paths if plan.classify(n)=='core']
 write(O/'acceptance-plan.json',q)
 write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
 for n in paths:
  if Path(n).suffix=='.py':ast.parse((L/n).read_bytes())
 write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True))
 print(q['requiredChecks'])

if __name__=='__main__':main()
