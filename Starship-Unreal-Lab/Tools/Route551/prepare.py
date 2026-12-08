import ast,hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Route551';O=E/'normal';R=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow import plan,shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (O/'acceptance-plan.json').exists()
    changes={}
    probe=(L/'Tools/Quantum546/probe.inl').read_text('utf-8').replace('Quantum546','Route551')
    probe=probe.replace('   auto* D=It->Material();List Bodies;','   auto* D=It->Material();if(!D)continue;List Bodies;')
    changes[R/'WayfarerRoute551Audit.inl']=md.crlf(probe)
    p=R/'WayfarerPackageAudit.cpp';s=p.read_text('utf8');a='#include "WayfarerRoute527Audit.inl"';assert s.count(a)==1;s=s.replace(a,'#include "WayfarerRoute551Audit.inl"\n'+a);changes[p]=md.crlf(s)
    p=R/'WayfarerRoute527Audit.inl';s=p.read_text('utf8')
    a=' const bool QuantumOnly=';assert s.count(a)==1;s=s.replace(a,' const bool Inspect551=FParse::Param(FCommandLine::Get(),TEXT("WayfarerRoute551"));\n static TMap<FString,TArray<double>> Timings551;static double PreviousWall551=0;\n'+a)
    a=' auto End=[&](bool OK){return Make(';assert s.count(a)==1
    s=s.replace(a,' auto End=[&](bool OK){List TimingRows;for(auto& Pair:Timings551){auto Values=Pair.Value;Values.Sort();if(Values.Num()>0)TimingRows.Add(V(Make({{"phase",Pair.Key},{"frames",Values.Num()},{"medianMs",Values[Values.Num()/2]},{"p95Ms",Values[FMath::Min(Values.Num()-1,int(Values.Num()*.95))]},{"maxMs",Values.Last()}})).Data);}\n return Make(')
    a='  {"samples",Images},{"transitions",Transitions},{"loadedState",Loaded},{"finalState",Clone(G.Session.Data())},';assert s.count(a)==1
    s=s.replace(a,'  {"samples",Images},{"transitions",Transitions},{"nativeProjectionFrames",Route551Frames},{"frameTimes",TimingRows},{"loadedState",Loaded},{"finalState",Clone(G.Session.Data())},')
    a=' const auto S0=G.TransitPresentation();';assert s.count(a)==1
    s=s.replace(a,a+'\n if(Inspect551){const double Now=FPlatformTime::Seconds();if(PreviousWall551>0)Timings551.FindOrAdd(S0.Phase).Add((Now-PreviousWall551)*1000.);PreviousWall551=Now;}')
    a='  ShotPath=Directory/(Name+TEXT(".png"));';assert s.count(a)==1;s=s.replace(a,'  if(Inspect551)ArmRoute551(R,Pilot,Name);\n'+a);changes[p]=md.crlf(s)
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf8');a="        elif phase==108 and r.get('baseVersion') in (527,537):";assert s.count(a)==1;s=s.replace(a,"        elif phase==108 and r.get('baseVersion') in (527,537,551):")
    a="            assert p['samples'][1]['fx']['fxVisible']>0\n            previous=None\n" # leave framing observer unchanged
    a="            assert all(x['fx']['fxVisible']>0 for x in p['samples'][2:4])\n";assert s.count(a)==1;s=s.replace(a,a+"            if r.get('baseVersion')==551:\n                assert len(p['nativeProjectionFrames'])==6 and len(p['frameTimes'])>3\n                assert all(x['postActorTick'] and x['references'] for x in p['nativeProjectionFrames'])\n")
    a='def campaign_flags(version):\n';assert s.count(a)==1;s=s.replace(a,a+"    if version==551:return ['-WayfarerRoute527','-WayfarerRoute551']\n")
    a='        normal_roots = {\n';assert s.count(a)==1;s=s.replace(a,a+"            (LAB/'Automation/Evidence/Route551/normal').resolve(): (551, 'Route551'),\n")
    a='542,544,545,546,548,549,550)';assert s.count(a)==1;s=s.replace(a,'542,544,545,546,548,549,550,551)');changes[p]=s.encode()
    for p,b in changes.items():
        if p.exists():
            back=E/'before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(p.read_bytes())
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    names=sorted({p.relative_to(L).as_posix() for p in changes}|{p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*.py')})
    q=plan.create(names,task='MAIN551',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Identity550/normal/static.json',scope_review='Engineering-only observer, production visuals identical to installed MAIN550. One existing synthetic C03 haven-to-meadow voyage, six established phase/view images per resolution. Read post-actor camera/body material values and frame durations, no camera/light/route changes or GPU capture pass. Candidate used for diagnosis, not automatically installed. No author rework without evidence.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    names=[a+'-'+b for a in ('depart','quantum','approach') for b in ('cockpit','exterior')];write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in names])
    for p in [*Path(__file__).parent.glob('*.py'),L/'Tools/Session370/capture.py']:ast.parse(p.read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    write(E/'scope.json',dict(productionUnchanged=True,desktopVersion=550,observerOnly=True,goal='Resolve pending celestial edge/readout observations; collect representative continuous-voyage frame times. Do not infer performance on every machine.'))
    block='''## MAIN551 · 同航程原生投影与画面稳定性观察（Codex，2026-11-15）

MAIN550已发布，Claude型号涂装无返修。继续长期目标第4/6阶段：只加显式观察器，复用启明→麦穗既有C03自然时间航线、离港/量子/进近两视角；在截图帧PostActorTick读实际相机、天体四角投影与材质参数，记录分段帧时。用于确认背景细条是否为合法天体边缘、动态读数残影；不先改特效或模型。六图/档，生产视觉/航路/数据保持MAIN550，不重复旧专项。通过诊断再决定最小修复，纯观察器不单独替换桌面。个人档/Unity/冻结包不动，无OS窗口输入。Claude等待具体实拍缺陷，不重复涂装、纹理或清单。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN550 · 红隼型号涂装源审阅与隔离纹理导入',block,identity='## MAIN551 · 同航程原生投影与画面稳定性观察')
    print(q['requiredChecks'])
if __name__=='__main__':main()
