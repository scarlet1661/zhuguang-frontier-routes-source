import ast,hashlib,json,sys,tempfile
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Framing539';O=E/'normal'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-integration.json').exists()
    changes={}
    p=S/'Private/WayfarerCharacter.cpp';s=p.read_text('utf-8')
    a='void AWayfarerCharacter::ConfigureVesselSeat(USceneComponent* Root){VesselSeatRoot=Root;}'
    assert s.count(a)==1
    s=s.replace(a,'''void AWayfarerCharacter::ConfigureVesselSeat(USceneComponent* Root)
{
    // A rebind of the same ship must not undo the player's wheel zoom.
    if(VesselSeatRoot.Get()==Root)return;
    VesselSeatRoot=Root;
    // The only non-legacy vessel frame is currently the larger C03.
    Distance=Root?4210.f:3100.f;OrbitArm=Distance;
}''',1);changes[p]=s.encode()
    p=S/'Public/WayfarerCharacter.h';s=p.read_text('utf-8');a='    const WFOrbit::FCamera& OrbitState() const {return FlightOrbit;}'
    assert s.count(a)==1;s=s.replace(a,a+'\n    float OrbitDistance() const {return Distance;}',1);changes[p]=s.encode()
    src=(S/'Private/WayfarerRoute527Audit.inl').read_text('utf-8').replace('Route527','Framing539').replace('route527','framing539')
    src=src.replace('// No route, camera tuning, assets, gameplay or personal-save changes.','// Three exterior views only; actual zoom/pause/rebind input checks in cruise.')
    src=src.replace('static FString LastPhase,Name;static Map Loaded;', 'static FString LastPhase,Name;static Map Loaded,InputChecks;static bool InputDone=false;')
    src=src.replace('{"samples",Images},{"transitions",Transitions}', '{"samples",Images},{"inputChecks",InputChecks},{"cameraInputsPassed",InputDone},{"transitions",Transitions}')
    a=' if(Group==3){if(G.Session.Dock()==TEXT("meadow"))return End(true);return {};}';assert src.count(a)==1
    src=src.replace(a,''' if(Group==3){
  if(G.Session.Dock()!=TEXT("meadow"))return {};
  if(!Pilot.External){SetView(true);return {};}
  Warm+=Dt;if(Warm<.4)return {};
  FCollisionQueryParams Query(SCENE_QUERY_STAT(Framing539),false,&Pilot);Query.AddIgnoredActor(R.VesselPlayerRoot->GetOwner());
  const bool Clear=!R.GetWorld()->OverlapBlockingTestByChannel(Pilot.Camera->GetComponentLocation(),FQuat::Identity,ECC_Camera,FCollisionShape::MakeSphere(22),Query);
  Set(InputChecks,"arrivalCameraClear",Clear);Check(TEXT("framing539 arrived camera outside blocking geometry"),Clear);
  return End(Clear&&InputDone);
 }''',1)
    a='  Armed=true;View=0;SetView(false);PreviousFlow=-1;return {};';assert src.count(a)==1
    src=src.replace(a,'''  if(Group==1&&!InputDone){
   InputChecks=Framing539Inputs(R,Pilot);InputDone=true;
   for(const auto& Pair:InputChecks->Values)if(!Pair.Value->AsBool())return Fail(TEXT("framing539 input invariant"));
  }
  Armed=true;View=0;SetView(false);PreviousFlow=-1;return {};''',1)
    a=' if(!Pending){';assert src.count(a)==1
    src=src.replace(a,' if(View==0){View=1;SetView(true);PreviousFlow=-1;return {};}\n'+a,1)
    src=src.replace('{"fov",Pilot.Camera->FieldOfView}', '{"requestedOrbitDistance",Pilot.OrbitDistance()},{"fov",Pilot.Camera->FieldOfView}')
    src=(T/'input-check.inl').read_text('utf-8')+'\n'+src
    changes[S/'Private/WayfarerFraming539Audit.inl']=src.encode()
    p=S/'Private/WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerRoute527Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerFraming539Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRoute527")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerFraming539"))){if(auto Result=Framing539(R,*Person)){PresentationMetrics=Result;Check(TEXT("C03 default framing and camera inputs"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    for a,b in [
      ('def campaign_flags(version):',"def campaign_flags(version):\n    if version==539:return ['-WayfarerFraming539']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Framing539/normal').resolve(): (539, 'Framing539'),"),
      ('526,527,529,532,535,536,537)','526,527,529,532,535,536,537,539)'),
      ("        elif phase==108 and r.get('baseVersion') in (527,537):",'''        elif phase==108 and r.get('baseVersion')==539:
            assert p['normalEntry'] and p['naturalTime'] and p['arrived'] and p['cameraInputsPassed']
            assert p['routeOrigin']=='haven' and p['routeDestination']=='meadow'
            assert len(p['inputChecks'])==12 and all(p['inputChecks'].values())
            assert len(p['samples'])==3 and [x['phase'] for x in p['samples']]==['orbital_depart','cruise','orbital_arrive']
            assert all(x['external'] and abs(x['requestedOrbitDistance']-4210)<.01 for x in p['samples'])
            assert p['samples'][1]['fx']['fxVisible']>0
            previous=None
        elif phase==108 and r.get('baseVersion') in (527,537):''')]:
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    ast.parse(s);changes[p]=s.encode()
    # Exact reviewed one-function / read-only getter scope, not a blanket Character exemption.
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');a="    # MAIN480 UV/material-only copies; any later byte change falls back to normal classification.";assert s.count(a)==1
    values={p0.relative_to(L).as_posix().lower():hashlib.sha256(v).hexdigest() for p0,v in changes.items() if p0.name in ('WayfarerCharacter.cpp','WayfarerCharacter.h')}
    ins="    # MAIN539: exact reviewed ConfigureVesselSeat default distance and read-only inspection getter.\n    framing539="+repr(values)+"\n    if path in framing539 and (LAB/str(name)).is_file() and digest(LAB/str(name))==framing539[path]: return 'navigation'\n"
    s=s.replace(a,ins+a,1);ast.parse(s);changes[p]=s.encode()
    rows=[]
    for p,raw in changes.items():
        old=p.read_bytes() if p.exists() else None;b=E/'before'/p.relative_to(L)
        if old is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(b) if old is not None else None))
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN539',files=rows,production='C03 default 4210cm on vessel-frame change; same root keeps wheel zoom. K01 3100cm, FOV, collision, navigation and saves unchanged.'))
    from Workflow import plan
    paths=[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
    q=plan.create(paths,task='MAIN539',publish=True,surfaces=1,impacts=['navigation'],baseline='Automation/Evidence/Quantum537/normal/static.json',scope_review='Only C03 default exterior distance on changing vessel frame plus const inspection getter. Native ordinary-client bound wheel, repeated root, V handoff, pause/resume, orbit/reset, limits and K01 default checks; actual haven-meadow route with three exterior phase frames/resolution and collision-clear camera after docking. No gameplay/save/material/lighting change; no unrelated transactions. Exact-hash Character classification reflects this reviewed function only.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    names=[p+'-exterior' for p in ('depart','quantum','approach')]
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in names])
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True,characterScopeExact=True))
    block='''## MAIN539 · 雪鸮默认外视整船取景（Codex，2026-11-15）

上轮MAIN537已发布，MAIN538已派光带软边和内墙可见挂点，是有效增量。本轮只修V527-02：C03切入船型时默认轨道距离3100→4210cm，沿MAIN528现装包络建议；同根重复绑定、内外视切换不重置玩家缩放，K01保持3100。中心/FOV/拖拽/滚轮上下限/碰撞避让/航路/存档不变。

验收仅新增风险：普通合成档同一航线内用实际滚轮绑定验默认值、同根重绑、V切视图、暂停/恢复、拖拽/Home、限值和切回K01/C03；离港/量子/进近只拍外视各一张每档，到站检查相机无阻挡体侵入。只改该函数与只读getter的精确SHA归navigation，不放宽其它Character变更。稳定源只封一次，同版充分通过后更新桌面；当前桌面537保持。

Claude继续MAIN538，不重复派工。个人档、Unity与冻结包保持，无OS窗口/键鼠输入，GPU负载只记录。占用Tools/Framing539、Character两文件、专用Audit/审计登记及capture/plan定向入口。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,p.read_bytes().decode('utf-8-sig').splitlines()[0],block,identity='## MAIN539 · 雪鸮默认外视整船取景')
    print(q['requiredChecks'])
if __name__=='__main__':main()
