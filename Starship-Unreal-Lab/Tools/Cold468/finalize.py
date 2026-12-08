"""Record the observed voyage without claiming the specialization is ready."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold468'
sys.path[:0]=[str(L/'Tools'),str(Path(__file__).parent)]
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import atomic_write,crlf
from record import entry
current=read(E/'native-current.json');root=Path(current['folder'])
native=read(root/'native.json');data=read(root/'journey.json');cleanup=read(E/'cleanup.json')
assert current['passed'] and current['hostRestored'] and native['passed'] and data['passed'] and cleanup['completed']
assert sources()==read(root/'source-hashes.json')
for label in ('compile','thermal'):
    guard=read(root/(label+'-safety.json'));assert guard['exitCode']==0 and guard['windows']==0 and guard['endpoints']==0
a,b=data['outcomes'];gate=read(E/'gpu-gate.json')
review=dict(task='MAIN468',passed=True,scope='isolated full native voyage and durable settlement; not production acceptance',
    native=str(root/'native.json'),nativeSHA256=sha(root/'native.json'),journey=str(root/'journey.json'),journeySHA256=sha(root/'journey.json'),
    reusedOverlay=str(L/'Tools/Cold467/overlay.json'),reusedOverlaySHA256=sha(L/'Tools/Cold467/overlay.json'),inputs=read(root/'inputs.json'),
    actualResult=dict(c03Net=a['settledNet'],k01Net=b['settledNet'],navigationSeconds=a['navigationSeconds'],quantumSeconds=a['quantumSeconds'],sameShortRouteNoIncomeDifference=True),
    openIssues=[dict(id='C468-01',owner='Codex',file='WayfarerColdChain.cpp:Allowed / WayfarerSession.cpp:Fresh,ResetVoyage',
        observed='Both ships retain a fault after delivery/reopen, but repair is unavailable at settled; next-order action clears the fault without repair.',
        requiredBeforeSpecialization='Define and implement ship-owned cold-system faults across settlement, next voyage and switching; keep explicit repair exit. Do not silently relabel the current voyage record as persistent ship damage.'),
        dict(id='C468-02',owner='Codex / user balance choice',observed='Same short route, both 100 percent quality and1830CR; no economic advantage established against max-insulation K01.',
        next='Use measured travel exposure to decide role and cost/speed tradeoff; do not lengthen quantum travel or change tariffs merely to make the test favor C03.')],
    limits=['No GPU or actual input tested','Native navigation uses finite-position collision callback, not full-world clearance','Deterministic pump fault, not average profit','No speed/price choice or production source change'],
    gameplayRoleAccepted=False,gpuVerified=False,installed=False,productionSourceUnchanged=True,hostRestored=True,personalSaveAccessed=False,
    noBackgroundTests=True,gate=gate,desktop=448,editor=448,cleanupBytes=int(cleanup['bytes']),images=read(E/'figures/index.json'),authorTask='MAIN465 unchanged; no new author repair or repack')
write(E/'review.json',review);write(L/'Docs/ArtContracts/C03-cold-journey-main468-review.json',review)
entry(f'''复用MAIN467六文件隔离候选，完成两份有效独立档的真实接单→12U装货→启明至远望快速量子导航→交付→卸货→退出重进；雪鸮货运使用已验正式bindings路径，未重跑机构和旧维修检查。两船航行{a['navigationSeconds']:.2f}秒、其中量子巡航{a['quantumSeconds']:.2f}秒，泵故障约{a['faultAtSeconds']:.2f}秒触发，均未手动维修。雪鸮最高6°C、满隔热冷链红隼最高{b['peakTemperatureC']:.4f}°C，均品质100%、实际净收1830CR；雪鸮1027→2857，红隼4100→5930。各按自身有效档作差，不把不同起始余额当收益差。这条短途没有证明雪鸮增收，也不据此改量子时长、费率或冻结造价。

新增工程缺口C468-01：到港前可诊断；结算重进后故障仍在但Allowed不允许维修；真实“查看新订单”经Fresh将未修故障清除。两船均如此，是当前按航次保存冷链状态的边界；不得宣称已实现跨航次双机损管。正式接入备用专长前应明确按船保留故障与维修出口，未修不能靠换订单消失。C468-02：需用真实航时确定经营收益与代价，用户限速/造价选择仍待回复。本轮只记录，不改正式源码、存档格式或普通r2。

原生回执{root.name}/native.json、journey.json；完整复核通过不等于玩法角色或GPU通过。宿主与生产源码已恢复，零原生窗口/输入/端点；测试已结束。清理4个同SHA重复宿主备份释放{int(cleanup['bytes'])}字节，保留唯一回退、全部有效/失败证据、独立档和作者源。Discovery仍运行，最后GPU约92.1%，未启动图形或安装；桌面/编辑器仍MAIN448，MAIN464 r2继续等待空闲。两张图为本轮原生数据说明，不是游戏实拍。

Claude继续MAIN465雪鸮外观材质和同包绑定回退表；P7尚未交，不追加新包、返修或重新出图任务，N374-01仍留实际UI11。完整任务在Vessel465/claude-prompt.txt及main465契约。''')
p=L/'Docs/总体策划.md';raw=p.read_bytes();assert raw==crlf(raw)
marker='**船型经营仍未完成**：'.encode()
note='**MAIN468实际航次补充**：同一12U启明→远望航次78.12秒（量子24.20秒），雪鸮备用候选与满隔热冷链红隼均品质100%、实收1830CR，未证明短途增收。另发现现有航次冷却故障结算后不能维修、查看新订单即清除；专长正式接入前需补按船持久故障与维修出口。回执Cold468/review.json，仅独立NullRHI验证，未改正式版或造价/速度。\n\n'
assert raw.count(marker)==1 and b'MAIN468' not in raw
atomic_write(p,raw.replace(marker,crlf(note)+marker,1),expected=raw)
status=read(L/'Automation/Evidence/Vessel464/release-status.json')
status['latestGate']=gate;status['coldVoyageEvidence']=str(E/'review.json')
write(L/'Automation/Evidence/Vessel464/release-status.json',status)
print('MAIN468 recorded: complete native voyage passed; specialization remains unaccepted.')
