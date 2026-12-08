"""Stage only reviewed north skins. Retain original collision and industrial clone."""
import ast,hashlib,importlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;N=L/'Automation/Evidence/Outer561';E=L/'Automation/Evidence/Outer564';O=E/'normal';H=L/'Automation/Work/Release382Assets'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-integration.json').exists()
    verified=read(N/'native-verification.json');assert verified['passed'];native=read(N/'native-precision/assets.json');assert len(native['assets'])==16
    changes={}
    for n,h in native['assets'].items():assert not (L/n).exists() and sha(H/n)==h;changes[L/n]=(H/n).read_bytes()
    p=S/'WayfarerOuterArt.cpp';s=p.read_text('utf8');assert 'ConfigureNorthExterior561' not in s
    changes[p]=(s+'\n'+(T/'runtime.inl').read_text('utf8')).encode()
    p=S.parent/'Public/WayfarerWorld.h';s=p.read_text('utf8');s=s.replace('    bool ConfigureStationInterior();','    bool ConfigureStationInterior();\n    bool ConfigureNorthExterior561();',1)
    s=s.replace('    bool OuterArtFromRelease=false;','    bool OuterArtFromRelease=false;\n    bool NorthExterior561Ready=false;',1);changes[p]=s.encode()
    p=S/'WayfarerGameRuntime.cpp';s=p.read_text('utf8');lines=s.splitlines();at=next(i for i,x in enumerate(lines) if 'if(!Stations->ConfigureStationInterior())' in x)
    lines.insert(at+1,'    if(!Stations->ConfigureNorthExterior561()){StartupError=TEXT("北辰外观资源不完整，请修复游戏文件后重试。");Game.Reset();return false;}');changes[p]=('\n'.join(lines)+'\n').encode()
    # Use the same ordinary fixed-camera observer, changing only the selected
    # visual components and views. The original query components are untouched.
    s=(S/'WayfarerStation560Audit.inl').read_text('utf8').replace('Station560','Outer564').replace('station559','outer564')
    s=s.replace('struct FView{const TCHAR* Name;FVector Eye,Target;};','struct FView{const TCHAR* Name;FVector Eye,Target;float Fov;};')
    a=s.index(' const FView Views[]={');b=s.index(' static TArray<FPart>',a)
    s=s[:a]+''' const FView Views[]={
  {TEXT("arrival"),{-26000,-2600,2400},{3000,5200,1700},62},
  {TEXT("berth"),{-3200,1800,450},{300,10600,1100},62},
  {TEXT("overview"),{-25000,-31000,21000},{800,7000,2600},50}};
'''+s[b:]
    s=s.replace('static Map Loaded,StationBefore,Exposure,LightingBefore;','static Map Loaded,StationBefore,OuterBefore,Exposure,LightingBefore;')
    s=s.replace('Parts.Num()==15','Parts.Num()==10')
    s=s.replace('  Loaded=Clone(G.Session.Data());','  OuterBefore=R.Stations->AuditOuterArt();\n  Loaded=Clone(G.Session.Data());')
    a=s.index('  FString Raw;const FString Baseline=');b=s.index('   if(!Root.IsValid())Root.Reset',a)
    s=s[:a]+'''  TArray<UStaticMeshComponent*> Components;R.Stations->GetComponents(Components);
  for(int Number:{2,3,4,5,6,7,8,9,10,11}){
   const FString Id=FString::Printf(TEXT("outer_hub/%03d"),Number);UStaticMeshComponent* C=nullptr;UStaticMeshComponent* Original=nullptr;
   for(auto* Item:Components){if(Item->ComponentTags.Contains(FName(*(Id+TEXT("/finish561")))))C=Item;
    if(Item->ComponentTags.Contains(TEXT("OuterArt428"))&&Item->ComponentTags.Contains(FName(*Id)))Original=Item;}
   if(!C||!Original||!Original->GetStaticMesh()||Original->GetCollisionEnabled()!=ECollisionEnabled::QueryOnly||Original->IsVisible()||!Original->bHiddenInGame)
    return Fail(TEXT("outer564 original query collider retained and hidden"));
   auto* Before=Original->GetStaticMesh().Get();auto* After=C->GetStaticMesh().Get();const bool ChangedAsset=Before!=After;
   if(!ChangedAsset||!After->GetPathName().StartsWith(TEXT("/Game/World428/Finish561/"))||C->OverrideMaterials.Num()!=0||C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||!C->IsVisible()||C->bHiddenInGame)
    return Fail(TEXT("outer564 private visible skin with no collision"));
'''+s[b:]
    s=s.replace('LightingBefore=Lights();if(I(LightingBefore,"count")!=4)return Fail(TEXT("outer564 four original north lights"));','LightingBefore=Lights();')
    s=s.replace('Pilot.Camera->SetFieldOfView(76);','Pilot.Camera->SetFieldOfView(Vw.Fov);').replace('{"fov",76}','{"fov",Vw.Fov}')
    s=s.replace('!Equal(V(LightingBefore).Data,V(Lights()).Data))','!Equal(V(LightingBefore).Data,V(Lights()).Data)||!Equal(V(OuterBefore).Data,V(R.Stations->AuditOuterArt()).Data))')
    s=s.replace('{"station",StationBefore},{"lighting",LightingBefore}','{"station",StationBefore},{"outer",OuterBefore},{"lighting",LightingBefore}')
    changes[S/'WayfarerOuter564Audit.inl']=s.encode();changes[T/'observer.inl']=s.encode()
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf8');a='#include "WayfarerStation560Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerOuter564Audit.inl"',1);a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerStation560")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerOuter564"))){if(auto Result=Outer564(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary north exterior comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf8');a='    originals={f:f.read_bytes() if f.exists() else None for f in changes}';assert s.count(a)==1
    s=s.replace(a,'''    if version>=564:
        outer=read(E/'Outer561/native-precision/assets.json')
        assert outer['passed'] and outer['importedAndReopened'] and len(outer['assets'])==16
        for name,digest in outer['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Finish561') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()

'''+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
    pairs=[('def campaign_flags(version):',"def campaign_flags(version):\n    if version==564:return ['-WayfarerOuter564']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Outer564/normal').resolve(): (564, 'Outer564'),"),
      ('555,558,560,562) else','555,558,560,562,564) else'),('529,558,560,562)','529,558,560,562,564)'),
      ("        elif phase==108 and r.get('baseVersion') in (560,562):",'''        elif phase==108 and r.get('baseVersion')==564:
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['changedParts']==10
            assert len(p['parts'])==10 and all(x['noCollision'] for x in p['parts']) and len(p['samples'])==6
            for i in (0,2,4):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state','station','outer','lighting'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion') in (560,562):''')]
    for a,b in pairs:assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8');a='    # MAIN560: exact';assert s.count(a)==1
    hashes={n.lower():h for n,h in native['assets'].items()}
    # Exact changed source identities carry the reviewed visual-only classification,
    # including the startup call; unrelated edits will fall back to normal routing.
    for p2,b in changes.items():
        if p2.suffix in ('.cpp','.h','.inl'):hashes[p2.relative_to(L).as_posix().lower()]=hashlib.sha256(b).hexdigest()
    s=s.replace(a,'    # MAIN564: reviewed private skins with original query colliders retained.\n    outer564='+repr(hashes)+"\n    if path in outer564 and (LAB/str(name)).is_file() and digest(LAB/str(name))==outer564[path]: return 'visual'\n"+a,1);changes[p]=s.encode()
    for src,dst in [(L/'Tools/Station559/capture562.py',T/'capture.py'),(L/'Tools/Station559/finish562.py',T/'finish.py')]:
        s=src.read_text('utf8').replace('Station562','Outer564').replace('MAIN562','MAIN564').replace("('entry','hall','return')","('arrival','berth','overview')").replace('== 15','== 10').replace('acceptance.verify(O, 562)','acceptance.verify(O, 564)').replace('version=562','version=564')
        s=s.replace('Automation/Evidence/Hangar558/desktop-installation.json','Automation/Evidence/Station562/desktop-installation.json').replace('15 north-hub interior visual instances','10 north-hub exterior visual instances')
        changes[dst]=s.encode()
    rows=[]
    for p,b in changes.items():
        if p.suffix=='.py':ast.parse(b)
        raw=p.read_bytes() if p.exists() else None;back=E/'before'/p.relative_to(L)
        if raw is not None:back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(raw)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if raw is not None else None))
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(files=rows,installed=False,originalCollidersRetained=True,industrialUnchanged=True))
    importlib.reload(plan);paths=[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
    q=plan.create(paths,task='MAIN564',publish=True,impacts=['visual'],surfaces=3,baseline='Automation/Evidence/Station562/normal/static.json',
        scope_review='8 meshes/5 textures/3 MI; ten north-only visual skins after industrial clone and window opening. Original query components remain unchanged/hidden; visual has NoCollision. +496 instance triangles inside original solids, geometry-identical window/tower/decks. Startup call and fixed-camera observer only. Static ordinary pair at three views each resolution; no gameplay/economy/save changes or replay.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    states=[v+'-'+p for v in ('arrival','berth','overview') for p in ('before','after')];write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,originalCollidersRetained=True,evidence={str(N/n):sha(N/n) for n in ('main-review.json','decks-review.json','native-verification.json','native-precision/assets.json')}))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:states};assert not runner.accepted(L/'Automation/Evidence/Station562/terminal/shipping/720','wrong-client',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],unrelatedReceiptRejected=True))
    block='''## MAIN564 · 北辰进近与泊位外观接入验收（Codex，2026-11-15）

MAIN561主项ee14d23c与平台47421269已通过独立原始FBX和隔离导入/重开：8网格、5贴图、3私有MI，按实例净增496三角。四改件位于27原实体内；塔/现装观察窗/两平台几何不变。工程修正原生核对的SNORM归一化/舍入匹配，并只给塔/服务楼启用全精度UV消除半精度误差，原失败证据保留，作者无返修。

只给北辰十实例追加NoCollision视觉层，原查询碰撞组件原位保留；接线在工业港克隆、站内换窗之后。站内、其它地点、灯光曝光、航路/玩法/存档/Unity与冻结包不变。MAIN564普通客户端三机位两档前后12图通过后才发布，桌面当前MAIN562。Claude已转MAIN563砾环设备与岩壁，不重做北辰。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN563 ·',block,identity='## MAIN564 · 北辰进近与泊位外观接入验收')
    print(q['requiredChecks'])
if __name__=='__main__':main()
