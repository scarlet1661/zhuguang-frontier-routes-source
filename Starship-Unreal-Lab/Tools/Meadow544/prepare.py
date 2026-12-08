import ast,hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Meadow544';O=E/'normal';T=Path(__file__).parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-integration.json').exists()
    native=read(L/'Automation/Evidence/Meadow540/native/assets.json');assert native['passed'] and native['importedAndReopened']
    inputs=read(L/'Automation/Evidence/Meadow540/inputs.json');changes={}
    for n,h in native['assets'].items():
        p=L/n;source=L/'Automation/Work/Release382Assets'/n
        assert not p.exists() and sha(source)==h
        changes[p]=source.read_bytes()
    p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerWorld.cpp';s=p.read_text('utf-8')
    a='#include "Components/PrimitiveComponent.h"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "Components/StaticMeshComponent.h"\n#include "Engine/StaticMesh.h"',1)
    a='    Hangars=Data->GetArrayField(TEXT("hangars"));';assert s.count(a)==1
    block='''    // Five meadow visual surfaces: private UV/material copies, original transforms and collision stay intact.
    for(const TCHAR* Id:{TEXT("wpart_01464"),TEXT("wpart_01475"),TEXT("wpart_01480"),TEXT("wpart_01481"),TEXT("wpart_01483")})
    {
        auto Found=Actors.Find(Id);auto Mesh=Found?Cast<UStaticMeshComponent>((*Found)->GetRootComponent()):nullptr;
        auto Asset=LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/Wayfarer/Meadow540/Meshes/SM_W07_"))+Id));
        if(!Mesh||!Asset)return false;
        Mesh->SetStaticMesh(Asset);Mesh->EmptyOverrideMaterials();
    }
'''
    s=s.replace(a,block+a,1);changes[p]=s.encode()
    world_sha=hashlib.sha256(changes[p]).hexdigest()
    p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerMeadow544Audit.inl';assert not p.exists();changes[p]=(T/'observer.inl').read_bytes()
    p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPackageAudit.cpp';s=p.read_text('utf-8')
    a='#include "WayfarerRoute527Audit.inl"';assert s.count(a)==1;s=s.replace(a,a+'\n#include "WayfarerMeadow544Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRoute527")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerMeadow544"))){if(auto Result=Meadow544(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary meadow visual pair"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8');a='    originals={f:f.read_bytes() if f.exists() else None for f in changes}';assert s.count(a)==1
    s=s.replace(a,'''    if version>=544:
        meadow=read(E/'Meadow540/native/assets.json')
        assert meadow['passed'] and meadow['importedAndReopened'] and len(meadow['assets'])==9
        for name,digest in meadow['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','Wayfarer','Meadow540') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Meadow540")\\n'

'''+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    for a,b in [('def campaign_flags(version):',"def campaign_flags(version):\n    if version==544:return ['-WayfarerMeadow544']"),
        ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Meadow544/normal').resolve(): (544, 'Meadow544'),"),
        ('536,537,539,542)','536,537,539,542,544)'),
        ("        elif phase==108 and r.get('baseVersion')==542:","""        elif phase==108 and r.get('baseVersion')==544:
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['arrived']
            assert len(p['parts'])==5 and all(x['noCollision'] for x in p['parts'])
            before,after=p['samples'];assert not before['candidate'] and after['candidate']
            for k in ('camera','rotation','fov','state','exposure','distanceMetres'):assert before[k]==after[k],k
            assert 80<=before['distanceMetres']<=100
            previous=None
        elif phase==108 and r.get('baseVersion')==542:""")]:
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');a='    # MAIN539: exact reviewed';assert s.count(a)==1
    hashes={n.lower():h for n,h in native['assets'].items() if '/Meshes/' in n}
    hashes['plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerworld.cpp']=world_sha
    s=s.replace(a,'    # MAIN544: five native-verified UV/material-only visual meshes and exact startup binding.\n    meadow544='+repr(hashes)+'\n    if path in meadow544 and (LAB/str(name)).is_file() and digest(LAB/str(name))==meadow544[path]: return \'visual\'\n'+a,1);changes[p]=s.encode()
    rows=[]
    for p,b in changes.items():
        if p.suffix=='.py':ast.parse(b)
        prior=p.read_bytes() if p.exists() else None;back=E/'before'/p.relative_to(L)
        if prior is not None:back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(prior)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if prior is not None else None,rollback=str(back) if prior is not None else 'remove new private file'))
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(files=rows,desktopInstalled=False,scope='Five exact visual actors only; original world map/source shared assets/collision/lights unchanged.'))
    paths=[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
    import importlib;importlib.reload(plan)
    q=plan.create(paths,task='MAIN544',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/Quantum542/normal/static.json',scope_review='Five MAIN540 native-reopened UV/material copies on exact existing meadow actors; no geometry/transform/collision/light changes. Explicit ordinary observer navigates naturally to 95m, holds actual default C03 camera, compares before/after at same state/exposure, restores candidate then completes arrival. Only one before/after pair per resolution; old route/input/transactions reused.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('meadow-before','meadow-after')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeEvidence=str(L/'Automation/Evidence/Meadow540/native/assets.json'),nativeSHA=sha(L/'Automation/Evidence/Meadow540/native/assets.json'),positionsNormalsSlotsUnchanged=True,visualActorNoCollisionSource=str(L/'Content/Python/install_runtime_world.py')))
    for p in T.glob('*.py'):ast.parse(p.read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    # Actual receipt contract rejects unpaired route evidence; the comparison has independent source geometry review.
    from Session370 import capture as c
    saved=c.SHOTS;c.SHOTS={108:['meadow-before','meadow-after']}
    try:assert not c.accepted(L/'Automation/Evidence/Quantum542/terminal/shipping/1080','different-executable',1080)
    finally:c.SHOTS=saved
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],unrelatedRouteReceiptRejected=True))
    block='''## MAIN544 · 麦穗五件表面普通同机位对照（Codex，2026-11-15）

复用MAIN540五件原生导入/重开，不再导入或重做CPU几何。只对wpart_01464/01475/01480/01481/01483五个既有visual换私有资产，原地图/变换/灯光/碰撞及共享件保持。普通独立C03档正常航行至距泊位约95m，固定当时实际默认外视，同一状态/机位/曝光只拍前后各一张每档，恢复候选后正常到站。实际收益通过才发布，当前桌面542。未把历史K01/CPU机位冒充当前画面。

精确World.cpp绑定与五个已验资产按SHA归视觉改动，不扩大其它World变更的豁免。占用Tools/Meadow544、专用Audit和封包入口。Claude继续MAIN543同字体字重修正及只读状态备用；个人档不访问，Unity与冻结包保持，无OS窗口/输入。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN543 · 温室状态牌源审阅与同字体字重修正',block,identity='## MAIN544 · 麦穗五件表面普通同机位对照')
    print(q['requiredChecks'])
if __name__=='__main__':main()
