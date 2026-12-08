"""Close the bounded rock/deck goal only after ordinary pictures and desktop install."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];A=L.parent/'Starship-Interior'
E=L/'Automation/Evidence/Rock570';N=L/'Automation/Evidence/Rock568'
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
read=lambda p:json.loads(p.read_bytes())
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
 assert read(E/'normal/installed.json')['installed'] and read(E/'normal/acceptance-verified.json')['passed']
 assert read(E/'desktop-installation.json')['version']==570
 target=L/'Docs/ArtContracts/ART-WORLD-13-belt-mine-rocks-main570-review.json';assert not target.exists()
 root=A/'artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1'
 r=dict(task='MAIN570',authorTask='MAIN568',status='accepted',
  packages=[dict(path=str(root/name),sha256sums=ref(root/name/'SHA256SUMS.txt')['sha256'],authorRework=[]) for name in ('candidate-rocks-p0','candidate-decks-p0')],
  engineeringVerification=dict(unrealVerified=True,gpuVerified=True,installed=True,authorFlagsUnchanged=True),
  evidence=[ref(N/n) for n in ('candidate-cpu.json','main-review.json','native-verification.json','native-main/assets.json')],
  ordinary=ref(E/'normal/acceptance-verified.json'),observations=ref(E/'visual-observations.json'),
  originals=ref(E/'originals-for-claude.json'),desktop=ref(E/'desktop-installation.json'),
  scope=dict(instances=12,meshes=6,newTextures=3,privateMI=3,addedTriangles=0,currentOriginals=8,resolutions=[720,1080],textureMiBEstimate=10.67),
  integration=dict(privateAssets='/Game/World428/Finish568',originalQueryCollidersRetained=True,fullPrecisionUV=True),
  rollback=dict(program=str(E/'normal/rollback-567-program'),sourceChanges=str(E/'source-integration.json'),originalAssetsRetained=True),
  protection=dict(personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,collisionChanged=False,lightsChanged=False,exposureChanged=False,gameplayChanged=False,osInput=False),
  cameraIncrement=dict(evidence=ref(L/'Automation/Evidence/Framing569/normal-r1/acceptance-verified.json'),change='K01 default orbit 31m -> 43m; C03 and manual controls unchanged',previousFailurePreserved=str(L/'Automation/Evidence/Framing569/terminal/shipping/720')),
  limits=read(E/'visual-observations.json')['limits']+['Editor binaries and distribution ZIP not rebuilt.'],
  next='MAIN568主备均收口；无需作者返工、重渲或重包，不自动扩展下一制作范围。',goalComplete=True)
 target.write_bytes((json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode())
 block='''## MAIN570 · 砾环原岩与平台通过，合并取景改善更新桌面（Codex，2026-11-15）

MAIN568原岩a47ef265/平台a456cd41通过并发布。六网格仅UV/切线改变，原几何与作者法线保留；隔离导入重开、逐三角原生位置/法线/UV/槽位通过，六网格/三贴图/三私有MI、十二实例，零新增三角。平台复用北辰纹理，原查询碰撞原位保留。两档进近与北泊位共8张同机位原图已直接审阅，具体收益和限制见Rock570/visual-observations.json。

合并已验MAIN569 r1红隼默认外视31m→43m；雪鸮、缩放/拖动/Home、暂停与X/C接管保持，相关普通两档8图和输入证据直接复用。首轮观察器Map未初始化的退出3失败保留，修复仅在验收代码。相机拉远能留出环境空间，不宣称目的地始终在视轴中。

桌面已更新MAIN570，快捷方式目标/字节及原存档参数保持，程序回退normal/rollback-567-program。个人档未访问，Unity、作者冻结包、轮廓/碰撞/照明/玩法不变，测试已退出。MAIN568阶段目标完成；不重开MAIN562–567已过内容。原图/SHA见Rock570/originals-for-claude.json；回执ART-WORLD-13-belt-mine-rocks-main570-review.json。

给Claude：两包无作者返修、重渲或重包；按上述原图索引只读引用，保持冻结，不追加装饰。N374-01仍随下一次实际UI-11。

'''
 for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):
  md.replace_section(p,'## MAIN570 ·','## MAIN569 ·',block)
 p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();s=raw.decode();lines=s.splitlines()
 lines[0]='当前阶段：MAIN568砾环原岩与平台目标完成，MAIN570桌面已发布（含MAIN569红隼取景）；MAIN559五阶段完成状态不变。'
 for i,line in enumerate(lines):
  if line=='| 主项原岩、备用平台候选 | 等待作者交付；作者标记均应false |':lines[i]='| 主项原岩、备用平台候选 | a47ef265 / a456cd41已通过，作者冻结标记保持false |'
  elif line=='| 增量验收、隔离导入/重开 | 候选到齐后进行 |':lines[i]='| 增量验收、隔离导入/重开 | 六网格逐三角位置/法线/UV/槽位通过；三贴图/三私有MI |'
  elif line=='| 普通两档对照、安装/拒装及桌面收口 | 未进行；当前桌面MAIN567保持 |':lines[i]='| 普通两档对照、安装/拒装及桌面收口 | 两机位两档8原图通过，MAIN570桌面已更新；原查询碰撞保持 |'
 md.atomic_write(p,md.crlf('\n'.join(lines)+'\n'),expected=raw)
 print('MAIN568 goal complete; MAIN570 desktop and art acceptance recorded.')
if __name__=='__main__':main()
