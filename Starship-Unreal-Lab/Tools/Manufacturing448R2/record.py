"""Close the already accepted MAIN448 deployment, preserving author packages."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Manufacturing448';OUT=E/'normal-r2'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import replace_section

def ref(p):return dict(path=str(p),sha256=sha(p))
installed=read(OUT/'installed.json');desktop=read(E/'desktop-installation.json');editor=read(E/'editor-installation.json');clean=read(E/'cleanup.json')
assert installed['installed'] and desktop['version']==448 and editor['verified'] and editor['version']==448 and clean['completed']
accept=read(OUT/'acceptance-verified.json');assert accept['passed']
visual=read(OUT/'visual-review.json');assert visual['passed'] and len(visual['images'])==6
assert sha(Path(desktop['executable']))==visual['sha256']
prior=LAB/'Docs/ArtContracts/ART-UI-16-manufacturing-main447-review.json';p2=read(prior)
prompt='''先读 ArtRequests MAIN448 和 ART-UI-16-manufacturing-main448-review.json。UI-16 制造与真实模型预览已接入普通客户端并更新桌面、编辑器 MAIN448；两档原图及 SHA 见 Automation/Evidence/Manufacturing448/originals-for-claude.json。报价、原位重试、完工三组都是真实 Shipping 画面。
P0/P1/P2、candidate-preview-p0 与作者源保持冻结，无作者阻断返修，不重出包、不重渲、不再补规则替身。M1–M13 沿用 MAIN447；预览是详情区 4:3，支持拖转缩放，静止不持续捕获；工程已修预览过强明暗和重复失败通知。黑底轻微静态颗粒列工程低优先级，不要求改模型或贴图。制造阶段资源收口，当前没有需要新增的主要/备用美术项；不要为保持忙碌做重复样板。后续需要新资产时另给完整可开工契约。N374-01 仍随下次实际 UI-11 交付合并。'''
(E/'claude-prompt.txt').write_bytes(prompt.encode())
freed=int(clean['failedBytes'])+int(clean['duplicateBytes'])
r=dict(task='MAIN448',status='Integrated and published; ordinary client 720p/1080p directly reviewed',installed=True,unrealVerified=True,gpuVerified=True,
 authorReceipt=ref(prior),authorPackage=p2['package'],authorPackageSHA=p2['packageSha256sums'],authorFlagsUnchanged=True,
 blockingAuthorRepairs=[],native=ref(OUT/'cpu.json'),acceptance=ref(OUT/'acceptance-verified.json'),visual=ref(OUT/'visual-review.json'),
 originals=ref(E/'originals-for-claude.json'),desktop=ref(E/'desktop-installation.json'),editor=ref(E/'editor-installation.json'),
 ordinaryExecutableSHA256=visual['sha256'],desktopVersion=448,editorVersion=448,
 verified=['Actual quote/cancel and save-lock rejection/retry do not double debit materials or credits','Two real different-port arrivals advance manufacturing, not quantum leg count','Actual material cargo queue blocks departure until parked','Installation rejection retains job; retry charges no second cash fee and only one module_fit','Fresh processes resume flight/job/ownership without duplication','Actual Slate drag/wheel affect preview only; aspect4:3; idle capture count unchanged','Six same-client screenshots reviewed, independent synthetic saves only'],
 accounting=dict(startCredits=9200,manufacturingAfterCredits=9050,manufacturingFee=150,partsCost=322,moduleCost=472,afterFreightAndInstallCredits=10709,installationCashDelta=0),
 changes=['Accepted22-file manufacturing/UI/controller overlay plus imported1492-triangle model integrated','Dynamic arrivals and detail preview512x384 with independent bottom actions','Preview deterministic studio lighting/no history-dependent GI','Suppress matching duplicate global failure only while manufacturing inline feedback is visible'],
 nonBlocking=visual['nonBlocking'],simulationAccelerated=True,manualHelmTest=False,personalSaveAccessed=False,
 frozenAndUnityWritten=False,cleanup=ref(E/'cleanup.json'),bytesFreed=freed,prompt=ref(E/'claude-prompt.txt'),
 scope='First practical module manufacture complete. Full fixed-ship construction, second star system, and company-scale progression remain future long-term work.')
write(E/'review.json',r);write(LAB/'Docs/ArtContracts/ART-UI-16-manufacturing-main448-review.json',r)
block=f'''## MAIN448 · 冷链组件制造与真实模型预览已发布（Codex，2026-11-11）

实际增量：MAIN445–447已验的制造规则、控制器与原生模型现已合入普通客户端、Unreal正式源码/资产和编辑器模块。桌面从MAIN441更新到MAIN448，普通EXE SHA `{visual['sha256']}`；原快捷方式完整字节及UserDir参数保留，个人存档完全未访问。作者P0/P1/P2和candidate-preview-p0保持冻结，作者标记未改；工程验收回执另存ART-UI-16-manufacturing-main448-review.json。

玩家入口：启明港 → 靠港F2 → 委托加工 → 冷链组件。4U自营工程配件+150CR，完成两次异港到站后回启明港空舱安装；这条路与既有即时专长装配并存。独立档下单9200→9050，配件成本322+费用150=472，制造中计厂内成本、安装后计投入；实际货运收益后余额10709，安装不再扣现金。不是用作者合成数字改游戏。

验收：复用445共享核心/迁移（既有基线失败与两条已纠正审计问题按原证据披露）、446控制器及447缺状态/成本输出；不重复作者旧检查。新版普通客户端720p/1080p各三进程，用同一独立档完成报价/取消/写盘锁拒写/原位重试/实际卸料→真实货运与回程→安装拒写/重试/重进。内部Slate真实命中路径拖转与滚轮只改预览；静止捕获计数不增长，无OS键鼠。货运模拟加速，不能称手动驾驶体验。六张同版原图直接审阅，4:3模型、文字、价格、按钮无裁切。索引Manufacturing448/originals-for-claude.json。

实拍驱动修复：首包1080p流程通过，但预览明暗过强、失败重复顶部与动作旁，未发布；证据visual-observations-r1.json保留。r2只改预览固定补光/关闭依赖历史的GI等和精确的同消息通知抑制；两档通过后才发布。黑底低强度静态颗粒（样本峰值13/255、均值1.2168/255）不影响轮廓和交互，记工程非阻断优化，不再为此反复封包。未要求Claude改模型或纹理。

发布与收尾：普通客户端normal-r2/acceptance-verified.json、installed.json；桌面desktop-installation.json；编辑器editor-installation.json（同源模块+无图形默认入口验证，视觉使用Shipping）。通过正向清单清理未发布首包与重复宿主备份，共{freed}字节（约{freed/(1024**3):.2f}GiB），保留已发布r2、MAIN441回退、唯一图片/日志/源恢复清单。Unity、作者源/冻结包和存档未动，测试进程均退出；没有后台等待任务。

已将用户新增要求写入AGENTS：每轮结束附几张本轮图片，并用短句说明变化；优先同版实拍。给Claude：本轮资源收口，无新增返修/重渲/重包；完整提示在Manufacturing448/claude-prompt.txt，N374-01仍留下一次UI11。长期目标只推进到“首个实用模块可制造”，未把整船建造、第二星系或公司经营标作完成。

'''
for f in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
 replace_section(f,'## MAIN448 ·','## MAIN447 ·',block)
print(dict(desktop=448,editor=448,images=6,freedGiB=round(freed/1024**3,2),review=str(E/'review.json')))
