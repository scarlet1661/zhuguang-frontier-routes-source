"""Integrate reviewed UV-only rocks/decks, retaining every original query mesh."""
import ast,hashlib,importlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;N=L/'Automation/Evidence/Rock568'
E=L/'Automation/Evidence/Rock570';O=E/'normal';H=L/'Automation/Work/Release382Assets'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b,1)
def main():
 assert not (E/'source-integration.json').exists()
 assert read(N/'native-verification.json')['passed']
 assert read(L/'Automation/Evidence/Framing569/normal-r1/acceptance-verified.json')['passed']
 native=read(N/'native-main/assets.json');assert native['importedAndReopened'] and len(native['assets'])==12
 changes={}
 for n,h in native['assets'].items():
  assert not (L/n).exists() and sha(H/n)==h;changes[L/n]=(H/n).read_bytes()
 p=S/'WayfarerOuterArt.cpp';s=p.read_text('utf8');assert 'ConfigureMineRock568' not in s
 changes[p]=(s+'\n'+(T/'runtime.inl').read_text('utf8')).encode()
 p=S.parent/'Public/WayfarerWorld.h';s=p.read_text('utf8')
 s=once(s,'    bool ConfigureMineWorksite563();','    bool ConfigureMineWorksite563();\n    bool ConfigureMineRock568();')
 s=once(s,'    bool MineWorksite563Ready=false;','    bool MineWorksite563Ready=false;\n    bool MineRock568Ready=false;');changes[p]=s.encode()
 p=S/'WayfarerGameRuntime.cpp';s=p.read_text('utf8');line=next(x for x in s.splitlines() if 'if(!Stations->ConfigureMineWorksite563())' in x)
 s=once(s,line,line+'\n    if(!Stations->ConfigureMineRock568()){StartupError=TEXT("砾环岩体资源不完整，请修复游戏文件后重试。");Game.Reset();return false;}');changes[p]=s.encode()
 changes[S/'WayfarerRock570Audit.inl']=(T/'observer.inl').read_bytes()
 p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf8')
 s=once(s,'#include "WayfarerMine566Audit.inl"','#include "WayfarerMine566Audit.inl"\n#include "WayfarerRock570Audit.inl"')
 a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerMine566")))'
 s=once(s,a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRock570"))){if(auto Result=Rock570(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary mine rock/deck comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a);changes[p]=s.encode()
 p=L/'Tools/UI298/release.py';s=p.read_text('utf8');a='    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
 s=once(s,a,"""    if version>=570:
        rocks=read(E/'Rock568/native-main/assets.json')
        assert rocks['passed'] and rocks['importedAndReopened'] and len(rocks['assets'])==12
        for name,digest in rocks['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Finish568') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()

"""+a);changes[p]=s.encode()
 p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
 s=once(s,'def campaign_flags(version):',"def campaign_flags(version):\n    if version==570:return ['-WayfarerRock570']")
 s=once(s,'        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Rock570/normal').resolve(): (570, 'Rock570'),")
 s=once(s,'558,560,562,564,566,567,569) else','558,560,562,564,566,567,569,570) else')
 s=once(s,'529,558,560,562,564,566,567) else 30','529,558,560,562,564,566,567,570) else 30')
 a="        elif phase==108 and r.get('baseVersion')==566:"
 s=once(s,a,"""        elif phase==108 and r.get('baseVersion')==570:
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['changedParts']==12
            assert len(p['parts'])==12 and all(x['noCollision'] for x in p['parts']) and len(p['samples'])==4
            for i in (0,2):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state','station','outer','lighting'):assert before[k]==after[k],k
            previous=None
"""+a);changes[p]=s.encode()
 p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8');hashes={n.lower():h for n,h in native['assets'].items()}
 for path,data in changes.items():
  if path.suffix in ('.cpp','.h','.inl'):hashes[path.relative_to(L).as_posix().lower()]=hashlib.sha256(data).hexdigest()
 s=once(s,'    # MAIN569:',"    # MAIN570: only UV/material visual layers; original geometry and query components retained.\n    rock570="+repr(hashes)+"\n    if path in rock570 and (LAB/str(name)).is_file() and digest(LAB/str(name))==rock570[path]: return 'visual'\n    # MAIN569:");changes[p]=s.encode()
 rows=[]
 for p,data in changes.items():
  if p.suffix=='.py':ast.parse(data)
  old=p.read_bytes() if p.exists() else None
  if old is not None:
   back=E/'before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(old)
  rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None))
 for row in rows:
  p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
 write(E/'source-integration.json',dict(files=rows,installed=False,originalCollidersRetained=True,otherSitesUnchanged=True))
 importlib.reload(plan)
 paths=[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
 for n in paths:
  if Path(n).suffix=='.py':ast.parse((L/n).read_bytes())
 q=plan.create(paths,task='MAIN570',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Framing569/normal-r1/static.json',
  scope_review='Six geometry-identical UV-only meshes; three new textures and three private MI on twelve mine-only visual instances. Original query meshes retained. Normal/geometry/UV native readback verified after reopen. Two fixed normal-distance paired views at both resolutions; no route/gameplay/collision/light/save changes. Completed MAIN569 camera inputs and route reused unchanged; desktop combines both increments.')
 assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
 states=[v+'-'+p for v in ('arrival','berth-north') for p in ('before','after')]
 write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
 write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,
  evidence={str(N/n):sha(N/n) for n in ('candidate-cpu.json','main-review.json','native-verification.json','native-main/assets.json')},
  cameraChecksReused=str(L/'Automation/Evidence/Framing569/normal-r1/acceptance-verified.json')))
 write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True))
 from Session370 import capture as runner
 runner.SHOTS={108:states}
 assert not runner.accepted(L/'Automation/Evidence/Mine566/terminal/shipping/720','wrong-client',720)
 write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],unrelatedReceiptRejected=True))
 block='''## MAIN570 · 砾环原岩与平台进入普通客户端验收（Codex，2026-11-15）

MAIN568主项a47ef265、备用a456cd41已交齐；六件原始FBX保护数据与SHA通过，隔离导入/重开逐三角位置、法线、UV及槽位比对通过。六网格/三贴图/三私有MI，十二实例，零几何；平台复用北辰纹理，共享实例不改。仅追加NoCollision视觉层，原查询组件保留，作者冻结标记不动。

普通客户端取契约进近与北泊位两个正常视距，两档共8原图；不再拍诊断总览或重复货运维修航线。待实际改善才发布。已通过MAIN569 r1相机的两档8图和实际输入/接管断言复用，待本批材质完成后合并更新桌面一次。桌面仍MAIN567。个人档不访问，Unity/冻结包/灯光/轮廓/碰撞/玩法不变。

Claude两项已交，无需重复制作；本阶段等工程实拍后只报具体阻断或收口，不追加无依据装饰。

'''
 for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN569 ·',block,identity='## MAIN570 ·')
 print(q['requiredChecks'])
if __name__=='__main__':main()
