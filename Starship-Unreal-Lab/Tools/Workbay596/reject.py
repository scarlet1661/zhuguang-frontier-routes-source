"""Archive the scoped 720p evidence; reject P4 for insufficient visible benefit."""
import ast,sys
from pathlib import Path
from prepare import L,E,read,sha,write
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
from Workbay596.check_frames import STATES,metrics
assert sys.argv[1:]==['--reviewed']
O=E/'normal-r1';q=read(O/'acceptance-plan.json')
r=read(O/'client720.json');exe=read(O/'plan.json')['normalExecutableSHA']
assert r['passed'] and r['pid'] is None and r['sha256']==exe and not r['personalSaveAccessed'] and not r['osInput'] and r['nativeWindows']==0
folder=E/'terminal-r1/shipping/720';p=read(folder/'phase-108.json')['presentationMetrics'];metrics(p)
assert not (O/'client1080.json').exists() and not (E/'asset-installation.json').exists()
images=[dict(height=720,state=s,path=str(folder/(s+'.png')),sha256=sha(folder/(s+'.png')),sourceReceipt=str(O/'client720.json')) for s in STATES]
findings=[
    '720p冷链工位：新板内缘和接头分段可见，但主体主要是变暗；通风条仍接近黑色实条，正常视距没有足够明确的设备结构或材料收益。',
    '720p抬头管夹：管夹更黑，仍读成圆环；分层与连接细节未明显改善。冷链面板的细边不能支撑整批24件安装。',
    '同版普通客户端24件绑定/72组三LOD实际切线、相机/曝光/变换/其它网格材质及会话保护通过；这是技术兼容证据，不是观感通过。',
    '底部已载入通知在pipe-after前自然消失，属于一次性通知时长；不将该区域变化计为美术收益。']
limits=['只完成720p两机位四张普通前后图；收益门槛未过，1080p和发布取消。',
        '实际静态画面涉及LOD0/1/2，不宣称动态换档或完整性能测试。',
        'CPU/native/静态接触通过的结果保留复用，但本包不安装，不要求作者重渲/重包/无边界返修。']
write(O/'visual-review.json',dict(passed=False,technicalCapturePassed=True,directlyInspected=True,decision='reject-insufficient-normal-view-benefit',sha256=exe,images=images,findings=findings,limits=limits,actualLODs={s['file']:s['lods'] for s in p['samples']},desktopInstalled=False,personalSaveAccessed=False))
write(E/'originals-for-claude.json',dict(task='MAIN596',kind='ordinary Shipping originals; candidate not installed',exeSHA256=exe,images=images,findings=findings,limits=limits))
# Roll back only byte-identical changes owned by this stage. Preserve their exact
# tested source under evidence; leave every unrelated current edit untouched.
records=read(E/'release-integration.json')['files'];rollback=[]
for row in records:
    path=L/row['path'];assert path.resolve().is_relative_to(L.resolve())
    assert sha(path)==q['inputs'][row['path']],row['path']
    archive=E/'rejected-source'/row['path'];assert not archive.exists()
    if row['backup']:
        before=Path(row['backup']);assert sha(before)==row['beforeSHA256']
for row in records:
    path=L/row['path'];archive=E/'rejected-source'/row['path']
    archive.parent.mkdir(parents=True,exist_ok=True);archive.write_bytes(path.read_bytes())
    if row['backup']:
        path.write_bytes(Path(row['backup']).read_bytes());assert sha(path)==row['beforeSHA256']
        if path.suffix=='.py':ast.parse(path.read_bytes())
    else:
        assert path.name in ('WayfarerWorkbay596.h','WayfarerWorkbay596Audit.inl')
        path.unlink()
    rollback.append(dict(path=row['path'],testedSource=str(archive),restoredSHA256=row['beforeSHA256']))
assets=read(E/'native/assets.json')['assets'];assert all(not (L/n).exists() for n in assets)
D=read(L/'Automation/Evidence/Workbay594/desktop-installation.json')
assert sha(Path(D['executable']))==D['executableSha256']
assert all(sha(Path(link['path']))==link['sha256'] for link in D['links'])
write(E/'rejection.json',dict(decision='not-installed',rollback=rollback,desktopVersion=594,desktopExeSHA256=D['executableSha256'],shortcutsUnchanged=True,productionAssetsChanged=False,personalSaveAccessed=False,frames1080NotRun=True))
write(L/'Docs/ArtContracts/ART-FUT-DETAIL-03-workbay-main596-review.json',dict(task='MAIN596',decision='P4-normal-view-benefit-insufficient-stop',package=read(E/'cpu.json')['package'],installed=False,unrealVerified=True,gpuVerified=False,authorFlagsUnchanged=True,findings=findings,limits=limits,evidence=str(O),originalsIndex=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json')),next='Keep desktop MAIN594; MAIN595 tools/wheel continues unchanged. No author P4 rebuild, render or repack requested.'))
write(E/'progress.json',dict(task='MAIN596',status='rejected-insufficient-benefit-selector-restored',desktop=594,goalComplete=False,next='MAIN595 tool and wheel candidate pending; no repeated P4 checks.'))
block='''## MAIN596 · 货舱冷链与上部管夹复用验收收口（Codex，2026-11-17）

冻结DETAIL03 P4（c23a7590）24件完成原生与普通720p两机位四图。结论：正常视距收益不足，停止、不安装、不追加1080。冷链板内缘与接头有少量分段，但主体主要变暗；管夹仍像黑色圆环，未明显减少塑料/圆管感。已恢复本轮正式选择器、封包入口及验收接线，桌面和正式资产保持MAIN594（06387851），快捷方式字节/旧UserDir不变；未访问个人档，Unity和冻结包不动。

MAIN212几何与MAIN593映射复用；原生导入重开96组源/三LOD回读、147组当前邻件、5组条件升级件关系通过。实际普通24组件/72组三LOD切线通过，相机/曝光/其它绑定/会话保持；静态代表图LOD0/1/2不冒称动态换档。首轮观察器残留15件断言已按包/选择器/实测24件修正，失败候选与源码保留；此前静态检查器两处相交关系误判同样保留，不改模型迎合检查。原载入通知在pipe-after前自然消失，不算美术差异。

回执ArtContracts/ART-FUT-DETAIL-03-workbay-main596-review.json；原图Workbay596/originals-for-claude.json，普通客户端20931cfe；拒装/恢复证据Workbay596/rejection.json。孤立资产与冻结包留档，不要求Claude返修、重渲或重包。Claude继续MAIN595四把工具/手轮材料原主备，目前只发现source-p0，没有冻结交付；本轮不重复派工。MAIN577长期目标继续。

'''
for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(path,'## MAIN596 · 货舱冷链与上部管夹复用验收','## MAIN595 · 四把维修工具及手轮材料',block)
path=L/'Docs/美术资源与优化清单.md';raw=path.read_bytes()
old='P4货舱24件仍待独立工程验收；MAIN595只派未处理的四把工具与手轮材料。'
new='P4货舱24件MAIN596原生及普通720兼容通过，但正常视距主要变暗、收益不足，拒装收口，不追加1080；正式选择器恢复，桌面仍MAIN594。MAIN595四把工具与手轮材料继续原主备，尚无冻结交付。'
assert raw.count(old.encode())==1;md.atomic_write(path,raw.replace(old.encode(),new.encode(),1),expected=raw)
print('MAIN596 rejected for insufficient benefit; original source restored; desktop594 and shortcuts verified unchanged.')
