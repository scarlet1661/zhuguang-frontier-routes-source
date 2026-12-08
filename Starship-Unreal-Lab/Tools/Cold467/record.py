"""Update the existing shared task entry, not the frozen author packages."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Cold467'
sys.path.insert(0,str(L/'Tools'))
from Session370 import capture
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import insert_before,replace_section,atomic_write,crlf

TITLE='## MAIN467 · 雪鸮备用冷却隔离候选（Codex，2026-11-11）'
NEXT='## MAIN466 · 雪鸮冷链角色原生对照'
def entry(body):
    block=TITLE+'\n\n'+body+'\n\n'
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        if TITLE.encode() in p.read_bytes():replace_section(p,TITLE,NEXT,block)
        else:insert_before(p,NEXT,block,identity=TITLE)

if sys.argv[-1]=='start':
    entry('上轮MAIN466已确认现装雪鸮无独立冷链收益。本轮用户Discovery仍运行、GPU91.4%，未启动图形测试；MAIN464 r2保持不变。只占用Tools/Cold467隔离覆盖，按现有船型与故障派生备用冷却，不增存档字段；自动保冷时主故障仍留待维修，UI不得再虚报停机升温倒计时。造价/限速代价仍等用户选择，本阶段不写正式源码、不装桌面。正在现有NullRHI宿主验证180秒温控、旧应急预算、故障恢复和自有泵芯拒写/重试/重进；完成即停，不重跑已验实体船与旧界面。Claude继续MAIN465外观材质及同包绑定回退表，未新增作者工作。')
    print('MAIN467 isolated work recorded.')
else:
    current=read(E/'native-current.json');folder=Path(current['folder'])
    assert current['passed'] and current['hostRestored'] and sources()==read(folder/'source-hashes.json')
    native=read(folder/'native.json');result=read(folder/'result.json');validation=read(E/'validation.json');assert validation['passed']
    for label in ('compile','thermal'):
        g=read(folder/(label+'-safety.json'));assert g['exitCode']==(7 if label=='thermal' else 0) and g['windows']==0 and g['endpoints']==0
    capture.OUT=E;_,gate=capture.gate()
    cleanup=read(E/'cleanup.json');assert cleanup['completed']
    review=dict(task='MAIN467',passed=True,stage='isolated native candidate only',
        native=str(folder/'native.json'),nativeSHA256=sha(folder/'native.json'),result=str(folder/'result.json'),resultSHA256=sha(folder/'result.json'),
        validation=str(E/'validation.json'),validationSHA256=sha(E/'validation.json'),correction=validation['correction'],priorInputCorrection=validation['priorInputCorrection'],
        overlay=read(folder/'overlay.json'),inputs=read(folder/'inputs.json'),
        limits=['No cost/speed policy chosen','Candidate target6C and0.6C/s reuse existing emergency parameters, not frozen balance','No real route or rendered client tested','Six candidate source files are outside production','Existing single-fault model only; not simultaneous dual failures'],
        gate=gate,productionSourceUnchanged=True,hostRestored=True,personalSaveAccessed=False,gpuVerified=False,installed=False,noBackgroundTests=True,
        desktop=448,editor=448,cleanupBytes=cleanup['bytes'],images=read(E/'figures/index.json'),
        authorTask='MAIN465 unchanged; no repack, rerender or new art task.')
    write(E/'review.json',review);write(L/'Docs/ArtContracts/C03-standby-main467-review.json',review)
    status=read(L/'Automation/Evidence/Vessel464/release-status.json');status['latestGate']=gate;status['isolatedStandbyCandidate']=str(E/'review.json');write(L/'Automation/Evidence/Vessel464/release-status.json',status)
    q=result['timeline'][-1]
    entry(f'''隔离候选已完成原生验证，未改正式源码、普通r2、桌面或编辑器。按现有C03船型及未修复故障派生备用冷却，不新增存档字段；主系统出故障自动接管，不消耗原90秒应急预算。相同12U冷链合同故障后180秒：柜温{q['temperatureC']:g}°C、品质{q['quality']:g}%，仍可诊断/隔离/领自备泵芯/更换/复测。既有K01对照与MAIN466原始温控/合同结果一致。热货降温但品质不恢复；风机复位和停靠供冷出口通过。这里只是现有单故障模型，不是双系统同时损坏，也不是完整航次收益。

HUD与设备投影显示备用冷却，不再预报不存在的升温货损；真正超温仍报警。自备泵芯购买后余额{result['creditsAfterPumpPurchase']}CR，更换拒写保留钱/件/故障/磁盘，退出重进仍需原动作；成功重试只装一次、无二次扣款，复测后恢复主冷却并回4°C。保留原维修动作与故障，不把保冷视为已修好。

限速/造价取舍仍待用户回复，候选留Tools/Cold467/candidate，正式接入/实际航次/GPU未执行。MAIN464 r2继续排队，桌面与编辑器仍MAIN448；图形门禁见Cold467/gpu-gate.json。Claude继续MAIN465外观材质、同包绑定与回退表，无作者返修或重复出图。N374-01仍留实际UI11。

回执Cold467/review.json、validation.json引用22条原生成功断言与3条定向补验，原始结果{folder.name}/result.json。最初把随机输入98当成泵故障，实为风机，改回99；第二次热货警示被未报告收梯的ramp优先级覆盖，仅补既有TickNavigation(0,true)遥测后复验这一项，原失败回执保留false，未改产品覆盖也未放宽断言。宿主及源码哈希恢复、无窗口/输入/端点，测试已结束。两张图为本轮原生数据说明，不是游戏实拍。清理仅同SHA重复宿主备份，释放{cleanup['bytes']}字节，唯一回退、独立档、失败/成功证据和作者源均保留。''')
    p=L/'Docs/总体策划.md';raw=p.read_bytes();assert raw==crlf(raw)
    marker='**船型经营仍未完成**：'.encode()
    note='**MAIN467隔离候选**：备用冷却180秒保冷、主故障保留、自备泵芯维修与拒写/重进通过；不再虚报升温倒计时。只在独立代码目录，未接入正式版；限速或造价取舍、实际航次与GPU仍待确认，不能据此宣称专业船经营闭环完成。\n\n'
    assert raw.count(marker)==1 and b'MAIN467' not in raw
    atomic_write(p,raw.replace(marker,crlf(note)+marker,1),expected=raw)
    print('MAIN467 evidence recorded; production and author assignment unchanged.')
