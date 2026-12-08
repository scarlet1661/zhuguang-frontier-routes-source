"""Bounded contract progression, preserving existing save terms and author resources."""
import hashlib,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Progression424'
P=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
OUT.mkdir(parents=True,exist_ok=True)
def change(name,old,new):
    p=P/name;b=p.read_bytes();t=b.decode('utf-8-sig')
    assert t.count(old)==1,(name,old)
    dest=OUT/'source-before'/name;dest.parent.mkdir(exist_ok=True)
    assert not dest.exists();dest.write_bytes(b)
    p.write_text(t.replace(old,new),encoding='utf-8',newline='')
change('WayfarerCatalog.cpp','        {TEXT("precision"),',
'''        {TEXT("industrial_bulk"),TEXT("大宗工程物资"),{TEXT("工业设备 A"),TEXT("工业设备 B"),TEXT("工业设备 C"),TEXT("工业设备 D"),TEXT("工业设备 E"),TEXT("工业设备 F"),TEXT("工业设备 G")},2380,false,TEXT("relay"),1,70,50,false,TEXT("haven")},
        {TEXT("precision"),''')
# All five physical bays already support 32 U, including the 4 U upper shelves.
p=P/'WayfarerCatalog.cpp';t=p.read_text('utf-8');assert t.count('C.Batches.Num()>5')==1;p.write_text(t.replace('C.Batches.Num()>5','C.Batches.Num()>8'),encoding='utf-8',newline='')
change('WayfarerSession.cpp','#include "WayfarerCatalog.h"','#include "WayfarerCatalog.h"\n#include "WayfarerContractProgression.h"')
p=P/'WayfarerSession.cpp';t=p.read_text('utf-8');old='    if(Reason.IsEmpty())Reason=WFTransport::SupplyReason(E,Id);';assert t.count(old)==1
p.write_text(t.replace(old,'    if(Reason.IsEmpty())Reason=WFContractProgression::AdmissionReason(E,Id);\n'+old),encoding='utf-8',newline='')
change('WayfarerFreightSecurity.cpp','if(Id==TEXT("bulk"))return 90;','if(Id==TEXT("bulk")||Id==TEXT("industrial_bulk"))return 90;')
change('WayfarerCargo.cpp','Order==TEXT("bulk")||(Order==TEXT("greenhouse")','(Order==TEXT("bulk")||Order==TEXT("industrial_bulk"))||(Order==TEXT("greenhouse")')
change('WayfarerCargoLabels.cpp','In(C.Id,{"bulk","greenhouse"})','In(C.Id,{"bulk","greenhouse","industrial_bulk"})')
entry='''## MAIN424 · 履约解锁大宗货运（Codex，2026-11-10，进行中）

用户要求在 Claude 修改期间推进玩法。本轮新增一份可重复接取的“大宗工程物资”：完成3趟已结算交付后开放，启明→远望，28 U，基础报酬2380 CR、服务费70 CR；风险继续按既有货值/航线计算（90 CR/U，2520申报值，Ⅱ级，357津贴，上限2667）。数量、运价按原工程物资每U基准延伸，不新增风险或武器规则。默认24U需现有一级扩容至28U，船上自营货仍占余舱。履约数从现有已提交合同流水按ID去重读取，不加存档字段，不改历史已接合同。

复用F2委托与扩容出口、五货位装卸、航行和结算；只在未解锁动作处显示“完成3趟交付后开放（N/3）”。独立档验证三趟解锁、扩容/占舱、28U实装实卸、拒写/重试/跨进程重进和重复接取。Catalog/Session变更按核心风险跑既有原生基线，已知历史失败与基线比较，不为已通过演练/美术补图。计划普通客户端两档各3图（未解锁、缺舱、28U装载），通过后发布桌面；GPU门禁和无窗口/输入不变。个人档、Unity、正式美术和作者包不动。

Claude 继续 MAIN423 右肩/罩表面连续性主任务与同包备用，范围不变，不另派游戏UI或新货箱。通用协作提示词已按用户要求整理于 `Docs/Codex与Claude通用提示词.md`，特别注明游戏增量重建与两方受控清理。

'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    t=p.read_text('utf-8-sig');assert '## MAIN424 ' not in t
    i=t.index('## MAIN423');p.write_text(t[:i]+entry+t[i:],encoding='utf-8',newline='')
(OUT/'scope.json').write_text(json.dumps(dict(task='MAIN424',contract='industrial_bulk',deliveriesRequired=3,units=28,gross=2380,service=70,noNewSaveFields=True,claudeTaskUnchanged=True,personalSaveAccessed=False),ensure_ascii=False,indent=2),'utf-8')
