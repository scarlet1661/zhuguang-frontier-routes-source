"""Record the user's D choice without changing frozen packages or old SHA contracts."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel464'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import atomic_write,crlf
p=L/'Docs/ArtContracts/ART-SHIP-C03-boarding-main464-decision.json'
decision=dict(task='MAIN464',decision='D',source='User explicit message, shared log commit 4acb481d',
 supersedes=['ART-SHIP-C03-boarding-treads-main461.json','ART-SHIP-C03-boarding-top-main462.json'],
 main='closed: no articulated treads',backup='closed: no tread collision proposal or walkability-state delivery',
 retained=['staging-p0/SM_C03_AirlockStair','staging-p0/SM_C03_AirlockStair_Lower','airlock_stair motion','existing 38 degree ramp collision'],
 withdrawn=['candidate-p4-windshield/data/stair-tread-feasibility.json','candidate-p5-window-liner/data/stair-folding-treads.json'],
 unchanged=['windshield acceptance','window-liner acceptance','frozen packages and author verification flags'],
 observations=dict(drawerHeightOverlapStartsAtLocalXCm=165.5,outerSkinGapAtX205Cm=.67,
 status='Native MAIN461 actual walking passed. This does not prove no internal mesh overlap; inspect visible mechanism path before any local repair request.'),
 noNewDeploymentSequence=True,authorWorkRequired=False)
write(p,decision)
text='''用户最新决定覆盖 MAIN461/462：选择 D，保留现有38°坡道，活动踏板主项及踏板碰撞/通行表备用项关闭，不做r1。沿用staging-p0两件梯和airlock_stair及原坡道碰撞，不加新时序。P4/P5旧踏步可行性推算撤回，风挡/内衬验收不受影响；P6实测的抽屉重叠与0.67cm外皮间隙仅保留工程观察。MAIN461实际行走已通过，不能由此推断机构无内部交叠；只有原生/实拍证实通行或可见机构问题才派最小修复。无新作者制作任务、不重包。现行决定见ART-SHIP-C03-boarding-main464-decision.json；旧契约为历史，不再执行。'''
for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 raw=path.read_bytes();start=raw.index('## MAIN464 ·'.encode());end=raw.index('## MAIN463 ·'.encode(),start)
 section=raw[start:end];old='Claude仍执行MAIN462活动踏步r1与同包碰撞/通行备用项，目录尚无r1冻结包；无需返修本轮柜体、风挡、仪表或重复出包，N374-01留实际UI11。'.encode()
 assert section.count(old)==1
 section=section.replace(old,text.encode()+' N374-01留实际UI11。'.encode())
 atomic_write(path,raw[:start]+section+raw[end:],expected=raw)
path=L/'Docs/美术资源与优化清单.md';raw=path.read_bytes();line=raw.index(b'\n')+1
atomic_write(path,raw[:line]+crlf('\n'+text+'\n\n')+raw[line:],expected=raw)
(E/'claude-prompt.txt').write_bytes('活动踏板任务结束，无需制作r1。保留所有冻结包；风挡、内衬继续沿已验版本。后续不再引用P4/P5中已撤回的踏步推算。抽屉与门板重叠由Codex原生检查，只有确认影响通行或机构运行时才提出最小返修，暂不重包。MAIN461主项及备用项、MAIN462选择A均由用户选择D覆盖。'.encode())
print('D recorded; no candidate geometry changed.')
