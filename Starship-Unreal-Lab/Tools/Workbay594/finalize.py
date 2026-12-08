"""Record installed identities and update only the current shared-log section."""
import sys
from prepare import L,E,read,sha,write
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
O=E/'normal';I=read(O/'installed.json');P=read(L/'Automation/Evidence/Pump592/desktop-installation.json')
assert I['installed'] and read(E/'asset-installation.json')['installed']
exe=read(O/'plan.json')['normalExecutableSHA'];assert sha(__import__('pathlib').Path(P['executable']))==exe
for link in P['links']:assert sha(__import__('pathlib').Path(link['path']))==link['sha256']
D=dict(P,priorReceipt=str(L/'Automation/Evidence/Pump592/desktop-installation.json'),programReceipt=str(O/'installed.json'),version=594,executableSha256=exe)
write(E/'desktop-installation.json',D)
p=L/'Docs/ArtContracts/ART-FUT-DETAIL-03-workbay-main594-review.json';q=read(p);q['installed']=True;q['installation']=dict(assets=str(E/'asset-installation.json'),desktop=str(E/'desktop-installation.json'));write(p,q)
write(E/'progress.json',dict(task='MAIN594',status='installed-accepted',desktop=594,goalComplete=False,next='P4 independent reuse; MAIN595 tools and wheel author candidate.'))
block='''## MAIN594 · 后壁诊断板验收收口与桌面发布（Codex，2026-11-17）

冻结DETAIL03 P3（6fc7b14e）15件已通过普通720/1080两站位八张同版原图。面板内框、工具板边框和黄色夹具收边可辨，19个私有资产与普通客户端06387851已发布桌面MAIN594。快捷方式字节和旧UserDir不变，原MAIN592程序保留回退；未访问个人档，Unity和冻结包保持。编辑器模块仍MAIN507，分发ZIP仍MAIN300，未冒称同步。

MAIN212未变几何证据复用；原生导入重开60组新旧数据与54组当前邻件核对通过。实际运行15组件原绑定/零覆盖材质/NoCollision守卫通过，45组三LOD真实渲染切线通过。相机/曝光/组件变换/其它网格材质/会话数据保持；不重测经济、航次或旧柜体。代表图出现LOD0/1，未声称动态LOD或完整性能验收。

MAIN593完整映射已收，39件来源/117LOD引用与当前资产一致，未发现阻断；无需作者返修、重渲或重包。两块DC/24背板局部后退0.6cm保留记录，代表图下部裁切，未把可见部分无新增遮挡写成整块文字贴合修复。WorkbayB没有已变化遮挡物烘焙残影；条件升级件未进旧AO的限制保留。P4仍未安装，独立后续验收。

回执ArtContracts/ART-FUT-DETAIL-03-workbay-main594-review.json；证据Workbay594/{native-verification,contacts,author-map-review}.json；原图Workbay594/originals-for-claude.json。四把工具与手轮本体仍是原件，正常视距圆管感转MAIN595新主备；已验泵、柜体、板框不再打磨，MAIN577长期目标继续。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(p,'## MAIN594 · 后壁诊断板候选隔离准备','## MAIN593 · 后壁与货舱旧候选复用边界',block)
p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();old='MAIN593交Claude整理冻结P3后壁15件与P4货舱24件的当前复用边界，不重新造资源；学校两批留档，完整质感目标继续。'
new='MAIN593映射已交并核对通过。P3后壁15件原生/普通两档八图验收，19私有资产与桌面MAIN594已安装；板框和工具夹层次可辨，工具本体未改。P4货舱24件仍待独立工程验收；MAIN595只派未处理的四把工具与手轮材料。学校两批留档，完整质感目标继续。'
assert raw.count(old.encode())==1;md.atomic_write(p,raw.replace(old.encode(),new.encode(),1),expected=raw)
print('MAIN594 installed identities and scoped logs recorded; personal profile not accessed.')
