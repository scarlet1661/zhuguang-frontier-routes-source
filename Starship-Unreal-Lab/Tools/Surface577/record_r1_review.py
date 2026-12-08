"""Stop the two-attempt rock proposal; accept only the visible equipment benefit."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Surface577';O=E/'normal-r1'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Workflow import handoff,shared_markdown as md
from Surface577.check_r1 import metrics
read=lambda p:json.loads(p.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
identity=read(O/'plan.json')['normalExecutableSHA'];images=[]
for h in (720,1080):
 r=read(O/f'client{h}.json');assert r['passed'] and r['pid'] is None and r['sha256']==identity
 out=Path(r['output']);metrics(read(out/'phase-108.json')['presentationMetrics'])
 for p in sorted(out.glob('*.png')):images.append(dict(height=h,state=p.stem,path=str(p),sha256=sha(p),sourceReceipt=str(O/f'client{h}.json')))
assert len(images)==12
observed=dict(passed=False,directlyInspected=True,sha256=identity,images=images,runtimeFlowPassed=True,
 motherRock=dict(accepted=False,attemptsUsed=2,stop=True,reason='P1 small folded facets are reduced, but P2 has pervasive regular brush-like streaks on both approach and berth walls. Added texture clarity alone does not establish convincing natural rock.'),
 equipment=dict(accepted=True,reason='At ordinary berth distance in both resolutions, cross braces, a hopper collar and connected feet visibly replace the isolated thin legs. Original query assets and bounds retained.',pendingFinalRelease=True),
 installed=False,desktopVersionRetained='MAIN576 r3')
write(E/'visual-observations-r1.json',observed)
write(E/'originals-r1-for-claude.json',dict(task='MAIN577 r1',ordinaryClient=True,sha256=identity,images=images,visualAccepted=False,syntheticSave=True,
 visualReview=str(E/'visual-observations-r1.json'),equipmentAccepted=True))
for folder,pkg,accepted,name in [('revision','ART-WORLD-14-belt-environment-v1/candidate-surface-p2',False,'ART-WORLD-14-surface-main577-final-review.json'),
 ('connections','ART-WORLD-11-belt-mine-worksite-v1/candidate-connections-p1',True,'ART-WORLD-11-connections-main577-review.json')]:
 p=handoff.ART/pkg;receipt=L/'Docs/ArtContracts'/name
 write(receipt,dict(package=str(p),packageSha256sums=sha(p/'SHA256SUMS.txt'),unrealVerified=True,gpuVerified=accepted,installed=False,
  decision='Accepted visual benefit; retain original query components; publish in equipment-only candidate' if accepted else 'Stopped after two attempts; do not install or request a third texture iteration',
  status='Native/visual accepted; final release pending' if accepted else 'Native passed; visual rejected; two-attempt stop',
  allowedNext='Queued K01 upper fore-hull and shoulder read-only backup; no repeat rock/equipment package',
  evidence=str(E/'originals-r1-for-claude.json'),scope=observed['equipment' if accepted else 'motherRock'],
  authorNext='Continue already assigned K01 upper fore-hull and read-only shoulder backup. No rock repackage or new renders.'))
 handoff.record(p,sha(p/'SHA256SUMS.txt'),receipt=receipt)
block='''MAIN577 工程补充 N577-07：母岩第二次贴图candidate-surface-p2（be467032）已隔离导入重开；原生顶点/索引/法线/UV与p1逐数组相同，不重复几何检查。两设备candidate-connections-p1（2b97f8ca）原生616/972三角及原面保持通过；旧破碎机小UV焊接差异与原已装缓冲一致，新面仍按严格源UV核对，不放宽新面标准。

普通MAIN577 r1（f2f19386）720/1080自然北辰→砾环及12张同机位原图完成，原设备query、碰撞和实际到港通过，两个客户端退出。实拍结论分开：母岩碎折纹下降但出现整面均匀刷纹，岩性收益不足，两试停止、不安装、不要求第三次返修；设备料斗圈梁、斜撑和支脚在正常靠泊视距可辨，通过，工程拆出设备单独发布，不把失败母岩混入桌面。回执surface-main577-final-review / connections-main577-review，原图与SHA见Surface577/originals-r1-for-claude.json。桌面目前仍MAIN576 r3。

Claude继续已经开工的ART-K01-01-hard-surface-main577主项与只读备用，不重复出母岩或设备包，不新增忙碌任务。现装母岩的旧质感限制保留，整体六方向目标仍active；存档、Unity、冻结包不动。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 md.insert_before(p,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,identity='MAIN577 工程补充 N577-07：')
p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();s=raw.decode('utf8')
s=s.replace('MAIN577契约已发，源码密度与相机已独立盘点，待作者新候选；原台地、通道、轮廓与旧query保护','母岩两次尝试均完成原生/普通两档验收，质感仍不足，停止不装；设备接合已通过，待设备独立发布；原台地、通道与旧query保持')
s=s.replace('仍未追加作者任务，实际改形深度按候选核定','N577-04已发完整契约，source-hard-surface-p1已开工；局部向内≤4cm且需实际邻件核对')
md.atomic_write(p,md.crlf(s),expected=raw)
print('Rock proposal stopped; equipment accepted for isolated final release; author proceeds with queued hull.')
