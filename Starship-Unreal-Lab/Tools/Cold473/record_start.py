import json,sys,hashlib
from pathlib import Path
L=Path(__file__).resolve().parents[2];ART=L.parent/'Starship-Interior';E=L/'Automation/Evidence/Cold473'
sys.path[:0]=[str(L/'Tools/Workflow')]
import handoff,shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
p=ART/'artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p9-gear-material'
h='10b9936cf360891feb4b7dc822fb33a91ff96acb1b233920c423c47d9022415d'
entries=handoff.verify(p,h)
receipt=L/'Docs/ArtContracts/ART-SHIP-C03-gear-material-main473-review.json'
save(receipt,dict(task='MAIN473',packageSha256sums=h,totalFiles=len(entries)+1,status='备用留档；正常整船视距无收益，停止，不原生导入、不安装。',
    allowedNext='不再提亮或扩大磨损；只有实拍证明常用近视角确有需求才直接复用。转C03双喷口既有尾焰适配映射。',blockingAuthorRepairs=[],
    authorEvidence=dict(report='reports/check-p9.json',checks='26/26（作者报告复用，工程未重跑）',wholeChangedPixels=308,wholeChangedPercent=.033,mediumChangedPercent=1.07),
    engineeringEvidence='只读逐文件SHA与精确文件集合一致；不把CPU效果判断称为GPU验收',installed=False,unrealVerified=False,gpuVerified=False))
handoff.record(p,h,receipt=receipt)
base=ART/'artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0'
effects=ART/'artifacts/gameplay-art/ART-GP-008-combat-feedback-v1/staging-p1'
sources=[base/'data/markers.json',base/'fbx/SM_C03_Engines.fbx',effects/'effects.json',effects/'fbx/SM_GP008_ThrustCone.fbx',effects/'textures/standard/T_GP008_thrust.png',L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerDrivePlumes330.inl']
sources=[x for x in sources if x.is_file()]
prompt='''先读 ArtRequests MAIN473 和美术清单。P9备用留档，不安装、不重做；P7/P8冻结。
主要任务：复用GP008尾焰贴图和锥面，为雪鸮C03两个喷口交付可接入的局部变换与尺寸映射。厘米/+X前/+Y右/+Z上；左(-1685,-387,79.67)、右(-1685,387,79.67)，推力+X，排气-X。先对照P0 markers和实际喷口几何，若有不一致报告，不改挂点/船体。现装WayfarerDrivePlumes330仍按红隼part_02513/02514定位，不能照搬其核心位置。
只调既有资源的变换和尺寸建议，不新制贴图/粒子/喷口。交transform、scale、低/满出力尺寸建议和正后/后斜贴合、穿壳检查；出力规则与运行时亮度由工程决定，不将冷却备用等同单侧损伤。最多两张720p CPU检视图，标非实机，不做长片。源资源按路径SHA引用，禁止重复拷贝已冻结纹理。
备用项同包：喷口核心可复用材质槽、原绑定与恢复路径，区分核心发光和尾焰，禁止改共享材质。若现有资源已适配，只交映射结论，不重导。
新目录source-p10-plume-fit/candidate-p10-plume-fit，原包全部只读；最多两次低成本尝试，缺必要几何或仍不贴合即停并报具体问题。installed/unrealVerified/gpuVerified保持false；工程负责真正光照、船型切换、暂停及GPU验收。N374-01仍留实际UI11交付。
'''
save(L/'Docs/ArtContracts/ART-SHIP-C03-plume-fit-main473.json',dict(task='MAIN473',kind='existing-resource-fit',sources={str(x):sha(x) for x in sources},prompt=prompt,
    emittersCm=[[-1685,-387,79.67],[-1685,387,79.67]],exhaustAxis=[-1,0,0],geometryChangesAllowed=False,newTexturesAllowed=False,maxCpuFrames=2,maxAttempts=2,installed=False))
E.mkdir(parents=True,exist_ok=True);(E/'claude-prompt.txt').write_bytes(prompt.encode())
block='''## MAIN473 · P9备用收口、自动常规段限速与尾焰适配（Codex，2026-11-11）

P9 10b9936c…逐文件SHA与文件集合已只读核对。采纳作者停止结论：整船视距308像素/0.033%变化，中景1.07%，不为不可见收益提亮或扩磨损；备用留档，不原生导入、不安装。26项作者报告复用，三个验证标记保持false；回执ART-SHIP-C03-gear-material-main473-review.json。P7/P8原生结果不重跑，实拍仍待GPU。

工程单写Tools/Cold473隔离候选，基于Cold470修自动离港/常规进近仍按原时间前进的真实缺口。常规航路速度按推进上限比例、量子时长不变；位置推进与显示速度同源，冷链用真实时间。新routeRate只在非1时记录，旧15字段运动记录保持字节口径；首次新格式事务升级schema22/envelope31，由现有SaveStore归档旧字节。仅合成档；正式源码、个人档、Unity、桌面不变。验收：同航路速度/计时、X/C/暂停、拒写重试及跨进程恢复，另走一趟受影响C03冷链交付；旧无关界面/几何不重验。当前未编译/未验证/未发布，后续结果补本段。

已先在聊天派Claude主要阶段：雪鸮双喷口复用GP008尾焰映射，现装DrivePlumes330仍寻红隼核心标签；不新纹理/粒子/船体，最多两张720p CPU图与两次尝试。备用同包核心槽位、原绑定和回退。完整边界、源SHA见ART-SHIP-C03-plume-fit-main473.json，提示词Cold473/claude-prompt.txt。GPU当前有yuanshen.exe，继续CPU；无新实拍，不重复门禁失败操作。

'''
for path in [L/'Docs/ArtRequests.md',ART/'docs/并行开发.md']:
    md.insert_before(path,'## MAIN472 · P8舱内材质增量验收与起落架材质派工（Codex，2026-11-11）',block,identity='## MAIN473 · P9备用收口')
md.insert_before(L/'Docs/美术资源与优化清单.md','MAIN472：P7外表与P8舱内材质', 'MAIN473：P9起落架材质10b9936c备用留档，整船无收益即停止，不导入不安装。作者转C03双喷口既有GP008尾焰适配，零新纹理/几何；备用同包核心材质绑定与回退，最多两图/两尝试，按plume-fit-main473契约。P7/P8仍待实拍。',identity='MAIN473：P9起落架材质')
print('P9 archived read-only:',len(entries)+1,'files; MAIN473 contract and log written.')
