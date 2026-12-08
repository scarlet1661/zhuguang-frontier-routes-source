"""Stage reviewed north-only path replacements; preserve industrial and old assets."""
import ast,hashlib,importlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Station560';O=E/'normal';T=Path(__file__).parent
N=L/'Automation/Evidence/Station559';H=L/'Automation/Work/Release382Assets';S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
from capture import STATES
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-integration.json').exists()
    native=read(N/'native-signs/assets.json');assert native['passed'] and native['importedAndReopened'] and len(native['assets'])==27
    main,signs=read(N/'main-review.json'),read(N/'signs-review.json');assert main['passed'] and signs['passed']
    changes={}
    for n,h in native['assets'].items():
        p=L/n;assert not p.exists() and sha(H/n)==h;changes[p]=(H/n).read_bytes()
    p=L/'Content/Station434/Data/assembly.json';before=p.read_bytes();assert sha(p)==main['baselineAssemblySHA']
    original=read(p);after=json.loads(before)
    paths={r['instance']:r['suggestedAsset'] for r in main['rows']}
    paths.update({r['instance']:r['candidate']['suggestedAsset'] for r in signs['rows']});assert len(paths)==15
    for row in after['pieces']:
        if row['id'] in paths:row['asset']=paths[row['id']]
    assert after['contacts']==original['contacts'] and len(after['pieces'])==24
    for a,b in zip(original['pieces'],after['pieces']):assert {k:v for k,v in a.items() if k!='asset'}=={k:v for k,v in b.items() if k!='asset'}
    changes[p]=(json.dumps(after,ensure_ascii=False,indent=2)+'\n').encode()
    changes[L/'Content/Station434/Data/assembly-before559.json']=before
    changes[S/'WayfarerStation560Audit.inl']=(T/'observer.inl').read_bytes().replace(b'Map Station559(',b'Map Station560(')
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf8');a='#include "WayfarerHangar558Audit.inl"';assert s.count(a)==1
    s=s.replace(a,a+'\n#include "WayfarerStation560Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerHangar558")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerStation560"))){if(auto Result=Station560(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary north interior comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf8');a='    originals={f:f.read_bytes() if f.exists() else None for f in changes}';assert s.count(a)==1
    s=s.replace(a,'''    if version>=560:
        north=read(E/'Station559/native-signs/assets.json')
        assert north['passed'] and north['importedAndReopened'] and len(north['assets'])==27
        for name,digest in north['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','Station434','Finish559') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()
        for name in ('assembly.json','assembly-before559.json'):
            changes[HOST/'Content/Station434/Data'/name]=(LAB/'Content/Station434/Data'/name).read_bytes()

'''+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
    pairs=[('def campaign_flags(version):',"def campaign_flags(version):\n    if version==560:return ['-WayfarerStation560']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Station560/normal').resolve(): (560, 'Station560'),"),
      ('550,551,552,553,554,555,558) else','550,551,552,553,554,555,558,560) else'),
      ('frame_cap = 10 if version in (513,514,515,517,519,522,526,529,558)','frame_cap = 10 if version in (513,514,515,517,519,522,526,529,558,560)'),
      ("        elif phase==108 and r.get('baseVersion')==558:","""        elif phase==108 and r.get('baseVersion')==560:
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['changedParts']==15
            assert len(p['parts'])==15 and all(x['noCollision'] for x in p['parts']) and len(p['samples'])==6
            for i in (0,2,4):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state','station','lighting'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion')==558:""")]
    for a,b in pairs:assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode()
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf8');a='    # MAIN558: exact';assert s.count(a)==1
    hashes={n.lower():h for n,h in native['assets'].items()}
    for n in ('Content/Station434/Data/assembly.json','Content/Station434/Data/assembly-before559.json'):hashes[n.lower()]=hashlib.sha256(changes[L/n]).hexdigest()
    s=s.replace(a,'    # MAIN560: exact native-reviewed north visual meshes and asset-path-only assembly.\n    station560='+repr(hashes)+"\n    if path in station560 and (LAB/str(name)).is_file() and digest(LAB/str(name))==station560[path]: return 'visual'\n"+a,1);changes[p]=s.encode()
    rows=[]
    for p,b in changes.items():
        if p.suffix=='.py':ast.parse(b)
        prior=p.read_bytes() if p.exists() else None;back=E/'before'/p.relative_to(L)
        if prior is not None:back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(prior)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if prior is not None else None,rollback=str(back) if prior is not None else 'remove new private file'))
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(files=rows,desktopInstalled=False,industrialAssemblySHA=sha(L/'Content/Industrial495/Data/assembly.json'),scope='Only 15 north visual paths. Original contacts, services, lights, industrial assembly and shared assets unchanged.'))
    paths=[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
    importlib.reload(plan)
    scope='Eleven meshes (+576 triangles inside original 47 solids) and three geometry-identical UV sign variants imported/reopened. 15 north-only assembly asset paths; all 34 contact boxes, poses, industrial table, services, lights/exposure/gameplay unchanged. Three fixed camera pairs per resolution at 10FPS; no transactions. Reuse MAIN558 and Station434 native baseline. No cargo/flight/repair replay.'
    q=plan.create(paths,task='MAIN560',publish=True,impacts=['visual'],surfaces=3,baseline='Automation/Evidence/Hangar558/normal/static.json',scope_review=scope)
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in STATES])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,insideOriginalSolids=True,geometryOnlyOrProtected=True,evidence={str(N/n):sha(N/n) for n in ('main-review.json','signs-review.json','native-main/assets.json','native-signs/assets.json')}))
    for p in T.glob('*.py'):ast.parse(p.read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:STATES};assert not runner.accepted(L/'Automation/Evidence/Hangar558/terminal/shipping/720','unrelated-client',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],unrelatedReceiptRejected=True))
    block='''## MAIN560 · 北辰站内主项与导向普通客户端验收（Codex，2026-11-15）

MAIN559主项f6f1f9ff（40文件）与导向7f361847（23文件）交齐。独立原始FBX检查：主项11件新增576三角，47个原实体内包含；地面复用MAIN430两件UV变体，三块导向只改UV/切线。14网格、7贴图、6私有MI隔离NullRHI导入与重开通过，实际三角、槽/材质、逐角点坐标/UV/法线一致。共享资产、原34碰撞盒、门、玻璃、服务、灯光及工业港均保持。

正式源码只增加固定机位观察入口；北辰装配15行改私有路径、保留原表。普通MAIN560候选以独立北辰合成档拍入口/大厅/回望三机位720/1080前后12图；10FPS、零OS窗口/输入。图上有明确收益才更新桌面MAIN558。作者包与个人档/Unity不动，不重做已过玩法。当前已接线、待编译和普通实拍，尚未发布；工程占用Tools/Station559与Station560证据。Claude本阶段主项和备用已齐，无需重复制作，后续按长期目标锁范围后派工。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN559 ·',block,identity='## MAIN560 · 北辰站内主项与导向普通客户端验收')
    print(q['requiredChecks'])
if __name__=='__main__':main()
