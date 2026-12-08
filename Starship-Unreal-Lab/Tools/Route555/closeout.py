"""Record the accepted milestone using existing receipts, without rerunning them."""
import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Route555'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow import shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def main():
 assert read(E/'normal/installed.json')['installed'] and read(E/'normal/acceptance-verified.json')['passed']
 assert read(E/'desktop-installation.json')['version']==555
 groups={
 '1-cabin':['Docs/ArtContracts/ART-SHIP-C03-cockpit-lighting-main526-review.json','Docs/ArtContracts/ART-SHIP-C03-liners-main529-final-review.json'],
 '2-vessels':['Docs/ArtContracts/ART-SHIP-C03-surface-finish-main514-final-review.json','Docs/ArtContracts/ART-SHIP-C03-cockpit-surface-main517-review.json','Docs/ArtContracts/ART-K01-01-identity-main550-review.json'],
 '3-existing-motion':['Automation/Evidence/Pump524/normal-r2-review/acceptance-verified.json','Docs/ArtContracts/ART-SHIP-C03-boarding-loading-main513-review.json'],
 '4-route':['Automation/Evidence/Route555/projection-verification.json','Automation/Evidence/Route555/visual-observations.json'],
 '5-ports':['Docs/ArtContracts/ART-WORLD-06-main495-500-installed502-review.json','Docs/ArtContracts/ART-WORLD-06-equipment-main504-review.json','Docs/ArtContracts/ART-WORLD-07-main549-final-review.json'],
 '6-closeout':['Automation/Evidence/Route555/normal/acceptance-verified.json','Automation/Evidence/Route555/frame-times.json','Automation/Evidence/Route555/desktop-installation.json']}
 evidence={stage:[dict(path=str((L/n).resolve()),sha256=sha(L/n)) for n in names] for stage,names in groups.items()}
 limits=['本里程碑按既定代表区域与场景段验收，不等于所有舰型/港口/视角的全面精装修。',
         '本轮普通客户端独立合成档自然完成启明到麦穗航线；走近、装卸、维修和站内服务复用未受本次渲染修复影响的已验回执，不冒称本轮重新手动全流程。',
         '帧时是观察器回调间隔，含抓图/一次RT读回尖峰，不能作为GPU耗时或宣称其它程序零影响。',
         '动态仪表采用局部历史拒绝，小字边缘更锐；两档当前正常视距可读，不宣称任意角度/分辨率均无时间混叠。']
 result=dict(task='MAIN555',goal='MAIN518长期美术首个里程碑',status='complete',passed=True,installed=True,
   executableSHA256=read(E/'normal/plan.json')['normalExecutableSHA'],
   changes=['相机更新后同帧投影天体背景','私有仪表材质动态历史拒绝及真实封包编译开关','普通发布宿主只暂存明确的新渲染配置，构建后恢复'],
   actualValidation=['两档普通自然航程完成，六既定机位/档直接审阅','12帧背景覆盖与相机偏差核对','原始仪表RT清楚；最终动态数字旧影消除','运行时TemporalResponsiveness支持为1','桌面程序更新且快捷方式/原存档参数不变'],
   stageEvidence=evidence,scopeLimits=limits,authorReworkRequired=False,personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,
   originals=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json')),
   rollback=str(E/'normal/installed.json'),next='等用户选择下一阶段；不追加重复制作或已通过测试。')
 write(L/'Docs/ArtContracts/ART-ART-GOAL-main555-closeout.json',result)
 p=L/'Docs/ArtRequests.md';q=L.parent/'Starship-Interior/docs/并行开发.md'
 for target in (p,q):
  raw=target.read_bytes();anchor='## MAIN555 · 普通封包引擎配置补接（Codex，2026-11-15）\r\n\r\n'.encode();assert raw.count(anchor)==1
  text='MAIN555 已发布并完成首个长期美术里程碑：同一普通客户端720p/1080p自然航程各约77.02秒到麦穗，12图已直接审阅；运行时开关1、动态数字无旧字叠影，背景12帧同帧覆盖通过。局部文字边缘更锐但正常视距可读；分段回调帧时无持续航行退化，不称GPU/FPS基准。桌面550→555，快捷方式和原存档参数不变，个人档未访问。\n\n六阶段按既定代表范围收口；船舱、两船、现有机构、工业港与麦穗未受影响证据复用，不重跑或扩大美术。回执ART-ART-GOAL-main555-closeout.json，原图Route555/originals-for-claude.json。Claude无返修、重渲或重包，也不追加凑量任务；下一阶段等用户决定。失败552/553/554证据保留，未拿失败版发布。\n\n'
  md.atomic_write(target,raw.replace(anchor,anchor+md.crlf(text),1),expected=raw)
 p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();text=raw.decode('utf8');lines=text.splitlines()
 lines[0]='当前收口：桌面MAIN555。长期美术首个里程碑完成；相机同帧背景与动态仪表已通过两档普通航程，旧失败证据保留。已过作者资源不重做，下一阶段等用户选择。'
 for i,line in enumerate(lines):
  if line.startswith('状态：活动（桌面MAIN550；'):
   at=line.index('基线为');lines[i]='状态：完成既定首个里程碑（桌面MAIN555，2026-11-15）。六阶段按下表代表范围收口；回执 ART-ART-GOAL-main555-closeout.json 汇总已有与本轮证据及限制。'+line[at:]
  if line.startswith('| 1 |'):lines[i]=line[:line.rfind('|',0,line.rfind('|'))+1]+' 完成：MAIN526照明与MAIN529闭合的两档代表视角证据复用；本轮同一船舱航行视角无新增透空/遮挡 |'
  if line.startswith('| 2 |'):lines[i]=line[:line.rfind('|',0,line.rfind('|'))+1]+' 完成：雪鸮P16–P22与MAIN515/517已验材质沿用，红隼MAIN550型号涂装两档整船对照已安装；轮廓不变 |'
  if line.startswith('| 3 |'):lines[i]=line[:line.rfind('|',0,line.rfind('|'))+1]+' 完成既有代表流程：MAIN524实际换泵端点约0.36cm、暂停/接手；MAIN513装卸接界与机构包含关系复用；本轮两侧尾焰与模式保持。未重做全量手动通行 |'
  if line.startswith('| 4 |'):lines[i]=line[:line.rfind('|',0,line.rfind('|'))+1]+' 完成：MAIN555普通两档自然启明→麦穗；离港/量子/进近双视角，背景同帧覆盖、距离字无旧影；原MAIN537/539/542未变成果复用 |'
  if line.startswith('| 5 |'):lines[i]=line[:line.rfind('|',0,line.rfind('|'))+1]+' 完成代表区域：工业港Review499/502/504和麦穗MAIN545/549已装证据复用，服务/导向和三态可辨；不扩全港精装修 |'
  if line.startswith('| 6 |'):lines[i]=line[:line.rfind('|',0,line.rfind('|'))+1]+' 完成既定收口：12张普通同版航行原图已审；两档约77.02秒到站，分段回调帧时无持续退化。走近/装卸/下船服务复用不变证据；非全角度或硬件性能基准 |'
  if line.startswith('下一动作：完成MAIN553'):lines[i]='下一动作：等待用户选择下一阶段。Claude已交主项/备用均收口，无新增制作需求；不重复模型、贴图、样板或验收。新证据若指出具体缺陷，再另立最小范围。'
 md.atomic_write(p,md.crlf('\n'.join(lines)+'\n'),expected=raw)
 (E/'claude-handoff.txt').write_bytes(('请读 ArtRequests MAIN555。MAIN547 型号涂装主项与备用已验收并安装，现有模型、贴图和冻结包无返修、重渲或重包要求。工程已完成背景同帧投影及仪表数字残影修复，桌面更新 MAIN555；本阶段按代表范围收口。原图与 SHA 见 Automation/Evidence/Route555/originals-for-claude.json，完整回执见 Docs/ArtContracts/ART-ART-GOAL-main555-closeout.json。保留源、冻结包和回退资料；暂不新增制作，等下一阶段明确任务。\n').encode())
 print('Recorded MAIN555 installation and six-stage representative milestone; no new author production.')
if __name__=='__main__':main()
