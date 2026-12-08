import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write
from Workflow import shared_markdown as md
p=H/'candidate/Private/WayfarerEconomy.cpp';s=p.read_text('utf-8')
a='double Ratio=double(Count(Child(M(E,"stocks"),Port),Good))/'
assert s.count(a)==1;s=s.replace(a,'double Ratio=double(Port==TEXT("industrial_exchange")?Stock(E,Port,Good):Count(Child(M(E,"stocks"),Port),Good))/')
p.write_text(s,encoding='utf-8',newline='\n')
block='''## MAIN490 · 工业港首条跨星系贸易往返（进行中，Codex，2026-11-12）

MAIN488制造/准入与MAIN489玩家入口原生完成。本轮隔离加工业港两种现有货物：收购食品、出售工程配件；不添矿种、订单、船厂或升级服务。复用现有逐件库存定价、报价确认、实物装卸、成本分摊和账本。试算基价食品收120CR、配件出65CR，正常库存16/48U，首次实际停靠食品8/配件48U；每次异港抵达食品消耗4U、配件向48回补8U，无挂机补货，不对持货保价。

首次成功停靠工业港才同笔保存启用industrial_market规则1、schema25/envelope34。旧本星系/此前隔离24档加载不迁移、不补开市场。拒写保留旧状态；未知新规则保护原档。新市场不加入Stations服务列表，避免意外开放原升级/船坞。复用MAIN487/488航道代码与核心制造，不重跑其全链；因新增交易重放/存储格式，跑往返实账、交易拒写/重试/重进与共用核心/存储。

合成独立档从已安装核心的启明出发，麦穗购食品→寂静中继→工业港售食品购配件→中继→远望售配件，按实收结算一次。暂未普通客户端/场景/GPU验收。生产、个人档、Unity、冻结包保持，桌面/编辑器MAIN483。Claude P15任务不变。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN489 · 跃迁核心制造与航道界面入口',block,identity='## MAIN490 · 工业港首条跨星系贸易往返')
write(L/'Docs/ArtContracts/INTERSTELLAR-trade-main490.json',dict(task='MAIN490',testOnly=True,installed=False,
    trial=dict(port='industrial_exchange',buys='food',sells='parts',foodSellBasis=120,partsBuyBasis=65,initialFood=8,initialParts=48,
        normalFood=16,normalParts=48,perArrivalFoodConsumption=4,perArrivalPartsRestock=8),
    boundaries=['two existing goods only; no foreign upgrades, new orders or new assets','initialize on first durable dock only; old saves do not migrate on load',
        'existing dynamic per-unit quotes; no guaranteed player profit or per-jump fee','real cargo queue and committed ledger, cross-process independent campaign'],
    pending=['foreign world scene','Shipping/GPU and public release','balance only provisional']))
s=(L/'Tools/Interstellar488/verify.py').read_text('utf-8').replace('Interstellar488','Interstellar490').replace('MAIN488','MAIN490').replace('WF488','WF490').replace('save_interstellar488_','save_interstellar490_')
s=s.replace("if p.suffix in ('.h', '.cpp')","if p.suffix in ('.h', '.cpp', '.inl')")
a=s.index('        scope_review=');b=s.index('    prior =',a)
s=s[:a]+'''        scope_review='First foreign market and actual owned-cargo economic roundtrip; transaction/save replay changed. Reuse manufacturing/admission and navigation; test arrival refusal, trade/retry, restart, exact accounting, old core baseline and storage. No personal saves, production or GPU.'))
    seed=Path(read(L/'Automation/Evidence/Interstellar488/native-current.json')['folder'])/'installed-core.json'
'''+s[b:]
s=s.replace('Manufactured core admission and storage checks finished;', 'Foreign-market economic roundtrip and storage checks finished;')
(H/'verify.py').write_text(s,encoding='utf-8',newline='\n');compile(s,str(H/'verify.py'),'exec')
print('MAIN490 trial market scope recorded')
