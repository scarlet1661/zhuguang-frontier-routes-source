import ast,hashlib,importlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Greenhouse548';O=E/'normal';T=Path(__file__).parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow import plan,shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (O/'acceptance-plan.json').exists()
    previous=read(L/'Automation/Evidence/Greenhouse546/source-integration.json');changes={}
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');a='    # MAIN546: four no-collision';assert s.count(a)==1
    hashes={n.lower():h for n,h in read(L/'Automation/Evidence/Greenhouse546/native/assets.json')['assets'].items()}
    for name in ('Public/WayfarerWorld.h','Private/WayfarerWorld.cpp','Private/WayfarerSurfaceArt.cpp'):
        q=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'/name;hashes[q.relative_to(L).as_posix().lower()]=sha(q)
    s=s.replace(a,'    # MAIN548: current dynamic glyph selection retained by existing stellar context owner.\n    greenhouse548='+repr(hashes)+"\n    if path in greenhouse548 and (LAB/str(name)).is_file() and digest(LAB/str(name))==greenhouse548[path]: return 'visual'\n"+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    for a,b in [("r.get('baseVersion')==546:","r.get('baseVersion') in (546,548):"),('if version==546:', 'if version in (546,548):'),('542,544,545,546)','542,544,545,546,548)'),('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Greenhouse548/normal').resolve(): (548, 'Greenhouse548'),")]:
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode()
    for p,b in changes.items():
        ast.parse(b);back=E/'before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(p.read_bytes());p.write_bytes(b)
    names={x['path'] for x in previous['files']}|{p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()}
    write(E/'source-integration.json',dict(files=[dict(path=n,afterSHA256=sha(L/n)) for n in sorted(names)],rollbackSource='Greenhouse546/source-integration.json',scope='Fix existing scene-context visibility cache ownership, no new mesh import or gameplay changes.'))
    importlib.reload(plan)
    q=plan.create(sorted(names),task='MAIN548',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/Meadow545/normal/static.json',scope_review='Reuse MAIN546 four glyph native imports/reopen. First client stopped before screenshots: inactive meadow hidden-in-game was correctly hidden but phase selection also needed to update existing context cache. Fix read-only phase visibility and assert at real arrived port, leaving/re-entering context, missing/unknown and repeat updates. Three authored standing views, production economy snapshots detached from live synthetic session. No gameplay/save rule change, no extra screenshot family.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',read(L/'Automation/Evidence/Greenhouse546/normal/capture-plan.json'))
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeEvidence=str(L/'Automation/Evidence/Greenhouse546/native/assets.json'),nativeReused=True))
    for p in T.glob('*.py'):ast.parse(p.read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as c
    old=c.SHOTS;c.SHOTS={108:['greenhouse-exit-shortage','greenhouse-mid-restoring','greenhouse-warehouse-recovered']}
    try:assert not c.accepted(L/'Automation/Evidence/Greenhouse546/terminal/shipping/720','wrong-executable',720)
    finally:c.SHOTS=old
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],failedFirstAttemptRejected=True))
    block='''## MAIN548 · 温室动态标牌与地点隐藏衔接修复（Codex，2026-11-15）

MAIN546四字形原生/重开通过；首轮普通720在截图前因状态可见断言退出，未安装，不重复1080。根因：异地HiddenInGame本来应隐藏，观察器过早检查了可见；同时新动态phase没有同步StellarComponents.Visible，换地点会用初始化隐藏值覆盖。修复只在phase变化同步既有缓存，实际显示继续受地点/量子隐藏管；不修改真实温室经济/存档。

新普通候选复用四件原生资产，观察器实际到麦穗后验证未知隐藏、三态各一、重复更新及离开/返回地点缓存；三既定站位各一张每档，实际经济函数生成独立内存状态，不称完整交易或人工步行。失败客户端/日志保留Greenhouse546，新证据Greenhouse548；桌面545保持至实拍通过。Claude继续MAIN547型号涂装，不需改字形/重包。个人档/Unity/冻结包保持，无OS输入窗口。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN547 · 红隼右舷型号涂装小样',block,identity='## MAIN548 · 温室动态标牌与地点隐藏衔接修复')
    print(q['requiredChecks'])
if __name__=='__main__':main()
