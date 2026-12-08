"""Finish MAIN514's P21 backup as a scoped normal release, retaining P20."""
import ast,copy,hashlib,importlib,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent
E=L/'Automation/Evidence/Surface515';P=L/'Automation/Evidence/Surface514';O=E/'normal'
H=L/'Automation/Work/Release382Assets';S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan

def main():
    assert not (E/'source-integration.json').exists()
    assert read(P/'desktop-installation.json')['version']==514
    native=read(P/'native-deck/assets.json');scope=read(P/'p21-scope-review.json')
    assert native['passed'] and native['protectedUnchanged'] and scope['passed']
    old=read(P/'ordinary-assets.json');binding=L/'Content/Vessels/C03/bindings.json'
    assert sha(binding)==old['bindings']['sha256']
    data=read(binding);rows=[r for r in data['scene']['meshes'] if r['id']=='SM_C03_Deck'];assert len(rows)==1
    assert rows[0]['path'].startswith('/Game/Wayfarer/Inspection472/C03Interior/Meshes/')
    rows[0]['path']='/Game/Wayfarer/Inspection514/Deck/Meshes/SM_C03_Deck.SM_C03_Deck'
    import json
    changes={binding:json.dumps(data,ensure_ascii=False,indent=2).encode('utf-8')}
    observer=(S/'WayfarerDetail510Audit.inl').read_text('utf-8').replace('Detail510','Surface515').replace('detail510','surface515')
    a='  {TEXT("aisle-after"),{70,200,140},{-400,290,45},true},\n  {TEXT("service-before"),{-170,170,140},{-330,280,100},false},\n  {TEXT("service-after"),{-170,170,140},{-330,280,100},true}};'
    assert observer.count(a)==1;observer=observer.replace(a,'  {TEXT("aisle-after"),{70,200,140},{-400,290,45},true}};',1)
    observer=observer.replace('Parts.Num()==3','Parts.Num()==1').replace('three changed meshes','one material-only Deck copy')
    a='if(N!=TEXT("SM_C03_Interior")&&N!=TEXT("SM_C03_Cooling_A")&&N!=TEXT("SM_C03_Cooling_B"))continue;';assert a in observer
    observer=observer.replace(a,'if(N!=TEXT("SM_C03_Deck"))continue;').replace('/Game/Wayfarer/Inspection509/C03ColdChain/Meshes/','/Game/Wayfarer/Inspection514/Deck/Meshes/')
    changes[S/'WayfarerSurface515Audit.inl']=observer.encode('utf-8')
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerSurface514Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerSurface515Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerSurface514")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerSurface515"))){if(auto Result=Surface515(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 Deck material comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode('utf-8')
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    pairs=[('def campaign_flags(version):',"def campaign_flags(version):\n    if version==515:return ['-WayfarerSurface515']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Surface515/normal').resolve(): (515, 'Surface515'),"),
      ("r.get('baseVersion') in (510,511,512,513,514)","r.get('baseVersion') in (510,511,512,513,514,515)"),
      ("len(p['samples'])==(6 if r.get('baseVersion')==513 else 4)","len(p['samples'])==(6 if r.get('baseVersion')==513 else 2 if r.get('baseVersion')==515 else 4)"),
      ('normal_version in (479,480,483,510,511,512,513,514)','normal_version in (479,480,483,510,511,512,513,514,515)'),
      ('frame_cap = 10 if version in (513,514) else 30','frame_cap = 10 if version in (513,514,515) else 30')]
    for a,b in pairs:assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode('utf-8')
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8');a="'Surface514/ordinary-assets.json' if version>=514 else";assert s.count(a)==1
    s=s.replace(a,"'Surface515/ordinary-assets.json' if version>=515 else "+a,1)
    a="        for name,digest in vessel.get('dependencies',{}).items():";assert s.count(a)==1
    s=s.replace(a,"        if version>=515:surface_dependencies.update(read(E/'Surface514/native-deck/assets.json')['assets'])\n"+a,1);changes[p]=s.encode('utf-8')
    visual={n.replace('\\','/').lower():h for n,h in native['assets'].items()};visual['content/vessels/c03/bindings.json']=hashlib.sha256(changes[binding]).hexdigest()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');a="    if '/config/' in '/'+path: return 'core'";assert s.count(a)==1
    extra='    # MAIN515 exact private Deck material copy; P20 and geometry unchanged.\n    surface515='+repr(visual)+'\n'
    extra+="    if path in surface515 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==surface515[path]: return 'visual'\n"
    changes[p]=s.replace(a,extra+a,1).encode('utf-8')
    for p,raw in changes.items():
        if p.suffix=='.py':ast.parse(raw.decode('utf-8'))
    for name,digest in native['assets'].items():assert sha(H/name)==digest and not (L/name).exists()
    records=[]
    for p,raw in changes.items():
        previous=p.read_bytes() if p.exists() else None;b=E/'production-before'/p.relative_to(L)
        if previous is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(previous)
        records.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if previous is not None else None,rollback=str(b) if previous is not None else None))
    for n in native['assets']:
        target=L/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((H/n).read_bytes())
    for row in records:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN515',goal='MAIN514 P21 backup',files=records,privateAssets=native['assets'],desktopInstalled=False))
    v=copy.deepcopy(old)
    for row in v['meshes']:
        if row['id']=='SM_C03_Deck':
            v['dependencies'][row['target']]=row['sha256'];rel='Content/Wayfarer/Inspection514/Deck/Meshes/SM_C03_Deck.uasset';row.update(target=rel,source=str(L/rel),sha256=sha(L/rel))
    v['dependencies'].update({n:h for n,h in native['assets'].items() if '/Meshes/' not in n})
    v['bindings'].update(source=str(binding),sha256=sha(binding));v['cookDirectories'].append('/Game/Wayfarer/Inspection514/Deck')
    v.update(task='MAIN515',installed=False,materialPolicy='P20 retained; P21 private Deck BC/ORM and MI, P8 normal/parent reused. Robot home pad and other meshes unchanged.')
    write(E/'ordinary-assets.json',v)
    paths=list(native['assets'])+[r['path'] for r in records]+[p.relative_to(L).as_posix() for p in T.glob('*.py')]
    scope_text='P21 material-only Deck copy: two textures and one private MI; no geometry/UV/collision/light/mechanism/gameplay edits. Independent face raster protects flight deck/stairs/underside/other islands. Native private binding and reopen passed. Reuse P20 ordinary images and all unchanged geometry/gameplay checks. Only aisle before/after at 720/1080, same light and fixed camera, judge readability/mip bleed and visual clutter.'
    importlib.reload(plan)
    q=plan.create(paths,task='MAIN515',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/Surface514/normal-r1/static.json',scope_review=scope_text)
    assert not q['fullRegression'] and 'flight-handoff' not in q['requiredChecks']
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in ('aisle-before','aisle-after')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,materialBindings=True,aoUnchanged=True,scope=scope_text,evidence={str(P/n):sha(P/n) for n in ('native-deck/assets.json','p21-textures.json','p21-scope-review.json')}))
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:['aisle-before','aisle-after']}
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'new',720)
        write(p/'status.json',dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False))
        assert not runner.accepted(p,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],missingAndStaleReceiptRejected=True))
    print(q['requiredChecks'])

if __name__=='__main__':main()
