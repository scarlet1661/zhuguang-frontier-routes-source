"""Stage the two reviewed independent candidates into one ordinary comparison build."""
import ast,hashlib,importlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Hangar558';O=E/'normal';T=Path(__file__).parent
N=L/'Automation/Evidence/Hangar556';H=L/'Automation/Work/Release382Assets';S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
from capture import STATES
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-integration.json').exists()
    native=read(N/'native-floor/assets.json');assert native['passed'] and native['importedAndReopened']
    wall,floor=read(N/'wall-review.json'),read(N/'floor-review.json');assert wall['passed'] and floor['passed']
    ids=[x['id'] for x in wall['parts']+floor['parts']];assert len(ids)==20
    changes={}
    for n,h in native['assets'].items():
        p=L/n;assert not p.exists() and sha(H/n)==h;changes[p]=(H/n).read_bytes()
    p=S/'WayfarerWorld.cpp';s=p.read_text('utf8');a='    Hangars=Data->GetArrayField(TEXT("hangars"));';assert s.count(a)==1
    block='    // Haven only: private static surfaces; original transforms, collision actors and lights stay intact.\n'
    block+='    for(const TCHAR* Id:{'+','.join('TEXT("'+x+'")' for x in ids)+'})\n'
    block+='''    {
        auto Found=Actors.Find(Id);auto Mesh=Found?Cast<UStaticMeshComponent>((*Found)->GetRootComponent()):nullptr;
        auto Asset=LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/Wayfarer/Hangar556/Meshes/SM_W08_"))+Id));
        if(!Mesh||!Asset)return false;
        Mesh->SetStaticMesh(Asset);Mesh->EmptyOverrideMaterials();
    }
'''
    changes[p]=s.replace(a,block+a,1).encode();worldsha=hashlib.sha256(changes[p]).hexdigest()
    changes[S/'WayfarerHangar558Audit.inl']=(T/'observer.inl').read_bytes()
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf8');a='#include "WayfarerMeadow544Audit.inl"';assert s.count(a)==1;s=s.replace(a,a+'\n#include "WayfarerHangar558Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerMeadow544")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerHangar558"))){if(auto Result=Hangar558(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary haven surface comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf8');a='    originals={f:f.read_bytes() if f.exists() else None for f in changes}';assert s.count(a)==1
    s=s.replace(a,'''    if version>=558:
        hangar=read(E/'Hangar556/native-floor/assets.json')
        assert hangar['passed'] and hangar['importedAndReopened'] and len(hangar['assets'])==27
        for name,digest in hangar['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','Wayfarer','Hangar556') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Hangar556")\\n'

'''+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
    pairs=[('def campaign_flags(version):',"def campaign_flags(version):\n    if version==558:return ['-WayfarerHangar558']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Hangar558/normal').resolve(): (558, 'Hangar558'),"),
      ('550,551,552,553,554,555) else','550,551,552,553,554,555,558) else'),
      ('frame_cap = 10 if version in (513,514,515,517,519,522,526,529)','frame_cap = 10 if version in (513,514,515,517,519,522,526,529,558)'),
      ("        elif phase==108 and r.get('baseVersion')==550:","""        elif phase==108 and r.get('baseVersion')==558:
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored']
            assert len(p['parts'])==20 and all(x['noCollision'] for x in p['parts'])
            assert len(p['samples'])==6
            for i in (0,2,4):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion')==550:""")]
    for a,b in pairs:assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8');a='    # MAIN554: exact opt-in';assert s.count(a)==1
    hashes={n.lower():h for n,h in native['assets'].items() if '/Meshes/' in n};hashes['plugins/wayfarerruntime/source/wayfarerruntime/private/wayfarerworld.cpp']=worldsha
    s=s.replace(a,'    # MAIN558: exact isolated-native-verified static haven visual actors only.\n    hangar558='+repr(hashes)+"\n    if path in hangar558 and (LAB/str(name)).is_file() and digest(LAB/str(name))==hangar558[path]: return 'visual'\n"+a,1);changes[p]=s.encode()
    rows=[]
    for p,b in changes.items():
        if p.suffix=='.py':ast.parse(b)
        prior=p.read_bytes() if p.exists() else None;back=E/'before'/p.relative_to(L)
        if prior is not None:back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(prior)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if prior is not None else None,rollback=str(back) if prior is not None else 'remove new private file'))
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(files=rows,desktopInstalled=False,scope='20 exact haven visual actors. No maps, shared resources, collision, lights or gameplay changed.'))
    paths=[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
    importlib.reload(plan)
    scope='18 warehouse-side static solids contained by original boxes (+128 triangles), two floors UV0-only byte delta, native import/reopen passed. Original actor poses/collision actors/light/exposure/gameplay unchanged. Three fixed camera pairs per resolution, same state/exposure, no transactions. Ground pair keeps candidate wall constant. Reuse MAIN555 and native baseline; no flight/repair/trade replay.'
    q=plan.create(paths,task='MAIN558',publish=True,impacts=['visual'],surfaces=3,baseline='Automation/Evidence/Route555/normal/static.json',scope_review=scope)
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in STATES])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,insideOriginalSolids=True,floorGeometryUnchanged=True,evidence={str(N/n):sha(N/n) for n in ('wall-review.json','floor-review.json','native-wall-r2/assets.json','native-floor/assets.json')}))
    for p in T.glob('*.py'):ast.parse(p.read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:STATES}
    assert not runner.accepted(L/'Automation/Evidence/Route555/terminal/shipping/720','unrelated-client',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],unrelatedReceiptRejected=True))
    block='''## MAIN558 · 启明港内墙与地坪候选普通对照（Codex，2026-11-15）

MAIN556主项和备用均已冻结交齐：内墙ce9d4503（46文件），地坪fe2b89fc（28文件）。只读核对18件内墙净增128三角、全部在原盒体内，2件地坪只改UV0；轴心/槽/地面几何保护通过。隔离NullRHI导入及重开20件、5贴图、2私有MI通过。首轮自有检查用了未暴露的Vector.size而中止，保留失败并改用分量长度，复用已有5资产后通过；不是作者返修。正式共享资源、灯光/碰撞、个人档与Unity未动。

本轮只给20个既有启明visual换私有路径，普通独立档在整船/仓库入口/地坪三个契约视点各做720/1080前后对照（共12图），同状态同曝光，10FPS限帧，无OS窗口/输入。正常视距确有改善才更新桌面555；无收益项可以独立不安装，不强行发布。作者范围不变，不重渲或重包；待真实画面决定是否需要第二次最小修正。Tools/Hangar556、专用观察器及World视觉接线由Codex占用。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN557 · 等待制作期间修正桌面版本识别',block,identity='## MAIN558 · 启明港内墙与地坪候选普通对照')
    print(q['requiredChecks'])
if __name__=='__main__':main()
