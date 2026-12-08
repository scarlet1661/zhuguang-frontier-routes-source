"""Record completed ordinary packaging and the observed player gate, no fake visual pass."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel464';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import atomic_write,crlf
from Workflow import plan
build=read(O/'plan.json');static=read(O/'static.json');gate=read(E/'terminal/gpu-gate.json')
assert build['hostRestored'] and not build['testOnly'] and build['normalExecutableSHA']==sha(Path(static['exe']))
assert static['sourceHashes']==plan.source_hashes()
assert gate['players'] and not gate['eligibleForSustainedGate']
assert not (E/'terminal/shipping').exists(),'Do not describe a started capture as not launched'
integration=read(E/'source-integration.json')
r=dict(task='MAIN464',normalClientBuilt=True,sourceIntegrated=True,assetsStaged=True,
 ordinaryClientSHA256=build['normalExecutableSHA'],normalBuild=str(O/'plan.json'),
 ordinaryClientVerified=False,gpuVerified=False,installed=False,desktop=448,editor=448,
 sourceIntegration=str(E/'source-integration.json'),
 sourceFiles=sum('\\Source\\' in x['path'] or '/Source/' in x['path'] for x in integration['files']),
 gate=gate,clientLaunched=False,personalSaveAccessed=False,hostRestored=True,noBackgroundWork=True,
 boardingDecision=str(L/'Docs/ArtContracts/ART-SHIP-C03-boarding-main464-decision.json'),
 authorTask='Articulated treads and their backup closed by user D; no r1 required.',
 knownLimitations=['No current ordinary-client pixels; prior native checks are not GPU acceptance.','Internal ramp/drawer overlap is a retained observation; prior walking passed, visible mechanism still to inspect.'],
 resume=['Tools/Vessel464/capture.py 720','Tools/Vessel464/capture.py 1080','Inspect all planned original images, then finish_release.py review and common planned_release installer.'],
 cleanupBytes=read(E/'cleanup.json')['bytes'])
write(E/'release-status.json',r)
write(E/'pending-captures.json',dict(task='MAIN464',ordinaryClientSHA256=build['normalExecutableSHA'],
 capturePlan=read(O/'capture-plan.json'),noNewBuildRequired=True,gate='No user games and sustained20s GPU<=15%',
 tool='Tools/Vessel464/capture.py',noOsInput=True,noNativeWindows=True,personalSaveAccessed=False))
text='''普通客户端补充：已将MAIN459–464已验候选接入主工程源码，按清单暂存39件原生资源和船型绑定；写入前保存逐文件回退，不改冻结包或个人档。Shipping MAIN464普通包已成功（SHA 2f2e0f9b51c894e704f687043e159b0eaa67baa3649e9360943c94f7f4c91e1b），宿主恢复。封包前资源白名单漏了Wayfarer目录层，未启动cook即被拦；修正检查后一次编译封包完成，原失败锁和计划保留。

实拍启动门禁发现用户游戏client-win64-shipping.exe（PID47548），单次GPU9.018%；没有启动任何图形客户端、不抢输入。两档各6张计划为船队、整船、驾驶舱、备件柜、舱内地图、地表落坪；同一独立档检查真实Slate换船拒写/重试、领还备件、净水装入、导航/暂停与两次跨进程恢复。此阶段尚未运行，不记通过，桌面/编辑器仍MAIN448。续跑直接使用同SHA候选，不重编译或重验旧机构。当前无常驻任务；入口Vessel464/pending-captures.json、release-status.json。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 raw=p.read_bytes();a=raw.index('## MAIN464 ·'.encode());b=raw.index('## MAIN463 ·'.encode(),a)
 section=raw[a:b];anchor='用户最新决定覆盖 MAIN461/462'.encode();assert section.count(anchor)==1
 section=section.replace(anchor,crlf(text)+anchor,1)
 atomic_write(p,raw[:a]+section+raw[b:],expected=raw)
print('Recorded completed package and player-deferred capture; desktop448 preserved.')
