"""Record verified limits and the remaining automatic-route gap honestly."""
import sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold470'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
prior=E/'native/20261111-212434-875754';latest=Path(read(E/'native-current.json')['folder'])
assert read(latest/'native.json')['passed'] and read(latest/'reopen.json')['passed']
assert read(prior/'overlay.json')==read(latest/'overlay.json')==read(L/'Tools/Cold470/overlay.json')
v=L/'Automation/Evidence/Vessel464';assert read(v/'editor-installation.json')['verified'] and read(v/'desktop-installation.json')['version']==464
manual=read(prior/'limits.json');pursuit=read(latest/'pursuit.json');journey=read(latest/'journey.json')['outcomes'][0]
proofs=[prior/'native.json',prior/'limits.json',latest/'reuse.json',latest/'native.json',latest/'reopen.json',latest/'pursuit.json',latest/'journey.json',L/'Automation/Evidence/Cold469/review.json']
write(E/'review.json',dict(task='MAIN470',manualPursuitRepairPassed=True,ordinaryClientVerified=False,installed=False,
    choice='Standby cooling preserves freight; an unresolved C03 cooling fault derates propulsion to 75 percent of its normal ceiling.',
    evidence={str(p):sha(p) for p in proofs},manualFaultMps=manual['manualFaultMps'],manualHealthyMps=manual['manualHealthyMps'],
    pursuit=pursuit['samples'],afterRetestMps=manual['afterRetestMps'],journey=journey,
    open=['Automatic on-route stellar motion ignores its propulsion ceiling; navigation duration is still 78.12 seconds. Resolve before integrating this feature.',
          'New cooling/limit gameplay has not been verified in the ordinary client or published.'],
    reusedCore='MAIN469 has zero new failures, but retains 12 known baseline failures; no all-green core claim.',
    hostRestored=True,productionSourceUnchanged=True,personalSaveAccessed=False))
block='''## MAIN470 · 备用冷却限速候选与雪鸮桌面发布（Codex，2026-11-11）

用户选择“备用冷却保货，故障时限速”。隔离候选以正常上限75%执行：当地手动180→135m/s；正式追逐空载150→112.5、满载120→90m/s，更低的既有损伤限制优先。卸货后未修故障仍限速，实际复测拒写保持135、成功一次恢复180，第二进程重进一致。MAIN469存储/生命周期与旧核心差异证据复用，不重复跑；历史12项核心失败仍在，不写全绿。

实际12U冷链航次品质100%、柜温最高6°C、净收1830CR、量子24.20秒。但自动曲线未读取推进上限，总航时仍78.12秒；这是真实未完成项，下一步补自动导航适配，不能仅凭仪表135宣称整条航线已减速。17文件留Tools/Cold470/candidate，未安装。首轮格式字符串编译错已修；追逐夹具曾禁用必需Incoming.Enabled并未等满载加速完成，原失败保留，改为已结束的无伤来弹状态后只续测两条追逐与未执行航次；手动/维修成功结果按SHA复用。回执Cold470/review.json。

MAIN464普通r3已发布到桌面和编辑器，客户端SHA ec4b1029abc65ee99804660c303fdbe3d9e477f94bbac27fdb3f4e5854b84e01。720p/1080p普通客户端实际备件领用、只读、拒写重试、货运/航行及二进程恢复通过，12张原图逐张审阅：修正备件柜误报不可操作，C03停靠卡上移避开主仪表。只补受影响画面，未重导39件模型。构建后捕获器只新增r3身份登记，使用现有capture-only build-reuse核验，不改旧回执、不重cook。原图Vessel464/originals-for-claude.json；安装回执Vessel464/desktop-installation.json、editor-installation.json。编辑器同源编译、默认地图无窗口加载通过。原快捷方式及存档参数不变，个人档完全未访问；Unity与冻结包保留。分发仍MAIN300，冷却限速候选不在本次发布中。

Claude继续已派MAIN465外表材质完整阶段与同包绑定/替换/回退表；没有新交付，无新增返修或重渲重包，不重复派活。N374-01仍随实际UI11。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN469 · 冷却故障跨航次与交付后维修',block,identity='## MAIN470 · 备用冷却限速候选与雪鸮桌面发布')
print('MAIN470 actual increment and unresolved automatic navigation recorded.')
